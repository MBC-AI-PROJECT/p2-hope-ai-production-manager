"""One-shot loopback 8012 HTTP smoke; always shuts down its own server."""
import asyncio
import json
from pathlib import Path
import secrets
import socket
import time
import httpx2
import uvicorn
from .dev_app import create_dev_app

def reserve_port():
    sock=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    if hasattr(socket,'SO_EXCLUSIVEADDRUSE'): sock.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
    try: sock.bind(('127.0.0.1',8012)); sock.listen(128)
    except BaseException: sock.close(); raise
    return sock

async def main():
    evidence=Path(__file__).parent/'evidence/step04-local-http.json'
    try: sock=reserve_port()
    except OSError:
        evidence.write_text(json.dumps({'status':'BLOCKED','reason':'PORT_8012_UNAVAILABLE'}))
        print('PORT_8012_UNAVAILABLE'); return 1
    token=secrets.token_urlsafe(32)
    app=create_dev_app(token)
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=8012,log_level='critical',access_log=False))
    task=asyncio.create_task(server.serve(sockets=[sock]))
    records={'scope':'LOOPBACK_HTTP_ONLY','address':'127.0.0.1:8012','backend':'MockTransport','paid_llm_calls':0}
    try:
        for _ in range(150):
            if server.started: break
            if task.done(): raise RuntimeError('SERVER_START_FAILED')
            await asyncio.sleep(.02)
        if not server.started: raise RuntimeError('SERVER_START_TIMEOUT')
        request=dict(instruction_id='http-smoke-1',project_id=app.mock_backend.project_id,
            expected_project_revision=app.mock_backend.project['revision'],command='고객 질문 초안 생성')
        headers={'Authorization':'Bearer '+token,'Idempotency-Key':'http-smoke-1'}
        async with httpx2.AsyncClient(base_url='http://127.0.0.1:8012',trust_env=False,timeout=5) as client:
            start=time.monotonic()
            response=await client.post('/agent/v1/pm/commands',json=request,headers=headers)
            records['submit_ms']=round((time.monotonic()-start)*1000,2)
            records['post']={'method':'POST','path':'/agent/v1/pm/commands','request':request,
                'http_status':response.status_code,'response':response.json()}
            if response.status_code!=202: raise RuntimeError('POST_FAILED')
            path=response.json()['data']['poll_path']
            for _ in range(100):
                poll=await client.get(path,headers=headers)
                if poll.json()['data']['status'] not in ('QUEUED','RUNNING'): break
                await asyncio.sleep(.05)
            records['get']={'method':'GET','path':path,'http_status':poll.status_code,'response':poll.json()}
            unauthorized=await client.get(path)
            records['unauthorized']={'http_status':unauthorized.status_code,'response':unauthorized.json()}
            conflict=await client.post('/agent/v1/pm/commands',json={**request,'command':'analyze_inquiry'},headers=headers)
            records['conflict']={'http_status':conflict.status_code,'response':conflict.json()}
            if poll.status_code!=200 or poll.json()['data']['status']!='REVIEW_REQUIRED' or unauthorized.status_code!=401 or conflict.status_code!=409:
                raise RuntimeError('HTTP_ASSERTION_FAILED')
            records['status']='PASS'
    except Exception as exc:
        records.update(status='FAIL',error_type=type(exc).__name__)
    finally:
        server.should_exit=True
        await asyncio.wait_for(task,5)
        sock.close()
        records['server_stopped']=True
        evidence.write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:records[k] for k in ('status','server_stopped','paid_llm_calls')}))
    return 0 if records['status']=='PASS' else 1

if __name__=='__main__': raise SystemExit(asyncio.run(main()))
