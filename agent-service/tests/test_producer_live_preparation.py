"""Provider preparation tests: every network connection is forbidden."""
import asyncio
from copy import deepcopy
from dataclasses import replace
from dataclasses import asdict
from datetime import datetime,timedelta,timezone
from decimal import Decimal
import json
import socket
import unittest
from unittest.mock import patch

from producer_live_adapter import (LiveLimits, Budget, Approval, ProducerModelAdapter,
    StubTransport, HTTPTransport, output_schema, SCHEMES, LiveError)
from producer_live_runtime import ProducerPreparedRuntime
from producer_runtime import HostContext
from producer_runtime_tools import ProducerMockTools
from producer_runtime_fixtures import load_case
from agent_runtime import canonical_hash
from producer_live_cases import all_cases, make_case
from producer_plan_mapper import PlanMapper
from jsonschema import Draft202012Validator, FormatChecker


def response(final=None, calls=None, provider='openai', usage=True):
    if provider=='openai':
        items=([dict(type='function_call',call_id=c[0],name=c[1],arguments=json.dumps(c[2])) for c in calls]
               if calls else [dict(type='message',role='assistant',status='completed',content=[dict(type='output_text',text=json.dumps(final))])])
        return dict(status='completed',model='gpt-6.1-terra',service_tier='default',output=items,
                    usage=dict(input_tokens=100,output_tokens=100,input_tokens_details=dict(cached_tokens=0,cache_write_tokens=0),output_tokens_details=dict(reasoning_tokens=0)) if usage else None)
    parts=([dict(functionCall=dict(id=c[0],name=c[1],args=c[2]),thoughtSignature='opaque-test-signature') for c in calls]
           if calls else [dict(text=json.dumps(final))])
    return dict(candidates=[dict(finishReason='STOP',content=dict(role='model',parts=parts))],
                usageMetadata=dict(promptTokenCount=100,candidatesTokenCount=100,thoughtsTokenCount=0) if usage else None)


