"""Approved Office read capability relay. The Reader HMAC key stays in Backend.

Local parsing binds an opaque capability to the authenticated PM request; only
Backend's successful signed GET validation authenticates that capability.
"""
import base64
from dataclasses import dataclass, field
import json
import re
import time

import httpx2
from jsonschema import Draft202012Validator
from agent_runtime import ServiceError
from communication_agent import unique_object
from .office_auth import OfficeAuthorizer, canonical_bytes
from .office_adapter import OfficeMessageReader, OFFICE_REQUEST_SCHEMA, ID

BACKEND_URL='http://127.0.0.1:8002'
AUDIENCE='office-reader-8002'
ASSERTION='X-Office-Reader-Assertion'
SIGNATURE='X-Office-Reader-Signature'
CLAIMS={'type':'object','additionalProperties':False,'properties':{
    'iss':{'const':'office-backend'},'aud':{'type':'string','minLength':1,'maxLength':256},
    'purpose':{'const':'office_message_read'},'sub':ID,'role':{'const':'ADMIN'},
    'project_ids':{'type':'array','minItems':1,'maxItems':1,'items':ID},
    'message_id':ID,'instruction_id':ID,
    'expected_project_revision':{'type':'integer','minimum':1},
    'permissions':{'const':['project:read','messages:read']},
    'client_authors':{'type':'array','minItems':1,'maxItems':200,'uniqueItems':True,
                      'items':{'type':'string','minLength':1,'maxLength':128}},
    'iat':{'type':'integer','minimum':0},'exp':{'type':'integer','minimum':0}}}
CLAIMS['required']=list(CLAIMS['properties'])


def strict_json(raw):
    def invalid(_): raise ValueError()
    return json.loads(raw,object_pairs_hook=unique_object,parse_constant=invalid)


@dataclass(frozen=True)
class ReaderGrant:
    principal_id: str
    project_id: str
    message_id: str
    instruction_id: str
    revision: int
    client_authors: tuple
    issued: int
    expires: int
    assertion: str=field(repr=False)
    signature: str=field(repr=False)

    def check_time(self,clock):
        if not self.issued<=clock()<self.expires:
            raise ServiceError('UNAUTHENTICATED',401)


class ReaderAuthorizer(OfficeAuthorizer):
    def __init__(self,service_token,signing_key,*,audience=AUDIENCE,clock=time.time):
        super().__init__(service_token,signing_key,clock=clock)
        if not isinstance(audience,str) or not audience.strip() or len(audience)>256:
            raise ValueError('EXPLICIT_READER_AUDIENCE_REQUIRED')
        self.audience=audience

    def prepare_request(self,scope,request,principal):
        if not Draft202012Validator(OFFICE_REQUEST_SCHEMA).is_valid(request):
            raise ServiceError('INVALID_INPUT',422)
        encoded=self._header(scope,ASSERTION.lower().encode())
        signature=self._header(scope,SIGNATURE.lower().encode())
        try:
            if len(encoded)>4096 or not re.fullmatch(r'[A-Za-z0-9_-]+',encoded): raise ValueError()
            if not re.fullmatch(r'[a-f0-9]{64}',signature): raise ValueError()
            raw=base64.b64decode(encoded+'='*((-len(encoded))%4),altchars=b'-_',validate=True)
            claims=strict_json(raw)
            Draft202012Validator(CLAIMS).validate(claims)
            if claims['aud']!=self.audience: raise ValueError()
            if canonical_bytes(claims)!=raw or base64.urlsafe_b64encode(raw).rstrip(b'=').decode()!=encoded: raise ValueError()
            if any(type(claims[k]) is not int for k in ('iat','exp','expected_project_revision')): raise ValueError()
            if not 0<claims['exp']-claims['iat']<=60: raise ValueError()
            if any(not a.strip() for a in claims['client_authors']): raise ValueError()
        except Exception:
            raise ServiceError('UNAUTHENTICATED',401) from None
        if (claims['sub']!=principal.principal_id or claims['project_ids']!=[request['project_id']] or
            any(claims[k]!=request[k] for k in ('message_id','instruction_id','expected_project_revision'))):
            raise ServiceError('DELEGATION_BINDING_MISMATCH',403)
        principal.require(request['project_id'],'read')
        grant=ReaderGrant(claims['sub'],request['project_id'],claims['message_id'],claims['instruction_id'],
                          claims['expected_project_revision'],tuple(claims['client_authors']),
                          claims['iat'],claims['exp'],encoded,signature)
        grant.check_time(self.clock)
        return grant


class HTTPMessageReader(OfficeMessageReader):
    def __init__(self,grant,service_token,*,transport=None,clock=time.time,base_url=BACKEND_URL):
        if type(grant) is not ReaderGrant: raise ValueError('BOUND_READER_GRANT_REQUIRED')
        if base_url not in ('http://127.0.0.1:8002','http://127.0.0.1:8003'):
            raise ValueError('READER_ENDPOINT_NOT_ALLOWED')
        if not isinstance(service_token,str) or len(service_token)<32: raise ValueError('READER_SERVICE_TOKEN_REQUIRED')
        if transport is not None and type(transport) not in (httpx2.MockTransport,httpx2.ASGITransport):
            raise ValueError('INVALID_READER_TEST_TRANSPORT')
        from .office_adapter import decode_step22_project,decode_step22_messages
        self.decode_project,self.decode_messages=decode_step22_project,decode_step22_messages
        self.grant,self.clock=grant,clock
        self.project_ids=frozenset({grant.project_id})
        # These claims are consumed only after Backend accepts the unchanged assertion.
        self.client_authors={grant.project_id:frozenset(grant.client_authors)}
        self.is_mock=transport is not None
        self.client=httpx2.AsyncClient(base_url=base_url,trust_env=False,follow_redirects=False,timeout=5,
            transport=transport if transport is not None else httpx2.AsyncHTTPTransport(retries=0,trust_env=False),
            headers={'Authorization':'Bearer '+service_token,ASSERTION:grant.assertion,SIGNATURE:grant.signature})

    async def _get(self,project_id,suffix=''):
        if project_id!=self.grant.project_id or suffix not in ('','/messages'):
            raise ServiceError('FORBIDDEN',403)
        self.grant.check_time(self.clock)
        try:
            async with self.client.stream('GET','/api/v1/office/projects/'+project_id+suffix) as response:
                if response.status_code in (401,403):
                    raise ServiceError('UNAUTHENTICATED' if response.status_code==401 else 'FORBIDDEN',response.status_code)
                if response.status_code!=200: raise ServiceError('OFFICE_LOOKUP_FAILED',502)
                chunks=bytearray()
                async for chunk in response.aiter_bytes():
                    chunks.extend(chunk)
                    if len(chunks)>1_048_576: raise ServiceError('OFFICE_INVALID_RESPONSE',502)
            self.grant.check_time(self.clock)
            try: return strict_json(chunks)
            except Exception: raise ServiceError('OFFICE_INVALID_RESPONSE',502) from None
        except ServiceError: raise
        except Exception: raise ServiceError('OFFICE_LOOKUP_FAILED',502) from None
