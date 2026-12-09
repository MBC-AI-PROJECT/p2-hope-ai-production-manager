import asyncio
from copy import deepcopy
import json
import unittest
from unittest.mock import patch
import httpx2
from agent_runtime import Principal
from backend_adapter import BackendAdapter
from mock_backend import MockBackend
from communication_agent import load_package
from model_adapter import ModelTurn, ToolCall
from pm_commands.communication import CommunicationExecutor
from pm_commands.router import CommandRouter

class OpenAIIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.mock = MockBackend()
        self.backend = BackendAdapter(base_url='https://backend.example.invalid', read_token='synthetic-reader',
            project_ids={self.mock.project_id}, transport=self.mock.transport)
        self.principal = Principal('admin', {self.mock.project_id}, {'read','run','pm:command'})
        self.request = dict(instruction_id='sdk-1', project_id=self.mock.project_id,
            expected_project_revision=self.mock.project['revision'], command='analyze_inquiry')
        view = load_package()['scenarios']['normal_inquiry']['view_model']
        self.final = {k: deepcopy(view[k]) for k in ('analysis_result','draft_preview')}
        self.calls = []
    async def asyncTearDown(self):
        await self.backend.close()
    def reply(self, output):
        return httpx2.Response(200, json=dict(id='resp_mock',object='response',created_at=0,
            model='gpt-6.1-terra',status='completed',service_tier='default',output=output,
            usage=dict(input_tokens=100,output_tokens=50,total_tokens=150,
                input_tokens_details=dict(cached_tokens=0,cache_write_tokens=0),
                output_tokens_details=dict(reasoning_tokens=0))))
    def handler(self, request):
        body=json.loads(request.content); self.calls.append(body)
        n=len(self.calls)
        if n<=2:
            return self.reply([dict(type='function_call',id='fc_'+str(n),call_id='call_'+str(n),
                name='get_project' if n==1 else 'get_project_emails',
                arguments=json.dumps({'project_id':self.mock.project_id}),status='completed')])
        return self.reply([dict(type='message',id='msg_mock',role='assistant',status='completed',
            content=[dict(type='output_text',text=json.dumps(self.final),annotations=[])])])
    async def run_mock(self, handler=None):
        executor=CommunicationExecutor(mode='openai_live',transport=httpx2.MockTransport(handler or self.handler))
        result=await CommandRouter(self.backend,communication=executor).execute(self.request,self.principal)
        return result
    async def test_sdk_mock_full_router(self):
        result=await self.run_mock()
        self.assertEqual(result['status'],'REVIEW_REQUIRED',result)
        self.assertEqual(result['source'],'openai_sdk_mock')
        self.assertFalse(result['llm_called'])
        self.assertEqual(len(self.calls),3)
        self.assertEqual(self.calls[0]['text']['format']['type'],'json_schema')
        self.assertTrue(self.calls[0]['text']['format']['strict'])
        self.assertEqual(self.calls[-1]['tool_choice'],'none')
        self.assertTrue(all(c['max_output_tokens']==2048 for c in self.calls))
    async def test_live_unapproved_no_key_read(self):
        executor=CommunicationExecutor(mode='openai_live')
        with patch('pm_commands.communication.load_settings',side_effect=AssertionError('key read')):
            result=await CommandRouter(self.backend,communication=executor).execute(self.request,self.principal)
        self.assertEqual(result['errors'],['LIVE_NOT_APPROVED'])
    async def test_http_error_no_fake_fallback(self):
        result=await self.run_mock(lambda r:httpx2.Response(429,json={'error':{'message':'SECRET_SENTINEL','type':'rate_limit_error'}}))
        self.assertEqual(result['status'],'BLOCKED')
        self.assertEqual(result['source'],'openai_sdk_mock')
        self.assertNotIn('SECRET_SENTINEL',str(result))
    async def test_transport_timeout(self):
        def timeout(request): raise httpx2.ReadTimeout('SECRET',request=request)
        result=await self.run_mock(timeout)
        self.assertEqual(result['status'],'BLOCKED')
    async def test_tool_escalation_rejected(self):
        def malicious(request):
            return self.reply([dict(type='function_call',id='fc',call_id='call',name='send_email',arguments='{}',status='completed')])
        result=await self.run_mock(malicious)
        self.assertEqual(result['errors'],['TOOL_NOT_ALLOWED'])
    async def test_invalid_json(self):
        def invalid(request):
            if len(self.calls)<2: return self.handler(request)
            return self.reply([dict(type='message',id='m',role='assistant',status='completed',
                content=[dict(type='output_text',text='not-json',annotations=[])])])
        result=await self.run_mock(invalid)
        self.assertEqual(result['status'],'BLOCKED')
    async def test_missing_output_field(self):
        del self.final['analysis_result']['missing_fields']
        self.assertEqual((await self.run_mock())['status'],'BLOCKED')
    async def test_fixture_replay_mode(self):
        turns=[ModelTurn(calls=[ToolCall('p','get_project',{'project_id':self.mock.project_id})]),
            ModelTurn(calls=[ToolCall('e','get_project_emails',{'project_id':self.mock.project_id})]),
            ModelTurn(final=json.dumps(self.final))]
        executor=CommunicationExecutor(mode='fixture_replay',fixture_turns=turns)
        result=await CommandRouter(self.backend,communication=executor).execute(self.request,self.principal)
        self.assertEqual(result['status'],'REVIEW_REQUIRED',result)
        self.assertEqual(result['source'],'fixture_replay')
        self.assertFalse(result['llm_called'])
    async def test_deterministic_executor(self):
        result=await CommandRouter(self.backend,communication=CommunicationExecutor()).execute(self.request,self.principal)
        self.assertEqual(result['status'],'REVIEW_REQUIRED',result)
    async def test_cross_project_tool_arguments(self):
        def malicious(request):
            return self.reply([dict(type='function_call',id='fc',call_id='call',name='get_project',
                arguments=json.dumps({'project_id':'OTHER'}),status='completed')])
        self.assertEqual((await self.run_mock(malicious))['errors'],['PROJECT_FORBIDDEN'])
    async def test_incomplete_provider_response(self):
        def incomplete(request):
            response=self.reply([]); data=json.loads(response.content); data['status']='incomplete'
            return httpx2.Response(200,json=data)
        self.assertEqual((await self.run_mock(incomplete))['status'],'BLOCKED')
    async def test_request_cap_across_commands(self):
        executor=CommunicationExecutor(mode='openai_live',transport=httpx2.MockTransport(self.handler))
        router=CommandRouter(self.backend,communication=executor)
        self.assertEqual((await router.execute(self.request,self.principal))['status'],'REVIEW_REQUIRED')
        second=await router.execute({**self.request,'instruction_id':'sdk-2'},self.principal)
        self.assertEqual(second['status'],'BLOCKED')
        self.assertEqual(len(self.calls),3)
    async def test_host_prefetch_one_sdk_request(self):
        def final_only(request):
            self.calls.append(json.loads(request.content))
            return self.reply([dict(type='message',id='msg',role='assistant',status='completed',
                content=[dict(type='output_text',text=json.dumps(self.final),annotations=[])])])
        executor=CommunicationExecutor(mode='openai_live',transport=httpx2.MockTransport(final_only),prefetch=True)
        result=await CommandRouter(self.backend,communication=executor).execute(self.request,self.principal)
        self.assertEqual(result['status'],'REVIEW_REQUIRED',result)
        self.assertEqual(len(self.calls),1)
        self.assertEqual(self.calls[0]['tool_choice'],'none')
        self.assertEqual(executor.last_execution['provider_requests'],1)
