"""Isolated development ASGI facade. Existing Integration routes are untouched.
Bounded process-local jobs; lifespan shutdown cancels work, never silently retries.
"""
import asyncio
from copy import deepcopy
import hmac
import json
import re
from uuid import uuid4
from jsonschema import Draft202012Validator
from agent_runtime import Principal, ServiceError, canonical_hash
from communication_agent import unique_object
from .router import REQUEST_SCHEMA

PREFIX='/agent/v1/pm'

def bearer_authorizer(token, principal):
    if not isinstance(token,str) or len(token)<32 or type(principal) is not Principal:
        raise ValueError('INVALID_AUTH_CONFIGURATION')
    async def authorize(scope):
        values=[v for k,v in scope['headers'] if k.lower()==b'authorization']
        if len(values)!=1:
            raise ServiceError('UNAUTHENTICATED',401)
        try: supplied=values[0].decode('ascii')
        except UnicodeError: raise ServiceError('UNAUTHENTICATED',401) from None
        if not hmac.compare_digest(supplied,'Bearer '+token):
            raise ServiceError('UNAUTHENTICATED',401)
        return principal
    return authorize

class PMHTTPApp:
    def __init__(self, router, *, authorize, allowed_origin=None, capacity=100, job_timeout=70, allow_live=False):
        if not callable(authorize): raise ValueError('AUTHORIZATION_REQUIRED')
        if router._source=='openai_live' and allow_live is not True: raise ValueError('LIVE_NOT_APPROVED_FOR_STEP04')
        if type(capacity) is not int or not 1<=capacity<=100: raise ValueError('INVALID_CAPACITY')
        self.router,self.authorize=router,authorize
        self.allowed_origin=allowed_origin
        self.capacity,self.job_timeout=capacity,job_timeout
        self.jobs={}; self.keys={}; self.instructions={}; self.tasks=set()
        self.lock=asyncio.Lock(); self.closing=False; self.close_backend=None

    async def close(self):
        self.closing=True
        tasks=list(self.tasks)
        for task in tasks: task.cancel()
        if tasks: await asyncio.gather(*tasks,return_exceptions=True)
        for record in self.jobs.values():
            if record['status'] in ('QUEUED','RUNNING'):
                record.update(status='OUTCOME_UNKNOWN',error='EXECUTION_INTERRUPTED')
        if self.close_backend:
            closer,self.close_backend=self.close_backend,None
            await closer()

    async def _run(self, run_id, request, principal, execution_context=None):
        record=self.jobs[run_id]
        record['status']='RUNNING'
        try:
            work=(self.router.execute_scoped(request,principal,execution_context)
                  if execution_context is not None else self.router.execute(request,principal))
            report=await asyncio.wait_for(work,self.job_timeout)
            # The HTTP job id is the public run id; preserve internal execution id separately.
            report['execution_run_id']=report['run_id']; report['run_id']=run_id
            record.update(status=report['status'],source=report['source'],report=report)
        except (asyncio.CancelledError,asyncio.TimeoutError):
            record.update(status='OUTCOME_UNKNOWN',error='EXECUTION_INTERRUPTED')
        except Exception:
            record.update(status='BLOCKED',error='INTERNAL_ERROR')

    async def _submit(self, request, principal, key, execution_context=None):
        if not Draft202012Validator(self.router.request_schema).is_valid(request): raise ServiceError('INVALID_INPUT',422)
        for permission in ('pm:command','read','run'): principal.require(request['project_id'],permission)
        digest=canonical_hash(request); identity=(principal.principal_id,key)
        instruction=(principal.principal_id,request['instruction_id'])
        async with self.lock:
            previous=self.keys.get(identity) or self.instructions.get(instruction)
            if previous:
                record=self.jobs[previous]
                if record['digest']!=digest: raise ServiceError('IDEMPOTENCY_CONFLICT',409)
                if identity not in self.keys and len(self.keys)>=1000: raise ServiceError('RUN_CAPACITY_EXCEEDED',503)
                self.keys[identity]=previous
                return self._accepted(record),202
            if self.closing: raise ServiceError('SERVICE_STOPPING',503)
            if len(self.jobs)>=self.capacity: raise ServiceError('RUN_CAPACITY_EXCEEDED',503)
            rid='pmhttp_'+uuid4().hex
            record=dict(run_id=rid,project_id=request['project_id'],instruction_id=request['instruction_id'],
                status='QUEUED',source=self.router._source,owner=principal.principal_id,digest=digest,
                report=None,durability='PROCESS_LOCAL_ONLY')
            if 'message_id' in request:
                record.update(message_id=request['message_id'],project_revision=request['expected_project_revision'])
            self.jobs[rid]=record; self.keys[identity]=rid; self.instructions[instruction]=rid
            task=asyncio.create_task(self._run(rid,deepcopy(request),principal,execution_context))
            self.tasks.add(task); task.add_done_callback(self.tasks.discard)
            return self._accepted(record),202

    def _accepted(self, record):
        return {'data':{k:record[k] for k in ('run_id','project_id','instruction_id','status','source','durability','message_id','project_revision') if k in record} | {
            'poll_path':PREFIX+'/runs/'+record['run_id'],'human_review_required':True}}

    async def __call__(self, scope, receive, send):
        if scope['type']=='lifespan':
            while True:
                event=await receive()
                if event['type']=='lifespan.startup':
                    await send({'type':'lifespan.startup.complete'})
                elif event['type']=='lifespan.shutdown':
                    await self.close(); await send({'type':'lifespan.shutdown.complete'}); return
        if scope['type']!='http': return
        headers=[(b'content-type',b'application/json; charset=utf-8'),(b'cache-control',b'no-store')]
        origins=[v.decode('latin1') for k,v in scope['headers'] if k.lower()==b'origin']
        if len(origins)==1 and origins[0]==self.allowed_origin:
            headers += [(b'access-control-allow-origin',origins[0].encode()),(b'vary',b'Origin'),
                (b'access-control-allow-methods',b'POST, GET, OPTIONS'),
                (b'access-control-allow-headers',b'Authorization, Content-Type, Idempotency-Key')]
        try:
            path,method=scope['path'],scope['method']
            if method=='OPTIONS' and path.startswith(PREFIX+'/'):
                if len(origins)!=1 or origins[0]!=self.allowed_origin: raise ServiceError('ORIGIN_FORBIDDEN',403)
                response,status={},204
            else:
                try: principal=await self.authorize(scope)
                except ServiceError: raise
                except Exception: raise ServiceError('UNAUTHENTICATED',401) from None
                if type(principal) is not Principal: raise ServiceError('UNAUTHENTICATED',401)
                if path==PREFIX+'/commands' and method=='POST':
                    keys=[v for k,v in scope['headers'] if k.lower()==b'idempotency-key']
                    if len(keys)!=1 or not re.fullmatch(rb'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}',keys[0]):
                        raise ServiceError('INVALID_IDEMPOTENCY_KEY',422)
                    types=[v for k,v in scope['headers'] if k.lower()==b'content-type']
                    if len(types)!=1 or types[0].split(b';')[0].strip().lower()!=b'application/json':
                        raise ServiceError('UNSUPPORTED_MEDIA_TYPE',415)
                    body=bytearray()
                    while True:
                        event=await asyncio.wait_for(receive(),5)
                        if event['type']=='http.disconnect': return
                        body.extend(event.get('body',b''))
                        if len(body)>65536: raise ServiceError('REQUEST_TOO_LARGE',413)
                        if not event.get('more_body',False): break
                    try:
                        def invalid_constant(_): raise ValueError()
                        request=json.loads(body,object_pairs_hook=unique_object,parse_constant=invalid_constant)
                    except (ValueError,UnicodeError): raise ServiceError('INVALID_INPUT',422) from None
                    if hasattr(self.authorize,'verify_request'):
                        self.authorize.verify_request(scope,request)
                    execution_context=None
                    if hasattr(self.authorize,'prepare_request'):
                        execution_context=self.authorize.prepare_request(scope,request,principal)
                    response,status=await self._submit(request,principal,keys[0].decode('ascii'),execution_context)
                elif path.startswith(PREFIX+'/runs/') and method=='GET':
                    rid=path[len(PREFIX+'/runs/'):]
                    record=self.jobs.get(rid)
                    if not record: raise ServiceError('NOT_FOUND',404)
                    if record['owner']!=principal.principal_id: raise ServiceError('FORBIDDEN',403)
                    for permission in ('pm:command','read','run'): principal.require(record['project_id'],permission)
                    data=self._accepted(record)['data']
                    data.update(report=deepcopy(record['report']),error=record.get('error'))
                    response,status={'data':data},200
                else: raise ServiceError('NOT_FOUND',404)
        except ServiceError as exc: response,status={'error':{'code':exc.code}},exc.http_status
        except asyncio.TimeoutError: response,status={'error':{'code':'REQUEST_TIMEOUT'}},408
        except Exception: response,status={'error':{'code':'INTERNAL_ERROR'}},500
        await send({'type':'http.response.start','status':status,'headers':headers})
        await send({'type':'http.response.body','body':b'' if status==204 else json.dumps(response,ensure_ascii=False,allow_nan=False).encode('utf-8')})
