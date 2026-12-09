"""Backend-owned integration helper candidate. No public route or session implementation.

The host injects its verified session/CSRF and project-scope callbacks. The browser
never receives service credentials. Real HTTP requires explicit loopback8012 activation.
"""
from dataclasses import dataclass
import time
import re
import json
import httpx2
from jsonschema import Draft202012Validator
from agent_runtime import ServiceError, canonical_hash, identifier
from .office_auth import encode_assertion, OfficeAuthorizer
from .office_adapter import OFFICE_REQUEST_SCHEMA
from communication_agent import unique_object
from .office_response import MODES, validate_response

@dataclass(frozen=True)
class VerifiedOfficeActor:
    principal_id: str
    role: str

class OfficeBackendBridge:
    def __init__(self, *, service_token, signing_key, resolve_actor, authorize_project, transport, clock=time.time,
        execution_mode='deterministic_fake', base_url=None):
        self.live_http=base_url is not None
        if self.live_http and base_url!='http://127.0.0.1:8012':
            raise ValueError('AGENT_ENDPOINT_AGREEMENT_REQUIRED')
        if not (self.live_http and transport is None) and type(transport) not in (httpx2.ASGITransport,httpx2.MockTransport):
            raise ValueError('REAL_AGENT_HTTP_NOT_APPROVED')
        if not callable(resolve_actor) or not callable(authorize_project): raise ValueError('VERIFIED_HOST_CALLBACKS_REQUIRED')
        OfficeAuthorizer(service_token,signing_key)  # Validate distinct credential configuration.
        if execution_mode not in MODES: raise ValueError('INVALID_EXECUTION_MODE')
        self.execution_mode=execution_mode
        self.token,self.key,self.resolve_actor,self.authorize_project,self.clock=service_token,signing_key,resolve_actor,authorize_project,clock
        self.client=httpx2.AsyncClient(base_url=base_url or 'http://agent.mock.invalid',
            transport=transport if transport is not None else httpx2.AsyncHTTPTransport(retries=0,trust_env=False),
            trust_env=False,follow_redirects=False,timeout=5)
        self.runs={}

    async def _actor(self,scope,pid):
        # resolve_actor must enforce session, POST CSRF and same-origin rules in the Backend.
        try: actor=await self.resolve_actor(scope)
        except Exception: raise ServiceError('UNAUTHENTICATED',401) from None
        if type(actor) is not VerifiedOfficeActor: raise ServiceError('UNAUTHENTICATED',401)
        if actor.role!='ADMIN': raise ServiceError('FORBIDDEN',403)
        identifier(actor.principal_id); identifier(pid)
        try: allowed=await self.authorize_project(actor,pid)
        except Exception: raise ServiceError('OFFICE_AUTHORIZATION_UNAVAILABLE',502) from None
        if allowed is not True: raise ServiceError('FORBIDDEN',403)
        return actor

    def _headers(self,actor,pid,method,path,body=None,key=None):
        now=int(self.clock())
        claims=dict(iss='office-backend',aud='pm-agent-8012',purpose='office_pm_analysis',sub=actor.principal_id,role='ADMIN',project_ids=[pid],
            permissions=['pm:command','read','run'],iat=now,exp=now+60,method=method,path=path,
            request_sha256=canonical_hash(body) if body is not None else None,idempotency_key=key)
        assertion,signature=encode_assertion(claims,self.key)
        headers={'Authorization':'Bearer '+self.token,'X-PM-Actor-Assertion':assertion,'X-PM-Actor-Signature':signature}
        if key is not None: headers['Idempotency-Key']=key
        return headers

    async def _response(self,method,path,headers,body=None):
        try:
            response=await self.client.request(method,path,headers=headers,**({'json':body} if body is not None else {}))
        except Exception: raise ServiceError('AGENT_UNAVAILABLE',502) from None
        try:
            def invalid_constant(_): raise ValueError()
            payload=json.loads(response.content,object_pairs_hook=unique_object,parse_constant=invalid_constant)
        except (ValueError,UnicodeError): raise ServiceError('AGENT_INVALID_RESPONSE',502) from None
        if response.status_code not in (200,202):
            error=payload.get('error') if isinstance(payload,dict) else None
            code=error.get('code') if isinstance(error,dict) else None
            allowed={'UNAUTHENTICATED','FORBIDDEN','DELEGATION_BINDING_MISMATCH','INVALID_INPUT','INVALID_IDEMPOTENCY_KEY',
                'IDEMPOTENCY_CONFLICT','NOT_FOUND','RUN_CAPACITY_EXCEEDED','SERVICE_STOPPING'}
            raise ServiceError(code if isinstance(code,str) and code in allowed else 'AGENT_REQUEST_FAILED',response.status_code if 400<=response.status_code<=599 else 502)
        validate_response(payload,method,self.execution_mode)
        return response.status_code,payload

    async def submit(self,backend_scope,request,idempotency_key,*,reader_headers=None):
        if not Draft202012Validator(OFFICE_REQUEST_SCHEMA).is_valid(request): raise ServiceError('INVALID_INPUT',422)
        if not isinstance(idempotency_key,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}',idempotency_key):
            raise ServiceError('INVALID_IDEMPOTENCY_KEY',422)
        pid=request['project_id']; actor=await self._actor(backend_scope,pid)
        if len(self.runs)>=100 and not any(r[0]==actor.principal_id and r[4]==request['instruction_id'] for r in self.runs.values()):
            raise ServiceError('BRIDGE_CAPACITY_EXCEEDED',503)
        path='/agent/v1/pm/commands'
        headers=self._headers(actor,pid,'POST',path,request,idempotency_key)
        if reader_headers is not None:
            if (type(reader_headers) is not dict or set(reader_headers)!={'X-Office-Reader-Assertion','X-Office-Reader-Signature'} or
                any(not isinstance(v,str) or not v or len(v)>16384 or not v.isascii() or '\r' in v or '\n' in v for v in reader_headers.values())):
                raise ServiceError('INVALID_READER_HEADERS',422)
            headers.update(reader_headers)
        elif self.live_http:
            raise ServiceError('UNAUTHENTICATED',401)
        status,payload=await self._response('POST',path,headers,request)
        data=payload['data']; rid=data.get('run_id')
        if (status!=202 or not isinstance(rid,str) or not re.fullmatch(r'pmhttp_[a-f0-9]{32}',rid) or
            data.get('project_id')!=pid or data.get('message_id')!=request['message_id'] or
            data.get('project_revision')!=request['expected_project_revision'] or data.get('instruction_id')!=request['instruction_id'] or
            data.get('poll_path')!='/agent/v1/pm/runs/'+rid):
            raise ServiceError('AGENT_RESPONSE_MISMATCH',502)
        self.runs[rid]=(actor.principal_id,pid,request['message_id'],request['expected_project_revision'],request['instruction_id'])
        return status,payload

    async def poll(self,backend_scope,project_id,run_id):
        actor=await self._actor(backend_scope,project_id)
        record=self.runs.get(run_id)
        if record is None: raise ServiceError('NOT_FOUND',404)
        if record[:2]!=(actor.principal_id,project_id): raise ServiceError('FORBIDDEN',403)
        path='/agent/v1/pm/runs/'+run_id
        status,payload=await self._response('GET',path,self._headers(actor,project_id,'GET',path))
        data=payload['data']; report=data.get('report')
        if (status!=200 or data.get('run_id')!=run_id or data.get('project_id')!=project_id or
            data.get('message_id')!=record[2] or data.get('project_revision')!=record[3] or data.get('instruction_id')!=record[4]):
            raise ServiceError('AGENT_RESPONSE_MISMATCH',502)
        if report is not None and (not isinstance(report,dict) or report.get('visibility')!='ADMIN_INTERNAL' or
            report.get('project_id')!=project_id or report.get('message_id')!=record[2] or report.get('run_id')!=run_id or
            report.get('project_revision')!=record[3] or report.get('instruction_id')!=record[4]):
            raise ServiceError('AGENT_RESPONSE_MISMATCH',502)
        return status,payload

    async def close(self): await self.client.aclose()
