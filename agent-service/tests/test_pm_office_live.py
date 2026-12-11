"""Live wiring tests use SDK MockTransport only; never local keys or network."""
import asyncio
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

import httpx2
from test_pm_office_http_reader import HTTPReaderTests
from integration.native import NativeAdapter
from pm_commands.communication import CommunicationExecutor
from pm_commands.live_session import LiveSession,approved_executor
from pm_commands.office_adapter import OfficeMessageReader,OfficeContextBuilder
from pm_commands.office_http_app import create_office_http_app,from_env
from pm_commands.office_response import validate_response


class OfficeLiveTests(HTTPReaderTests):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.temp=tempfile.TemporaryDirectory()
        self.sdk_calls=[];self.token_count=2000;self.provider_status=200
        self.session=LiveSession(Path(self.temp.name)/'budget.json')
        self.executor=CommunicationExecutor(mode='openai_live',transport=httpx2.MockTransport(self.provider),
            prefetch=True,request_gate=self.session,local_file=None)
        self.executor.budget=self.session.budget
        await self.client.aclose();await self.app.close()
        self.app=create_office_http_app(self.token,self.key,self.reader_token,transport=httpx2.MockTransport(self.backend),
            clock=lambda:self.now,communication=self.executor)
        self.client=httpx2.AsyncClient(transport=httpx2.ASGITransport(app=self.app),base_url='http://agent.test',trust_env=False)
        self.reader=OfficeMessageReader(transport=httpx2.MockTransport(lambda r:httpx2.Response(200,json=
            {'items':self.data['OFFICE-PRJ-001']['messages']} if r.url.path.endswith('/messages') else self.data['OFFICE-PRJ-001']['project'])),
            project_ids={'OFFICE-PRJ-001'},client_authors={'OFFICE-PRJ-001':{'client-a'}})
        _,inp=await OfficeContextBuilder(self.reader).build('OFFICE-PRJ-001',3,message_id='OFFICE-MSG-002')
        # Generate test-provider output with the existing offline implementation;
        # this is NOT a live failure fallback.
        native=await NativeAdapter('communication').communication({'input':inp,'key':'fixture-generation'})
        self.output=native['snapshot']['data']['communication_result']

    async def asyncTearDown(self):
        await self.reader.close();await super().asyncTearDown();self.temp.cleanup()

    def provider(self,request):
        self.sdk_calls.append(request.url.path)
        if self.provider_status!=200:return httpx2.Response(self.provider_status,json={'error':{'message':'synthetic failure','type':'server_error'}})
        if request.url.path.startswith('/v1/models/'):
            return httpx2.Response(200,json={'id':'gpt-6.1-terra','object':'model','created':0,'owned_by':'synthetic'})
        data=json.loads(request.content)
        if request.url.path.endswith('/input_tokens'):
            self.count_request=data
            return httpx2.Response(200,json={'object':'response.input_tokens','input_tokens':self.token_count})
        self.generation=data
        return httpx2.Response(200,json=dict(id='resp_mock',object='response',created_at=0,model='gpt-6.1-terra',
            status='completed',service_tier='default',output=[dict(type='message',id='msg',role='assistant',status='completed',
                content=[dict(type='output_text',text=json.dumps(self.output),annotations=[])])],
            usage=dict(input_tokens=2000,output_tokens=600,total_tokens=2600,
                input_tokens_details=dict(cached_tokens=0,cache_write_tokens=0),output_tokens_details=dict(reasoning_tokens=0))))

    async def result(self,body=None):
        accepted=await self.post(body)
        self.assertEqual(accepted.status_code,202)
        await asyncio.gather(*list(self.app.tasks))
        path=accepted.json()['data']['poll_path']
        response=await self.client.get(path,headers=self.headers(body,method='GET',path=path))
        validate_response(response.json(),'GET','openai_sdk_mock')
        return response.json()['data']

    async def test_live_wiring_sdk_mock_one_generation(self):
        data=await self.result()
        self.assertEqual(data['status'],'REVIEW_REQUIRED',data)
        self.assertEqual(data['source'],'openai_sdk_mock');self.assertFalse(data['report']['llm_called'])
        self.assertEqual(len(self.sdk_calls),3)
        self.assertEqual(self.generation['tool_choice'],'none')
        self.assertEqual(self.generation['max_output_tokens'],2048)
        for name in ('model','input','instructions','tools','text','reasoning'):
            self.assertEqual(self.count_request[name],self.generation[name])
        self.assertEqual(self.session.record['reserved_usd'],'0.036480')
        self.assertEqual(data['report']['customer_delivery'],'NOT_REQUESTED')
        self.assertIn('고객의 제작 목적',data['report']['inquiry_summary'])
        self.assertEqual(len(data['report']['execution']['usage']),1)

    async def test_live_wire_includes_structured_form_without_repeating_it_in_draft(self):
        form = {'shoot_date': '2026-12-10', 'budget_krw': 5000000}
        self.data['OFFICE-PRJ-001']['project']['requirements'] = form
        data = await self.result()
        self.assertEqual(data['status'], 'REVIEW_REQUIRED', data)
        report = data['report']
        self.assertEqual(report['confirmed_conditions']['shoot_date'], form['shoot_date'])
        self.assertEqual(report['confirmed_conditions']['budget_krw'], form['budget_krw'])
        self.assertNotIn('shoot_date', report['missing_information'])
        self.assertFalse(any(q['field'] in form for q in report['client_questions_draft']['questions']))
        self.assertIn('customer_form_requirements', json.dumps(self.generation))
        self.assertEqual(len(self.sdk_calls), 3)

    async def test_live_input_limit_stops_before_generation(self):
        self.token_count=8001;data=await self.result()
        self.assertEqual(data['status'],'BLOCKED');self.assertEqual(len(self.sdk_calls),2)
        self.assertNotEqual(data['source'],'deterministic_fake')

    async def test_live_provider_failure_no_retry_no_fallback(self):
        self.provider_status=403;data=await self.result()
        self.assertEqual(data['status'],'BLOCKED');self.assertEqual(len(self.sdk_calls),1)
        self.assertEqual(self.session.record['status'],'STOPPED')

    async def test_live_single_inquiry_and_restart_budget_not_reset(self):
        first=await self.result();self.assertEqual(first['status'],'REVIEW_REQUIRED')
        again=await self.result();self.assertEqual(again['run_id'],first['run_id']);self.assertEqual(len(self.sdk_calls),3)
        changed=await self.result({**self.body,'instruction_id':'another'})
        self.assertEqual(changed['status'],'BLOCKED');self.assertEqual(len(self.sdk_calls),3)
        with self.assertRaises(FileExistsError):LiveSession(self.session.path)

    async def test_live_approval_and_local_key_boundaries(self):
        with patch.dict(os.environ,{'P2_PM_MODEL_MODE':'openai_live'},clear=True):
            with self.assertRaisesRegex(ValueError,'LIVE_NOT_APPROVED'):from_env()
        with patch.dict(os.environ,{'P2_PM_LIVE_APPROVED':'1','OPENAI_MODEL':'wrong'},clear=True):
            with self.assertRaisesRegex(ValueError,'MODEL_NOT_APPROVED'):approved_executor()

    async def test_live_invalid_model_output_stops(self):
        self.output={'approval':'APPROVED','customer_delivery':'SENT'}
        data=await self.result();self.assertEqual(data['status'],'BLOCKED');self.assertIsNone(data['report']['client_questions_draft'])

    async def test_explicit_live_http_gate_with_mock_sdk_only(self):
        # Exercise the actual live-labelled HTTP branch; provider remains MockTransport.
        self.executor.source='openai_live'
        with self.assertRaisesRegex(ValueError,'LIVE_NOT_APPROVED_FOR_STEP04'):
            create_office_http_app(self.token,self.key,self.reader_token,communication=self.executor)
        await self.client.aclose();await self.app.close()
        self.app=create_office_http_app(self.token,self.key,self.reader_token,transport=httpx2.MockTransport(self.backend),
            clock=lambda:self.now,communication=self.executor,allow_live=True)
        self.client=httpx2.AsyncClient(transport=httpx2.ASGITransport(app=self.app),base_url='http://agent.test',trust_env=False)
        accepted=await self.post();self.assertEqual(accepted.status_code,202)
        await asyncio.gather(*list(self.app.tasks));path=accepted.json()['data']['poll_path']
        result=await self.client.get(path,headers=self.headers(method='GET',path=path))
        validate_response(result.json(),'GET','openai_live')
        self.assertEqual(result.json()['data']['status'],'REVIEW_REQUIRED')
        self.assertEqual(len(self.sdk_calls),3)
