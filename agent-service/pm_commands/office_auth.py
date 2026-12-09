"""Agent-side office-pm-v1 candidate: distinct service and signed actor credentials.

No Office cookie, author, unsigned role, or model output grants permissions.
The Backend must mint assertions only after session/CSRF/ADMIN/project checks.
"""
import base64
import hashlib
import hmac
import json
import time
from agent_runtime import Principal, ServiceError, canonical_hash
from jsonschema import Draft202012Validator
from .router import ID

ISSUER='office-backend'
AUDIENCE='pm-agent-8012'
PURPOSE='office_pm_analysis'
PERMISSIONS={'pm:command','read','run'}
CLAIMS_SCHEMA={'type':'object','additionalProperties':False,'properties':{
    'iss':{'const':ISSUER},'aud':{'const':AUDIENCE},'purpose':{'const':PURPOSE},'sub':ID,'role':{'enum':['ADMIN','CLIENT']},
    'project_ids':{'type':'array','minItems':1,'maxItems':1,'items':ID},
    'permissions':{'type':'array','minItems':3,'maxItems':3,'uniqueItems':True,'items':{'enum':sorted(PERMISSIONS)}},
    'iat':{'type':'integer','minimum':0},'exp':{'type':'integer','minimum':0},
    'method':{'enum':['POST','GET']},'path':{'type':'string','maxLength':256},
    'request_sha256':{'anyOf':[{'type':'null'},{'type':'string','pattern':'^[a-f0-9]{64}$'}]},
    'idempotency_key':{'anyOf':[{'type':'null'},ID]}}}
CLAIMS_SCHEMA['required']=list(CLAIMS_SCHEMA['properties'])

def canonical_bytes(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')

def encode_assertion(claims, signing_key):
    encoded=base64.urlsafe_b64encode(canonical_bytes(claims)).rstrip(b'=').decode('ascii')
    signature=hmac.new(signing_key,encoded.encode('ascii'),hashlib.sha256).hexdigest()
    return encoded,signature

class OfficeAuthorizer:
    def __init__(self, service_token, signing_key, *, clock=time.time):
        if not isinstance(service_token,str) or len(service_token)<32 or not isinstance(signing_key,bytes) or len(signing_key)<32:
            raise ValueError('INVALID_OFFICE_AUTH_CONFIGURATION')
        if service_token.encode()==signing_key: raise ValueError('DISTINCT_CREDENTIALS_REQUIRED')
        self.token,self.key,self.clock=service_token,signing_key,clock

    def _header(self,scope,name):
        values=[v for k,v in scope['headers'] if k.lower()==name]
        if len(values)!=1: raise ServiceError('UNAUTHENTICATED',401)
        try: return values[0].decode('ascii')
        except UnicodeError: raise ServiceError('UNAUTHENTICATED',401) from None

    def _claims(self,scope):
        if not hmac.compare_digest(self._header(scope,b'authorization'),'Bearer '+self.token):
            raise ServiceError('UNAUTHENTICATED',401)
        encoded=self._header(scope,b'x-pm-actor-assertion')
        signature=self._header(scope,b'x-pm-actor-signature')
        if len(encoded)>4096 or not hmac.compare_digest(signature,hmac.new(self.key,encoded.encode(),hashlib.sha256).hexdigest()):
            raise ServiceError('UNAUTHENTICATED',401)
        try:
            raw=base64.b64decode(encoded+'='*((-len(encoded))%4),altchars=b'-_',validate=True)
            claims=json.loads(raw)
            Draft202012Validator(CLAIMS_SCHEMA).validate(claims)
            if canonical_bytes(claims)!=raw: raise ValueError()
            required={'iss','aud','purpose','sub','role','project_ids','permissions','iat','exp','method','path','request_sha256','idempotency_key'}
            if type(claims) is not dict or set(claims)!=required: raise ValueError()
            if claims['iss']!=ISSUER or claims['aud']!=AUDIENCE: raise ValueError()
            if type(claims['iat']) is not int or type(claims['exp']) is not int: raise ValueError()
            now=self.clock()
            if not claims['iat']<=now<claims['exp'] or not 0<claims['exp']-claims['iat']<=60: raise ValueError()
            if claims['method']!=scope['method'] or claims['path']!=scope['path'] or scope.get('query_string',b''): raise ValueError()
            if not isinstance(claims['sub'],str): raise ValueError()
            if type(claims['project_ids']) is not list or len(claims['project_ids'])!=1: raise ValueError()
            if type(claims['permissions']) is not list or len(claims['permissions'])!=3 or set(claims['permissions'])!=PERMISSIONS: raise ValueError()
            if scope['method']=='GET' and (claims['request_sha256'] is not None or claims['idempotency_key'] is not None): raise ValueError()
            Principal(claims['sub'],claims['project_ids'],claims['permissions'])
        except Exception:
            raise ServiceError('UNAUTHENTICATED',401) from None
        if claims['role']!='ADMIN': raise ServiceError('FORBIDDEN',403)
        return claims

    async def __call__(self,scope):
        claims=self._claims(scope)
        return Principal(claims['sub'],claims['project_ids'],claims['permissions'])

    def verify_request(self,scope,request):
        claims=self._claims(scope)
        if (claims['request_sha256']!=canonical_hash(request) or
                claims['idempotency_key']!=self._header(scope,b'idempotency-key')):
            raise ServiceError('DELEGATION_BINDING_MISMATCH',403)
