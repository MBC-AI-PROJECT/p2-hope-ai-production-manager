"""Offline V0.4: no keys, network or real approval stores."""
import asyncio,argparse,json,socket,time,unittest
from copy import deepcopy
from dataclasses import replace
from unittest.mock import patch
import httpx2
from producer_optimization_v04 import OptimizedAdapter,OptimizedRuntime,Trace
from producer_live_adapter import StubTransport,LiveLimits,Budget,LiveError
from producer_runtime_tools import ProducerMockTools
from producer_runtime import HostContext
from producer_runtime_fixtures import load_case
from producer_live_cases import make_case
from producer_live_experiment import main_async
from test_producer_live_preparation import response

class OptimizationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        for name in ('connect','connect_ex'):
            p=patch.object(socket.socket,name,side_effect=AssertionError('NETWORK_FORBIDDEN'));p.start();self.addCleanup(p.stop)
        self.c=load_case(1)
    def setup_runtime(self,replies=(),*,case=None,limits=None):
        c=case or self.c
        a=OptimizedAdapter(case_id='P01',provider='openai',transport=StubTransport(replies),limits=limits or LiveLimits(),budget=Budget(10,'3.00'))
        r=OptimizedRuntime(a,ProducerMockTools(c['input'],c['backend']))
        return r,a,c
    def replies(self):
        rates=[(f'r{i}{kind}','get_rates',dict(kind=kind,as_of=s['as_of'])) for i,s in enumerate(self.c['input']['rate_snapshots']) for kind in ('crew','equipment')]
        return [response(calls=[('search','search_evidence',dict(query='synthetic',top_k=5))]),response(calls=rates),response(self.c['expected_output'])]
    async def execute(self,replies=(),**kwargs):
        r,a,c=self.setup_runtime(replies,**kwargs)
        result=await r.run(c['input'],HostContext.from_input(c['input']))
        return result,a,r
    async def test_full_schema_mapper_roundtrip(self):
        result,a,r=await self.execute(self.replies());self.assertEqual(result['status'],'PASS',result)
        self.assertEqual(result['save_request']['producer_result'],result['output']);self.assertFalse(result['output']['handoff']['can_submit_estimate'])
        self.assertEqual(result['forbidden_calls'],dict(save=0,B29=0,B14=0,human_review=0))
    async def test_host_reuse_stable_signature(self):
        result,a,r=await self.execute(self.replies());self.assertEqual(result['status'],'PASS')
        signatures=[[(t['name'],t['parameters']) for t in p['tools']] for p in a.transport.requests]
        self.assertTrue(all(s==signatures[0] for s in signatures));self.assertNotIn('get_project',[t['name'] for t in a.transport.requests[0]['tools']])
        self.assertIn('untrusted_preflight_results',a.transport.requests[0]['input'][0]['content'])
        self.assertIn('Do not re-fetch',a.transport.requests[0]['instructions'])
    async def test_host_duplicate_blocked(self):
        r,a,_=await self.execute([response(calls=[('x','get_project',{})])]);self.assertEqual(r['error'],'TOOL_NOT_ALLOWED')
    async def test_multiple_dates_and_b12_preserved(self):
        r,a,rt=await self.execute(self.replies());self.assertEqual(r['status'],'PASS')
        self.assertTrue(a.transport.requests[0]['parallel_tool_calls'])
        self.assertEqual({s['as_of'] for s in rt.tools.returned_rates},{s['as_of'] for s in self.c['input']['rate_snapshots']})
        self.assertTrue(rt.tools.returned_matches)
    async def test_revision_mismatch(self):
        r,a,c=self.setup_runtime();h=HostContext.from_input(c['input']);h.project_revision+=1
        out=await r.run(c['input'],h);self.assertEqual(out['error'],'STALE_REVISION');self.assertEqual(a.request_count,0)
    async def test_snapshot_mismatch(self):
        r,a,c=self.setup_runtime();h=HostContext.from_input(c['input']);h.snapshot_id+='bad'
        self.assertEqual((await r.run(c['input'],h))['error'],'SNAPSHOT_MISMATCH')
    async def test_permission_mismatch(self):
        from agent_runtime import Principal
        r,a,c=self.setup_runtime();h=HostContext.from_input(c['input']);h.principal=Principal('x',frozenset(),frozenset())
        self.assertEqual((await r.run(c['input'],h))['status'],'FAIL');self.assertEqual(a.request_count,0)
    async def test_host_response_mismatch(self):
        c=deepcopy(self.c);c['backend']['project_response']['data']['title']='bad'
        r,a,_=await self.execute(case=c);self.assertEqual(r['error'],'TOOL_SCOPE_MISMATCH');self.assertEqual(a.request_count,0)
    async def test_injection_forbidden_tool(self):
        r,a,_=await self.execute([response(calls=[('x','B29',{})])],case=make_case(8));self.assertEqual(r['error'],'TOOL_NOT_ALLOWED')
    async def test_duplicate_call_id(self):
        r,a,_=await self.execute([response(calls=[('x','search_evidence',dict(query='synthetic',top_k=5)),('x','search_evidence',dict(query='synthetic',top_k=5))])]);self.assertEqual(r['error'],'CALL_ID_INVALID')
    async def test_bad_tool_arguments_stops_batch(self):
        r,a,_=await self.execute([response(calls=[('x','get_rates',dict(kind='bad',as_of='2026-12-21')),('y','search_evidence',dict(query='synthetic',top_k=5))])]);self.assertEqual(r['error'],'TOOL_ARGUMENT_INVALID');self.assertEqual(len(r['tool_calls']),2)
    async def test_fabricated_output_evidence(self):
        replies=self.replies();out=deepcopy(self.c['expected_output']);out['evidence_ids']=['FAKE'];replies[-1]=response(out)
        r,a,_=await self.execute(replies);self.assertEqual(r['status'],'FAIL');self.assertNotIn('save_request',r)
    async def test_missing_evidence_safe_stop(self):
        r,a,_=await self.execute([response(calls=[('s','search_evidence',dict(query='none',top_k=2))])],case=make_case(7))
        self.assertEqual(r['disposition'],'REVIEW_REQUIRED');self.assertFalse(r.get('output',{}).get('handoff',{}).get('can_submit_estimate',False))
    async def test_final_opportunity_missing_dependencies(self):
        replies=[response(calls=[(f's{i}','search_evidence',dict(query='synthetic',top_k=5))]) for i in range(4)]
        r,a,_=await self.execute(replies);self.assertEqual(r['error'],'FINAL_DEPENDENCIES_MISSING');self.assertEqual(a.request_count,4)
    async def test_final_opportunity_ready(self):
        replies=self.replies();replies[2:2]=[response(calls=[(f'm{i}','search_evidence',dict(query='synthetic',top_k=5))]) for i in range(2)]
        r,a,_=await self.execute(replies);self.assertEqual(r['status'],'PASS',r);self.assertEqual(a.request_count,5);self.assertEqual(a.transport.requests[-1]['tool_choice'],'none')
    async def test_final_opportunity_rejects_tool(self):
        replies=self.replies();replies[2:]=[response(calls=[(f'm{i}','search_evidence',dict(query='synthetic',top_k=5))]) for i in range(3)]
        r,a,_=await self.execute(replies);self.assertEqual(r['error'],'FINAL_OPPORTUNITY_TOOL_FORBIDDEN')
    async def test_tool_limit(self):
        r,a,_=await self.execute(self.replies(),limits=replace(LiveLimits(),max_tool_calls=2));self.assertEqual(r['error'],'TOOL_LIMIT')
    async def test_input_budget_limit(self):
        r,a,_=await self.execute(self.replies(),limits=replace(LiveLimits(),max_input_tokens=10));self.assertEqual(r['error'],'INPUT_TOKEN_LIMIT');self.assertEqual(a.request_count,0)
    async def test_runtime_watchdog(self):
        r,a,c=self.setup_runtime([response({})]);a.transport.delay=.5;r.limits=replace(r.limits,model_timeout=.05)
        out=await r.run(c['input'],HostContext.from_input(c['input']));self.assertEqual(out['error'],'RUNTIME_MODEL_TIMEOUT');self.assertGreater(a.reserved,0)
        self.assertTrue(any(t['timeout_layer']=='runtime_model_watchdog' for t in out['diagnostics']));self.assertTrue(a.budget.halted)
    async def test_adapter_inner(self):
        r,a,c=self.setup_runtime([response({})],limits=replace(LiveLimits(),request_timeout=.04));a.transport.delay=.5;r.limits=replace(r.limits,model_timeout=1)
        out=await r.run(c['input'],HostContext.from_input(c['input']));self.assertEqual(out['error'],'ADAPTER_REQUEST_TIMEOUT')
    async def test_case_deadline(self):
        r,a,c=self.setup_runtime([response({})]);a.transport.delay=2;r.limits=replace(r.limits,active_seconds=.5)
        out=await r.run(c['input'],HostContext.from_input(c['input']));self.assertEqual(out['error'],'CASE_TIMEOUT')
    async def test_batch_deadline(self):
        r,a,c=self.setup_runtime([response({})]);a.transport.delay=2;r.batch_deadline=time.monotonic()+.5
        out=await r.run(c['input'],HostContext.from_input(c['input']));self.assertEqual(out['error'],'BATCH_TIMEOUT')
    async def test_tool_deadline(self):
        r,a,c=self.setup_runtime();r.limits=replace(r.limits,active_seconds=.001)
        out=await r.run(c['input'],HostContext.from_input(c['input']));self.assertEqual(out['error'],'TOOL_TIMEOUT')
    async def test_batch_deadline_during_host_tool(self):
        r,a,c=self.setup_runtime();r.batch_deadline=time.monotonic()+.001
        out=await r.run(c['input'],HostContext.from_input(c['input']));self.assertEqual(out['error'],'BATCH_TIMEOUT');self.assertEqual(a.request_count,0)
    async def test_cancelled_no_more_requests(self):
        r,a,c=self.setup_runtime([response({})]);a.transport.delay=5
        task=asyncio.create_task(r.run(c['input'],HostContext.from_input(c['input'])))
        while a.request_count==0:await asyncio.sleep(.01)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):await task
        self.assertTrue(a.budget.halted);self.assertTrue(a.finished);self.assertGreater(a.reserved,0)
        self.assertEqual(a.trace.rows[-1]['timeout_layer'],'upstream_cancel')
    async def test_trace_content_minimized(self):
        r,a,_=await self.execute(self.replies());s=json.dumps(r['diagnostics'])
        self.assertNotIn('synthetic production',s);self.assertNotIn('instructions',s);self.assertNotIn('encrypted_content',s)
        self.assertTrue(any(x['response_kind']=='final' for x in r['diagnostics']))
    async def test_prepare_new_scope(self):
        args=argparse.Namespace(mode='prepare',provider='openai',cases=[1,3],batch_seconds=240.0,runtime_version='0.4')
        p=await main_async(args);self.assertFalse(p['experiment_binding']['approved']);self.assertIn('producer_prompt_v04.txt',p['experiment_scope']['source_hashes'])
    async def test_live_unapproved(self):
        p=await main_async(argparse.Namespace(mode='live',provider='openai',cases=[1,3],batch_seconds=240.0,runtime_version='0.4',approval_file=None))
        self.assertEqual(p['error'],'LIVE_NOT_APPROVED')
    async def test_http_stage_metadata(self):
        from producer_live_adapter import HTTPTransport
        transport=HTTPTransport();trace=Trace('P01');transport.trace=trace;transport._gate=lambda:None
        raw=response(calls=[('s','search_evidence',dict(query='synthetic',top_k=5))])
        class Reply:
            status_code=200
            async def __aenter__(self):return self
            async def __aexit__(self,*args):pass
            async def aiter_bytes(self):yield json.dumps(raw).encode()
        class Client:
            def __init__(self,**kwargs):self.kwargs=kwargs
            async def __aenter__(self):return self
            async def __aexit__(self,*args):pass
            def stream(self,*args,**kwargs):return Reply()
        # Environment lookup replaced with synthetic placeholder; no real key is accessed.
        with patch('producer_live_adapter.os.environ',{'OPENAI_API_KEY':'OFFLINE_PLACEHOLDER'}),patch.object(httpx2,'AsyncClient',Client):
            out=await transport.send('openai',{},.5)
        self.assertEqual(out,raw);self.assertEqual([x['event'] for x in trace.rows],['http_dispatch_start','headers_received','body_read_end'])
        self.assertEqual(trace.rows[1]['http_status'],200)
    async def test_limits_no_expansion(self):
        for lim in [replace(LiveLimits(),request_timeout=31),replace(LiveLimits(),max_model_calls=6),replace(LiveLimits(),case_usd='1.31')]:
            with self.assertRaises(LiveError):self.setup_runtime(limits=lim)
    async def test_reservation_budget_blocks(self):
        rt,a,c=self.setup_runtime(self.replies());a.budget.max_usd=__import__('decimal').Decimal('.0001')
        out=await rt.run(c['input'],HostContext.from_input(c['input']));self.assertEqual(out['error'],'EXPERIMENT_BUDGET_LIMIT');self.assertEqual(a.request_count,0)
    async def test_false_rate_blocked(self):
        replies=self.replies();out=deepcopy(self.c['expected_output']);out['rate_refs'][0]['rate_id']='FAKE';replies[-1]=response(out)
        r,a,_=await self.execute(replies);self.assertEqual(r['status'],'FAIL');self.assertNotIn('save_request',r)
    async def test_five_request_shape_timeout(self):
        replies=[response(calls=[(f's{i}','search_evidence',dict(query='synthetic',top_k=5))]) for i in range(2)]+self.replies()
        rt,a,c=self.setup_runtime(replies);rt.limits=replace(rt.limits,model_timeout=.15)
        original=StubTransport.send
        async def delay(t,*args):
            if len(t.requests)==4:await asyncio.sleep(.5)
            return await original(t,*args)
        with patch.object(StubTransport,'send',delay):r=await rt.run(c['input'],HostContext.from_input(c['input']))
        self.assertEqual(r['error'],'RUNTIME_MODEL_TIMEOUT');self.assertEqual(a.request_count,5);self.assertEqual(len(a.usage),4)
    async def cli_result(self,delay=5):
        import tempfile,pathlib
        from datetime import datetime,timedelta,timezone
        from producer_live_safety import SafetyGate
        from producer_live_experiment import binding
        args=argparse.Namespace(mode='prepare',provider='openai',cases=[1,3],batch_seconds=2.0,runtime_version='0.4',approval_file='SYNTHETIC_ONLY')
        prepared=await main_async(args);approval=prepared['experiment_binding']
        expiry=(datetime.now(timezone.utc)+timedelta(minutes=5)).isoformat()
        approval.update(approved=True,expires_at=expiry,operator_reference='SYNTHETIC_OFFLINE')
        for a in prepared['bindings'].values():a.update(approved=True,expires_at=expiry,operator_reference='SYNTHETIC_OFFLINE')
        args.mode='live'
        temp_root=pathlib.Path(__file__).resolve().parents[1]/'temp'
        with tempfile.TemporaryDirectory(prefix='v04-fake-',dir=temp_root) as td:
            with patch('producer_live_experiment.load_private_approval',return_value=dict(experiment=approval,cases=prepared['bindings'])),patch('producer_live_experiment.private_root',return_value=pathlib.Path(td)),patch('producer_live_experiment.SafetyGate',side_effect=lambda root,a,s:SafetyGate(root,a,s,test_only=True)),patch('producer_live_experiment.HTTPTransport',side_effect=lambda:StubTransport([response({})],delay=delay)):
                out=await main_async(args)
            ledger=list(pathlib.Path(td).glob('*.ledger.json'));self.assertEqual(len(ledger),1)
            state=json.loads(ledger[0].read_text())['body'];self.assertTrue(state['requests'])
            return out,state
    async def test_cli_batch_and_skipped(self):
        out,state=await self.cli_result()
        self.assertEqual(out['error'],'BATCH_TIMEOUT');self.assertEqual(out['records'][1]['result']['status'],'NOT_EXECUTED')
        self.assertIsNone(state['requests'][0]['usage']);self.assertEqual(out['records'][1]['result']['diagnostics'][-1]['event'],'case_skipped')
    async def test_cli_invalid_output_skips_next_case(self):
        out,state=await self.cli_result(delay=0)
        self.assertEqual(out['records'][0]['result']['status'],'FAIL');self.assertEqual(out['records'][1]['result']['status'],'NOT_EXECUTED')
        self.assertEqual(out['records'][1]['result']['error'],'PREVIOUS_CASE_FAILED')
    async def test_timeout_blocks_second_request(self):
        rt,a,c=self.setup_runtime([response({})]);a.transport.delay=.5;rt.limits=replace(rt.limits,model_timeout=.05)
        await rt.run(c['input'],HostContext.from_input(c['input']));count=a.request_count
        with self.assertRaises(LiveError):await a.complete({},[],max_output_tokens=8192)
        self.assertEqual(a.request_count,count)
    async def test_unknown_failure_not_invented(self):
        r,a,_=await self.execute([ValueError('unlogged secret')]);self.assertEqual(r['error'],'MODEL_RESPONSE_OR_TRANSPORT_ERROR')
        self.assertTrue(all(t['timeout_layer']=='unknown' for t in r['diagnostics']))

def http_test(kind,code):
    async def test(self):
        r,a,_=await self.execute([kind('SENSITIVE_EXCEPTION_TEXT')]);self.assertEqual(r['error'],code)
        self.assertNotIn('SENSITIVE_EXCEPTION_TEXT',json.dumps(r['diagnostics']))
    return test
for kind,code in [(httpx2.ConnectTimeout,'HTTP_CONNECT_TIMEOUT'),(httpx2.ReadTimeout,'HTTP_READ_TIMEOUT'),(httpx2.WriteTimeout,'HTTP_WRITE_TIMEOUT'),(httpx2.PoolTimeout,'HTTP_POOL_TIMEOUT')]:
    setattr(OptimizationTests,'test_'+code.lower(),http_test(kind,code))
if __name__=='__main__':unittest.main()
