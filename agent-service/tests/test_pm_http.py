import asyncio
import unittest
from unittest.mock import AsyncMock
import httpx2
from agent_runtime import Principal
from pm_commands.dev_app import create_dev_app
from pm_commands.http_api import bearer_authorizer

TOKEN='synthetic-test-token-'+('x'*32)
class PMHTTPTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.app=create_dev_app(TOKEN)
        self.client=httpx2.AsyncClient(transport=httpx2.ASGITransport(app=self.app),base_url='http://isolated.invalid')
        self.headers={'Authorization':'Bearer '+TOKEN,'Idempotency-Key':'http-1'}
        self.request=dict(instruction_id='instruction-http-1',project_id=self.app.mock_backend.project_id,
            expected_project_revision=self.app.mock_backend.project['revision'],command='고객 문의를 분석해 주세요')
    async def asyncTearDown(self):
        await self.app.close(); await self.client.aclose()
        self.assertTrue(all(x['method']=='GET' for x in self.app.mock_backend.calls))
    async def post(self,request=None,headers=None):
        return await self.client.post('/agent/v1/pm/commands',json=request or self.request,headers=headers or self.headers)
    async def finish(self,response):
        await asyncio.gather(*list(self.app.tasks))
        return await self.client.get(response.json()['data']['poll_path'],headers=self.headers)
    async def test_async_common_adapter_end_to_end(self):
        accepted=await self.post(); self.assertEqual(accepted.status_code,202,accepted.text)
        result=await self.finish(accepted)
        self.assertEqual(result.status_code,200)
        data=result.json()['data']; self.assertEqual(data['status'],'REVIEW_REQUIRED',data)
        self.assertEqual(data['report']['run_id'],data['run_id'])
        self.assertEqual(data['report']['missing_information'],['shoot_date'])
        self.assertTrue(data['report']['human_review_required'])
    async def test_post_does_not_wait_for_slow_model(self):
        gate=asyncio.Event(); original=self.app.router._communication
        async def slow(payload):
            await gate.wait(); return await original(payload)
        self.app.router._communication=slow
        accepted=await asyncio.wait_for(self.post(),1)
        self.assertEqual(accepted.status_code,202)
        pending=await self.client.get(accepted.json()['data']['poll_path'],headers=self.headers)
        self.assertIn(pending.json()['data']['status'],['QUEUED','RUNNING'])
        gate.set(); self.assertEqual((await self.finish(accepted)).json()['data']['status'],'REVIEW_REQUIRED')
    async def test_idempotency_and_instruction_dedup(self):
        a,b=await asyncio.gather(self.post(),self.post())
        self.assertEqual(a.json()['data']['run_id'],b.json()['data']['run_id'])
        c=await self.post(headers={**self.headers,'Idempotency-Key':'alias'})
        self.assertEqual(a.json()['data']['run_id'],c.json()['data']['run_id'])
        conflict=await self.post({**self.request,'command':'prepare_client_questions'})
        self.assertEqual(conflict.status_code,409)
        self.assertEqual(len(self.app.jobs),1)
    async def test_auth_scope_and_owner(self):
        r=await self.client.post('/agent/v1/pm/commands',json=self.request)
        self.assertEqual(r.status_code,401)
        r=await self.post({**self.request,'project_id':'OTHER'})
        self.assertEqual(r.status_code,403)
        good=await self.post()
        self.app.authorize=bearer_authorizer(TOKEN,Principal('other-owner',{self.request['project_id']},{'pm:command','read','run'}))
        r=await self.client.get(good.json()['data']['poll_path'],headers=self.headers)
        self.assertEqual(r.status_code,403)
    async def test_stale_revision_job_blocked(self):
        a=await self.post({**self.request,'expected_project_revision':999})
        r=(await self.finish(a)).json()['data']
        self.assertEqual(r['status'],'BLOCKED')
        self.assertEqual(r['report']['errors'],['STALE_VERSION'])
    async def test_malformed_and_missing_key(self):
        r=await self.post(headers={'Authorization':'Bearer '+TOKEN})
        self.assertEqual(r.status_code,422)
        r=await self.client.post('/agent/v1/pm/commands',content='{"a":1,"a":2}',headers={**self.headers,'Content-Type':'application/json'})
        self.assertEqual(r.status_code,422)
        r=await self.post({**self.request,'approval':True})
        self.assertEqual(r.status_code,422)
    async def test_shutdown_pending_outcome_unknown(self):
        async def slow(payload): await asyncio.Event().wait()
        self.app.router._communication=slow
        a=await self.post(); await asyncio.sleep(0)
        await self.app.close()
        self.assertEqual(self.app.jobs[a.json()['data']['run_id']]['status'],'OUTCOME_UNKNOWN')
    async def test_cors_exact_origin(self):
        r=await self.client.options('/agent/v1/pm/commands',headers={'Origin':'http://127.0.0.1:5173'})
        self.assertEqual(r.status_code,204)
        self.assertEqual(r.headers['access-control-allow-origin'],'http://127.0.0.1:5173')
        r=await self.client.options('/agent/v1/pm/commands',headers={'Origin':'https://other.invalid'})
        self.assertEqual(r.status_code,403)
    async def test_job_timeout_and_capacity(self):
        self.app.job_timeout=.01
        async def slow(payload): await asyncio.Event().wait()
        self.app.router._communication=slow
        a=await self.post(); r=(await self.finish(a)).json()['data']
        self.assertEqual(r['status'],'OUTCOME_UNKNOWN')
        self.app.capacity=1
        r=await self.post({**self.request,'instruction_id':'new'},headers={**self.headers,'Idempotency-Key':'new'})
        self.assertEqual(r.status_code,503)
    async def test_live_app_not_allowed(self):
        from pm_commands.communication import CommunicationExecutor
        with self.assertRaisesRegex(ValueError,'LIVE_NOT_APPROVED'):
            create_dev_app(TOKEN,communication=CommunicationExecutor(mode='openai_live'))
    async def test_common_adapter_pagination(self):
        mock=self.app.mock_backend
        original=mock.handle; first=dict(mock.emails[0]); second={**first,'email_id':'SECOND','source_message_id':'SECOND-SOURCE'}
        calls=[]
        def page(request):
            if request.url.path.endswith('/emails'):
                calls.append(request.url.params.get('cursor'))
                return mock._success({'items':[second] if request.url.params.get('cursor') else [first],
                    'next_cursor':None if request.url.params.get('cursor') else 'page2'})
            return original(request)
        self.app.router.context.backend.adapter.client._transport=httpx2.MockTransport(page)
        result=await self.app.router.context.backend.get_project_emails(mock.project_id)
        self.assertEqual(len(result['data']['items']),2)
        self.assertEqual(calls,[None,'page2'])
    async def test_sdk_mock_mode_through_http(self):
        from test_pm_openai import OpenAIIntegrationTests
        from communication_agent import load_package
        from pm_commands.communication import CommunicationExecutor
        helper=OpenAIIntegrationTests()
        helper.mock=self.app.mock_backend; helper.calls=[]
        view=load_package()['scenarios']['missing_shoot_date']['view_model']
        helper.final={k:view[k] for k in ('analysis_result','draft_preview')}
        executor=CommunicationExecutor(mode='openai_live',transport=httpx2.MockTransport(helper.handler))
        self.app.router._communication=executor; self.app.router._source=executor.source
        result=(await self.finish(await self.post())).json()['data']
        self.assertEqual(result['status'],'REVIEW_REQUIRED',result)
        self.assertEqual(result['report']['source'],'openai_sdk_mock')
        self.assertFalse(result['report']['llm_called'])
    async def test_negotiator_trusted_context_through_http(self):
        import json
        from pathlib import Path
        from integration.backend import CommonBackendAdapter
        from pm_commands.backend_reader import CommonProjectReader
        from pm_commands.router import CommandRouter
        from pm_commands.specialists import SpecialistDispatcher
        from pm_commands.http_api import PMHTTPApp
        root=Path(__file__).resolve().parents[1]/'negotiator'
        data=json.loads((root/'demo/A.input.json').read_text(encoding='utf-8-sig'))
        config=json.loads((root/'demo/config.json').read_text(encoding='utf-8-sig'))
        records={r['operation_id']:r['payload'] for r in data['context']['backend_records']}
        pid=data['context']['project_id']; rev=records['B04']['data']['revision']
        def handler(request):
            if request.method!='GET': raise AssertionError('WRITE_FORBIDDEN')
            return httpx2.Response(200,json=records['B06' if request.url.path.endswith('/emails') else 'B04'])
        adapter=CommonBackendAdapter(base_url='https://backend.example.invalid',read_token='offline-read',agent_token='offline-agent',project_ids={pid},transport=httpx2.MockTransport(handler))
        payload=dict(request_json=json.dumps(data['request']),context_json=json.dumps(data['context']),run_context=data['run_context'],manifest=config['manifest'],synthetic_test_anchor=config['anchor'])
        specialists=SpecialistDispatcher({(pid,'analyze_client_response'):dict(project_id=pid,revision=rev,payload=payload)})
        reader=CommonProjectReader(adapter)
        app=PMHTTPApp(CommandRouter(reader,specialists=specialists),authorize=bearer_authorizer(TOKEN,Principal('admin',{pid},{'pm:command','read','run'})))
        try:
            async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app),base_url='http://isolated.invalid') as client:
                accepted=await client.post('/agent/v1/pm/commands',json=dict(instruction_id='neg-http',project_id=pid,expected_project_revision=rev,command='analyze_client_response'),headers=self.headers)
                self.assertEqual(accepted.status_code,202)
                await asyncio.gather(*list(app.tasks))
                result=(await client.get(accepted.json()['data']['poll_path'],headers=self.headers)).json()['data']
                self.assertEqual(result['status'],'REVIEW_REQUIRED',result)
                native=result['report']['native_result']
                self.assertEqual(native['outcome'],'ANALYZED')
                self.assertFalse(native['review_gate']['customer_acceptance_confirmed'])
        finally:
            await app.close(); await reader.close()