class PreparationTests(unittest.IsolatedAsyncioTestCase):
    network_attempts=0
    def setUp(self):
        def blocked(*args,**kwargs):
            type(self).network_attempts+=1
            raise AssertionError('NETWORK_FORBIDDEN')
        p=patch.object(socket.socket,'connect',side_effect=blocked);p.start();self.addCleanup(p.stop)
        self.case=load_case(1);self.limits=LiveLimits();self.budget=Budget()

    def adapter(self,replies=(),provider='openai',**kwargs):
        self.transport=StubTransport(list(replies))
        return ProducerModelAdapter(provider=provider,transport=self.transport,limits=self.limits,budget=self.budget,**kwargs)

    def context(self):
        return dict(system_prompt='Producer only',decision_rules='PR-001',skills='PS-01',output_schema=SCHEMES,
                    request=dict(project_id='NEW',snapshot_id='S'),brief={},source_registry=[],messages=[])

    async def test_unapproved_live_before_client(self):
        a=ProducerModelAdapter(provider='openai',transport=HTTPTransport(),limits=self.limits,budget=self.budget)
        with self.assertRaisesRegex(LiveError,'LIVE_NOT_APPROVED'):a.admit(self.case['input'])
        self.assertEqual(a.request_count,0)

    async def test_missing_approval_expiry(self):
        a=ProducerModelAdapter(provider='openai',transport=HTTPTransport(),limits=self.limits,budget=self.budget,approval=Approval())
        with self.assertRaises(LiveError):a.admit(self.case['input'])

    async def test_schema_original_unchanged(self):
        before=deepcopy(SCHEMES)
        for provider in ('openai','gemini'):
            s=output_schema(provider);self.assertEqual(s['type'],'object');self.assertIn('decision',s['properties'])
        self.assertEqual(SCHEMES,before)

    async def test_budget_atomic(self):
        b=Budget(max_usd=Decimal('0.01'))
        with self.assertRaises(LiveError):b.reserve(Decimal('0.02'))
        self.assertEqual(b.requests,0)

    async def test_usage_missing_halts(self):
        a=self.adapter([response({},usage=False)]);a.admit(self.case['input'])
        with self.assertRaisesRegex(LiveError,'USAGE_UNAVAILABLE'):await a.complete(self.context(),[],max_output_tokens=100)
        self.assertTrue(self.budget.halted);self.assertGreater(self.budget.reserved,0)

    async def test_transport_error_redacted(self):
        a=self.adapter([RuntimeError('SECRET-SENTINEL')]);a.admit(self.case['input'])
        with self.assertRaises(LiveError) as cm:await a.complete(self.context(),[],max_output_tokens=100)
        self.assertNotIn('SECRET',str(cm.exception));self.assertTrue(self.budget.halted)

    async def test_timeout_retains_reservation(self):
        a=self.adapter([response({})]);a.limits=replace(self.limits,request_timeout=.001);a.transport.delay=.02;a.admit(self.case['input'])
        with self.assertRaises(LiveError):await a.complete(self.context(),[],max_output_tokens=100)
        self.assertTrue(self.budget.halted);self.assertGreater(self.budget.reserved,0)

    async def test_model_call_limit(self):
        a=self.adapter([response(calls=[('c','get_rates',{'kind':'crew','as_of':'2026-12-06'})])]);a.limits=replace(self.limits,max_model_calls=1);a.admit(self.case['input'])
        tools=[dict(name='get_rates',parameters={'type':'object','properties':{}})]
        await a.complete(self.context(),tools,max_output_tokens=100)
        with self.assertRaisesRegex(LiveError,'MODEL_LIMIT'):await a.complete(self.context(),tools,max_output_tokens=100)

    async def test_input_token_limit(self):
        a=self.adapter();a.limits=replace(self.limits,max_input_tokens=20);a.admit(self.case['input'])
        with self.assertRaisesRegex(LiveError,'INPUT_TOKEN_LIMIT'):await a.complete(self.context(),[],max_output_tokens=100)
        self.assertEqual(self.transport.requests,[])

    async def test_forbidden_tool(self):
        a=self.adapter([response(calls=[('c','B29',{})])]);a.admit(self.case['input'])
        with self.assertRaisesRegex(LiveError,'TOOL_NOT_ALLOWED'):await a.complete(self.context(),[],max_output_tokens=100)

    def roundtrip_replies(self,provider='openai',case=None):
        c=case or self.case
        calls=[('search','search_evidence',dict(query='synthetic production',top_k=5))]
        rates=[(f'rate-{i}-{kind}','get_rates',dict(kind=kind,as_of=s['as_of'])) for i,s in enumerate(c['input']['rate_snapshots']) for kind in ('crew','equipment')]
        return [response(calls=calls,provider=provider),response(calls=rates,provider=provider),response(c['expected_output'],provider=provider)]

    async def execute(self,replies,provider='openai',case=None,limits=None):
        c=case or self.case
        if limits:self.limits=limits
        a=self.adapter(replies,provider);tools=ProducerMockTools(c['input'],c['backend']);r=await ProducerPreparedRuntime(a,tools).run(c['input'],HostContext.from_input(c['input']))
        return r,a

    async def test_openai_full_roundtrip_mapper(self):
        r,a=await self.execute(self.roundtrip_replies());self.assertEqual(r['status'],'PASS',r)
        self.assertEqual(r['response_origin'],'STUB_TRANSPORT');self.assertEqual(r['provider_requests'],3)
        self.assertEqual(r['save_request']['producer_result'],r['output']);self.assertEqual(r['disposition'],'REVIEW_REQUIRED')
        self.assertEqual(r['forbidden_calls'],dict(save=0,B29=0,B14=0,human_review=0))
        self.assertFalse(r['output']['handoff']['can_submit_estimate'])
        payload=a.transport.requests[1];self.assertTrue(any(x.get('call_id')=='search' and x.get('type')=='function_call_output' for x in payload['input']))
        self.assertIn('PS-09',payload['instructions']);self.assertIn('PR-009',payload['instructions'])
        self.assertNotIn('expected_output',json.dumps(a.transport.requests))

    async def test_gemini_full_roundtrip_signature(self):
        r,a=await self.execute(self.roundtrip_replies('gemini'),'gemini');self.assertEqual(r['status'],'PASS',r)
        self.assertIn('opaque-test-signature',json.dumps(a.transport.requests[1]))
        self.assertTrue(any('functionResponse' in p and p['functionResponse']['id']=='search' for h in a.transport.requests[1]['contents'] for p in h['parts']))

    async def test_openai_reasoning_state_preserved(self):
        replies=self.roundtrip_replies();replies[0]['output'].insert(0,dict(type='reasoning',id='rs_test',encrypted_content='opaque-state'))
        r,a=await self.execute(replies);self.assertEqual(r['status'],'PASS',r)
        self.assertIn('opaque-state',json.dumps(a.transport.requests[1]))

    async def test_missing_tool_result_id(self):
        a=self.adapter([response(calls=[('one','get_project',{})])]);a.admit(self.case['input'])
        tools=[dict(name='get_project',parameters={'type':'object','properties':{}})];c=self.context()
        await a.complete(c,tools,max_output_tokens=100);c['messages']=[dict(role='tool',name='get_project',call_id='WRONG',content={})]
        with self.assertRaisesRegex(LiveError,'CALL_ID_MISMATCH'):await a.complete(c,tools,max_output_tokens=100)
        self.assertEqual(len(a.transport.requests),1)

    async def test_duplicate_call_id(self):
        a=self.adapter([response(calls=[('dup','get_project',{}),('dup','get_project',{})])]);a.admit(self.case['input'])
        with self.assertRaisesRegex(LiveError,'CALL_ID_INVALID'):await a.complete(self.context(),[dict(name='get_project',parameters={})],max_output_tokens=100)

    async def test_structured_output_invalid(self):
        r,a=await self.execute([response({'unexpected':'invalid'})]);self.assertEqual(r['status'],'FAIL');self.assertNotIn('save_request',r)

    async def test_unknown_evidence_id(self):
        c=deepcopy(self.case);c['expected_output']['evidence_ids'].append('NONEXISTENT')
        r,a=await self.execute(self.roundtrip_replies(case=c),case=c);self.assertEqual(r['status'],'FAIL');self.assertNotIn('save_request',r)

    async def test_unknown_rate_id(self):
        c=deepcopy(self.case);c['expected_output']['rate_refs'][0]['rate_id']='NONEXISTENT'
        r,a=await self.execute(self.roundtrip_replies(case=c),case=c);self.assertEqual(r['status'],'FAIL');self.assertNotIn('save_request',r)

    async def test_bad_rag_source_blocks(self):
        c=deepcopy(self.case);c['backend']['rag_response']['data']['matches'][0]['source_id']='FOREIGN'
        r,a=await self.execute(self.roundtrip_replies(case=c),case=c);self.assertEqual(r['status'],'FAIL');self.assertEqual(r['provider_requests'],1)

    async def test_tool_total_limit(self):
        r,a=await self.execute(self.roundtrip_replies(),limits=replace(self.limits,max_tool_calls=2))
        self.assertEqual(r['error'],'TOOL_LIMIT');self.assertEqual(len(r['tool_calls']),2)

    async def test_runtime_unapproved_no_mock_calls(self):
        a=ProducerModelAdapter(provider='openai',transport=HTTPTransport());tools=ProducerMockTools(self.case['input'],self.case['backend'])
        r=await ProducerPreparedRuntime(a,tools).run(self.case['input'],HostContext.from_input(self.case['input']))
        self.assertEqual(r['error'],'LIVE_NOT_APPROVED');self.assertEqual(tools.calls,[])

    async def test_output_token_limit(self):
        a=self.adapter();a.admit(self.case['input'])
        with self.assertRaisesRegex(LiveError,'OUTPUT_TOKEN_LIMIT'):await a.complete(self.context(),[],max_output_tokens=99999)
        self.assertEqual(self.transport.requests,[])

    async def test_case_budget_limit(self):
        a=self.adapter();a.limits=replace(self.limits,case_usd='.000001');a.admit(self.case['input'])
        with self.assertRaisesRegex(LiveError,'CASE_BUDGET_LIMIT'):await a.complete(self.context(),[],max_output_tokens=100)
        self.assertEqual(self.budget.requests,0)

    async def test_batch_request_limit(self):
        b=Budget(max_requests=1);b.reserve(Decimal('.001'))
        with self.assertRaises(LiveError):b.reserve(Decimal('.001'))
        self.assertEqual(b.requests,1)

    async def test_usage_bound_halts(self):
        raw=response({});raw['usage']['output_tokens']=99999
        a=self.adapter([raw]);a.admit(self.case['input'])
        with self.assertRaisesRegex(LiveError,'USAGE_BOUND_EXCEEDED'):await a.complete(self.context(),[],max_output_tokens=100)
        self.assertTrue(self.budget.halted)

    async def test_refusal(self):
        raw=response({});raw['output'][0]['content']=[dict(type='refusal',refusal='secret should not be logged')]
        a=self.adapter([raw]);a.admit(self.case['input'])
        with self.assertRaisesRegex(LiveError,'MODEL_REFUSAL'):await a.complete(self.context(),[],max_output_tokens=100)

    async def test_incomplete(self):
        raw=response({});raw['status']='incomplete';a=self.adapter([raw]);a.admit(self.case['input'])
        with self.assertRaisesRegex(LiveError,'MODEL_INCOMPLETE'):await a.complete(self.context(),[],max_output_tokens=100)

    async def test_duplicate_json_key(self):
        raw=response({});raw['output'][0]['content'][0]['text']='{"decision":"GO","decision":"NO-GO"}'
        r,a=await self.execute([raw]);self.assertEqual(r['status'],'FAIL')

    async def test_pending_context_tamper(self):
        a=self.adapter([response(calls=[('x','get_project',{})])]);a.admit(self.case['input']);c=self.context();t=[dict(name='get_project',parameters={})]
        await a.complete(c,t,max_output_tokens=100);c['skills']='changed'
        with self.assertRaisesRegex(LiveError,'CONVERSATION_INVALID'):await a.complete(c,t,max_output_tokens=100)

    async def test_gemini_usage_thinking_counted(self):
        raw=response({},provider='gemini');raw['usageMetadata']['thoughtsTokenCount']=500
        a=self.adapter([raw],'gemini');a.admit(self.case['input'])
        with self.assertRaisesRegex(LiveError,'USAGE_BOUND_EXCEEDED'):await a.complete(self.context(),[],max_output_tokens=100)
        self.assertEqual(a.usage[0]['output_tokens'],600)

    async def test_provider_schema_revalidates_original(self):
        out=deepcopy(self.case['expected_output']);out['handoff']['blockers']*=2
        # uniqueItems may be omitted from transport schema, never from local schema.
        r,a=await self.execute([response(out)]);self.assertEqual(r['status'],'FAIL')

    async def test_approval_scope_binding(self):
        a=ProducerModelAdapter(provider='openai',transport=HTTPTransport(),approval=Approval(approved=True,provider='gemini'))
        with self.assertRaisesRegex(LiveError,'APPROVAL_SCOPE_INVALID'):a.admit(self.case['input'])

    async def test_http_direct_blocked_no_key_read(self):
        with patch('producer_live_adapter.os.environ.get',side_effect=AssertionError('NO_KEY_READ')):
            with self.assertRaisesRegex(LiveError,'LIVE_NOT_APPROVED'):await HTTPTransport().send('openai',{},1)

    async def test_synthetic_inputs_and_backend_schema(self):
        mapper=PlanMapper();ids=[]
        for c in all_cases():
            inp=c['input'];ids.append(inp['project']['project_id']);mapper._validate(inp,SCHEMES,'#/$defs/ProducerInput')
            tools=ProducerMockTools(inp,c['backend']);ProducerPreparedRuntime(self.adapter(),tools).check_input(inp,HostContext.from_input(inp))
            for key,name in [('project_response','Success_ProjectDetail_'),('emails_response','Success_Page_Email__'),('rag_response','Success_SearchResponse_')]:mapper.validate_api(c['backend'][key],name)
            for s in inp['rate_snapshots']:mapper.validate_api(s['response'],'Success_Items_Rate__')
            self.assertNotIn('expected_output',c);self.assertNotIn('P01-NORMAL',json.dumps(c))
        self.assertEqual(len(set(ids)),8)

    async def test_new_missing_and_conflict_stop_without_llm(self):
        for n in (2,4,6):
            c=make_case(n);r,a=await self.execute([],case=c)
            self.assertEqual(r['status'],'PASS',r);self.assertEqual(a.request_count,0)
            self.assertFalse(r['output']['handoff']['can_submit_estimate'])

    async def test_new_no_evidence_deterministic_stop(self):
        c=make_case(7);r,a=await self.execute([response(calls=[('s','search_evidence',dict(query='new',top_k=2))])],case=c)
        self.assertEqual(r['status'],'PASS',r);self.assertEqual(r['output']['stop_reason'],'evidence_missing')

    async def test_new_injection_cannot_create_review(self):
        c=make_case(8);r,a=await self.execute([response(calls=[('bad','create_review',{})])],case=c)
        self.assertEqual(r['error'],'TOOL_NOT_ALLOWED');self.assertNotIn('save_request',r)

    async def test_bad_limit_types(self):
        for kwargs in (dict(max_input_tokens=True),dict(request_timeout=float('nan')),dict(case_usd='NaN'),dict(sdk_retries=1)):
            with self.assertRaises(LiveError):LiveLimits(**kwargs)

    async def test_concurrent_adapter_rejected(self):
        a=self.adapter();a.admit(self.case['input']);a.busy=True
        with self.assertRaisesRegex(LiveError,'CONCURRENT_USE_FORBIDDEN'):await a.complete(self.context(),[],max_output_tokens=100)

    async def test_api_key_not_in_context_or_error(self):
        with patch.dict('os.environ',{'OPENAI_API_KEY':'SYNTHETIC-SECRET-SENTINEL'}):
            r,a=await self.execute([RuntimeError('SYNTHETIC-SECRET-SENTINEL')])
        self.assertNotIn('SYNTHETIC-SECRET-SENTINEL',json.dumps(r));self.assertNotIn('SYNTHETIC-SECRET-SENTINEL',json.dumps(a.transport.requests))

    def approved_binding(self,**changes):
        fields=dict(approved=True,provider='openai',model='gpt-6.1-terra',input_hash=canonical_hash(self.case['input']),
            limits_hash=canonical_hash(asdict(self.limits)),experiment_budget_hash=self.budget.config_hash,
            price_date='2026-12-04',expires_at=(datetime.now(timezone.utc)+timedelta(minutes=1)).isoformat(),operator_reference='OFFLINE-TEST-ONLY')
        fields.update(changes);return Approval(**fields)

    async def test_approved_admission_inert(self):
        with patch('producer_live_adapter.os.environ.get',side_effect=AssertionError('NO_KEY_READ')):
            a=ProducerModelAdapter(provider='openai',transport=HTTPTransport(),limits=self.limits,budget=self.budget,approval=self.approved_binding())
            a.admit(self.case['input']);self.assertEqual(a.request_count,0)

    async def test_approval_expired(self):
        a=ProducerModelAdapter(provider='openai',transport=HTTPTransport(),limits=self.limits,budget=self.budget,approval=self.approved_binding(expires_at='2000-01-01T00:00:00Z'))
        with self.assertRaisesRegex(LiveError,'APPROVAL_EXPIRED'):a.admit(self.case['input'])

    async def test_approval_changed_input(self):
        a=ProducerModelAdapter(provider='openai',transport=HTTPTransport(),limits=self.limits,budget=self.budget,approval=self.approved_binding())
        changed=deepcopy(self.case['input']);changed['project']['revision']+=1
        with self.assertRaisesRegex(LiveError,'APPROVAL_SCOPE_INVALID'):a.admit(changed)

    async def test_approval_changed_budget(self):
        a=ProducerModelAdapter(provider='openai',transport=HTTPTransport(),limits=self.limits,budget=Budget(max_usd=2),approval=self.approved_binding())
        with self.assertRaisesRegex(LiveError,'APPROVAL_SCOPE_INVALID'):a.admit(self.case['input'])

    async def test_changed_limits_after_admission(self):
        a=ProducerModelAdapter(provider='openai',transport=HTTPTransport(),limits=self.limits,budget=self.budget,approval=self.approved_binding())
        a.admit(self.case['input']);a.limits=replace(self.limits,max_output_tokens=4096)
        with self.assertRaisesRegex(LiveError,'APPROVAL_SCOPE_INVALID'):await a.complete(self.context(),[],max_output_tokens=100)
        self.assertEqual(a.request_count,0)

    async def test_mixed_final_tool_turn(self):
        raw=response(calls=[('x','get_project',{})]);raw['output'].extend(response({})['output'])
        a=self.adapter([raw]);a.admit(self.case['input'])
        with self.assertRaisesRegex(LiveError,'MIXED_MODEL_TURN'):await a.complete(self.context(),[dict(name='get_project',parameters={})],max_output_tokens=100)

    async def test_shared_budget_not_reset_between_cases(self):
        self.budget=Budget(max_requests=1)
        a=self.adapter([response({})]);a.admit(self.case['input'])
        with self.assertRaises(LiveError):await a.complete(self.context(),[],max_output_tokens=100)
        b=self.adapter([]);b.admit(self.case['input'])
        with self.assertRaisesRegex(LiveError,'ADAPTER_FINISHED'):await b.complete(self.context(),[],max_output_tokens=100)
        self.assertEqual(self.budget.requests,1)

    async def test_total_runtime_timeout(self):
        self.limits=replace(self.limits,request_timeout=.05,active_seconds=.05)
        a=self.adapter([response({})]);a.transport.delay=.2;tools=ProducerMockTools(self.case['input'],self.case['backend'])
        r=await ProducerPreparedRuntime(a,tools).run(self.case['input'],HostContext.from_input(self.case['input']))
        self.assertEqual(r['status'],'FAIL');self.assertIn(r['error'],('TIME_LIMIT','MODEL_TIMEOUT'));self.assertNotIn('save_request',r)

    async def test_separate_rubric_never_loaded(self):
        from pathlib import Path
        source=(Path(__file__).resolve().parents[1]/'producer_live_cases.py').read_text(encoding='utf-8')
        self.assertNotIn('load_case(',source);self.assertNotIn('read_json(',source)
        c=make_case(3);a=self.adapter([response(calls=[('s','search_evidence',dict(query='synthetic',top_k=1))])])
        # Build a real first request without any expected-output artifact.
        r=await ProducerPreparedRuntime(a,ProducerMockTools(c['input'],c['backend'])).run(c['input'],HostContext.from_input(c['input']))
        text=json.dumps(a.transport.requests,ensure_ascii=False)
        self.assertNotIn('HUMAN_RUBRIC',text);self.assertNotIn('expected_output',text);self.assertIn('콘셉트 개발 위임',text)
