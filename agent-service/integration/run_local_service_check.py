"""Approved V1.9 loopback-only Offline service check; always stop own server."""
import asyncio
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import socket
import sys
import httpx2
import uvicorn
from agent_runtime import Principal, ServiceError
from .host import IntegrationHost, fixture_input
from .service import create_app

async def main():
    root = Path(__file__).resolve().parents[2]
    destination = root/'docs/multi-agent-integration/evidence'/datetime.now(timezone.utc).strftime('service-v19-%Y%m%dT%H%M%S%fZ')
    # Fail before startup if anything already occupies the requested port.
    with socket.socket() as probe:
        probe.bind(('127.0.0.1',8010))
    destination.mkdir(parents=True,exist_ok=False)
    def network_guard(event,args):
        if event in ('socket.connect','socket.bind'):
            address=args[1]
            if not isinstance(address,tuple) or address[:2] != ('127.0.0.1',8010):
                raise PermissionError('ONLY_APPROVED_LOOPBACK_8010_ALLOWED')
        if event=='socket.getaddrinfo' and args[0] not in ('127.0.0.1',b'127.0.0.1'):
            raise PermissionError('EXTERNAL_DNS_DISABLED')
    sys.addaudithook(network_guard)
    inp=fixture_input();pid=inp['project']['project_id'];native=[];requests=[];checks=[]
    async def authorize(scope):
        headers=dict(scope.get('headers',[]));token=headers.get(b'authorization')
        identities={b'Bearer synthetic-v19-owner':'owner',b'Bearer synthetic-v19-other':'other'}
        if token not in identities:raise ServiceError('UNAUTHENTICATED',401)
        return Principal(identities[token],{pid},{'read','run'})
    async def execute(request,*,key):
        if request['project_id']!=pid or request['expected_project_revision']!=inp['project']['revision']:
            return {'state':'BLOCKED','error':'FIXTURE_CONTEXT_MISMATCH'}
        async with IntegrationHost() as host:
            result=await host.run(inp,key=key)
        native.append(result)
        return result
    app=create_app(mode='offline',authorize=authorize,executor=execute)
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=8010,log_level='warning',
        access_log=False,timeout_graceful_shutdown=10,lifespan='on'))
    task=asyncio.create_task(server.serve());failure=None
    def check(name,condition):
        checks.append({'test_id':name,'verdict':'PASS' if condition else 'FAIL'})
        assert condition,name
    try:
        for _ in range(100):
            if server.started:break
            if task.done():await task;raise RuntimeError('SERVER_START_FAILED')
            await asyncio.sleep(.05)
        check('HTTP-S01_LOOPBACK_START',server.started)
        async with httpx2.AsyncClient(base_url='http://127.0.0.1:8010',trust_env=False,timeout=60) as client:
            async def call(method,path,body=None,owner='owner',key=None):
                headers={}
                if owner:headers['Authorization']='Bearer synthetic-v19-'+owner
                if key:headers['Idempotency-Key']=key
                response=await client.request(method,path,json=body,headers=headers)
                value=response.json()
                requests.append({'method':method,'path':path,'input':body,'auth_role':owner,
                    'status':response.status_code,'response':value})
                return response.status_code,value
            status,health=await call('GET','/health',owner=None)
            check('HTTP-S02_HEALTH',status==200 and health['data']['mode']=='offline')
            body=dict(project_id=pid,workflow='intake',mode='demo',expected_project_revision=inp['project']['revision'])
            status,_=await call('POST','/agent/v1/runs',body,owner=None,key='unauth')
            check('HTTP-S03_AUTH_401',status==401 and not native)
            status,_=await call('POST','/agent/v1/runs',{**body,'project_id':'UNAUTHORIZED-PROJECT'},key='forbidden')
            check('HTTP-S04_PROJECT_403',status==403 and not native)
            status,accepted=await call('POST','/agent/v1/runs',body,key='native-chain')
            check('HTTP-S05_G01_ACCEPTED',status==202)
            path=accepted['data']['poll_path']
            status,snapshot=await call('GET',path)
            check('HTTP-S06_G02',status==200 and snapshot['data']['errors'][0]['code']=='WORKFLOW_REVIEW_REQUIRED')
            status,result=await call('GET',path+'/result')
            check('HTTP-S07_HUMAN_REVIEW',status==200 and result['data']['state']=='REVIEW_REQUIRED'
                and result['data']['blocking_reasons']==['HUMAN_REVIEW_REQUIRED']
                and result['data']['workspace']['human_approval']['approved'] is False)
            check('HTTP-S08_NATIVE_PROCESSES',len(native)==1 and len({t['pid'] for t in native[0]['trace']})==3
                and native[0]['counts']['communication']==1 and native[0]['counts']['producer']==1
                and native[0]['counts']['estimator']==0 and native[0]['counts']['backend_mutations']==0
                and native[0]['counts']['external_llm']==0)
            status,_=await call('GET',path+'/result',owner='other')
            check('HTTP-S09_OWNER_403',status==403)
            status,replay=await call('POST','/agent/v1/runs',body,key='native-chain')
            check('HTTP-S10_REPLAY',status==202 and replay==accepted and len(native)==1)
            status,_=await call('POST',path+'/retry',{})
            check('HTTP-S11_G03_BLOCKED',status==409 and len(native)==1)
            status,_=await call('POST','/agent/v1/runs',{**body,'human_approval':True},key='bypass')
            check('HTTP-S12_APPROVAL_INPUT_BLOCKED',status==422 and len(native)==1)
    except BaseException as exc:
        failure=type(exc).__name__
    finally:
        server.should_exit=True
        try:await asyncio.wait_for(task,20)
        except BaseException as exc:failure=failure or type(exc).__name__
        with socket.socket() as probe:
            stopped=probe.connect_ex(('127.0.0.1',8010))!=0
        checks.append({'test_id':'HTTP-S13_SERVER_STOPPED','verdict':'PASS' if stopped else 'FAIL'})
        report={'mode':'offline_synthetic','bind':'127.0.0.1:8010','python':sys.version.split()[0],
            'failure':failure,'checks':checks,'requests':requests,'server_stopped':stopped,
            'native_executions':len(native),'external_backend_connections':0,'db_writes':0,'external_llm_calls':0,
            'note':'Synthetic auth callback; not production authentication or live Backend execution.'}
        for name,value in [('results.json',report),('native-chain.json',native)]:
            (destination/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
        (destination/'SHA256.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in destination.iterdir()},indent=2),encoding='utf-8')
        print(json.dumps({'passed':sum(c['verdict']=='PASS' for c in checks),'failed':sum(c['verdict']=='FAIL' for c in checks),
            'failure':failure,'server_stopped':stopped,'evidence':destination.relative_to(root).as_posix()}))
    return 0 if not failure and all(c['verdict']=='PASS' for c in checks) else 1

if __name__=='__main__':raise SystemExit(asyncio.run(main()))
