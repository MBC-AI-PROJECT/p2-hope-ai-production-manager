"""V0.4.1 offline-only profile checks; no real credentials or private stores."""
import argparse,asyncio,json,socket,tempfile,time,unittest
from copy import deepcopy
from dataclasses import asdict,replace
from datetime import datetime,timedelta,timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock,patch
from agent_runtime import canonical_hash
from producer_live_adapter import Approval,Budget,LiveError,LiveLimits,StubTransport
from producer_live_experiment import main_async
from producer_live_cases import make_case
from producer_live_safety import SafetyGate,SafetyError
from producer_optimization_v04 import OptimizedAdapter,OptimizedRuntime
from producer_runtime import HostContext
from producer_runtime_tools import ProducerMockTools
from producer_runtime_fixtures import load_case
from test_producer_live_preparation import response

PROFILE='request-60-v041'
ROOT=Path(__file__).resolve().parents[1]

class TimeoutProfileTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        (ROOT/'temp').mkdir(exist_ok=True)
        for name in ('connect','connect_ex'):
            p=patch.object(socket.socket,name,side_effect=AssertionError('NETWORK_FORBIDDEN'));p.start();self.addCleanup(p.stop)
        self.c=load_case(1)
    def args(self,**changes):
        args=dict(mode='prepare',provider='openai',cases=[1],batch_seconds=240,
                  runtime_version='0.4',timeout_profile=PROFILE,approval_file=None)
        args.update(changes);return argparse.Namespace(**args)
    def adapter(self,replies=(),**changes):
        args=dict(case_id='L03-01',timeout_profile=PROFILE,provider='openai',
                  transport=StubTransport(replies),limits=replace(LiveLimits(),request_timeout=60),budget=Budget(10,'3.00'))
        args.update(changes);return OptimizedAdapter(**args)
    def replies(self):
        rates=[(f'r{i}{kind}','get_rates',dict(kind=kind,as_of=s['as_of']))
               for i,s in enumerate(self.c['input']['rate_snapshots']) for kind in ('crew','equipment')]
        return [response(calls=[('s','search_evidence',dict(query='synthetic',top_k=5)),*rates]),
                response(self.c['expected_output'])]
    async def test_default_v03_v04_remain_30(self):
        for version in ('0.3','0.4'):
            args=self.args(runtime_version=version,cases=[1,3]);del args.timeout_profile
            p=await main_async(args)
            self.assertEqual(p['limits']['request_timeout'],30)
            self.assertEqual(p['limits']['active_seconds'],120);self.assertEqual(p['batch_seconds'],240)
            self.assertNotIn('timeout_profile',p['experiment_scope'])
    async def test_explicit_profile_prepare_exact_scope(self):
        p=await main_async(self.args())
        self.assertEqual(p['limits'],asdict(replace(LiveLimits(),request_timeout=60)))
        self.assertEqual(p['experiment_scope']['timeout_profile'],PROFILE)
        self.assertEqual(p['experiment_scope']['runtime_version'],'0.4')
        self.assertEqual(list(p['bindings']),['L03-01'])
        self.assertEqual(p['budget'],dict(max_requests=10,max_usd='3.00'))
        self.assertFalse(p['experiment_binding']['approved'])
        self.assertTrue(all(x['approved'] is False for x in p['bindings'].values()))
    async def test_unknown_profile_rejected(self):
        with self.assertRaisesRegex(Exception,'TIMEOUT_PROFILE_INVALID'):
            await main_async(self.args(timeout_profile='request-600'))
    async def test_wrong_version_provider_case_batch_rejected(self):
        for change in (dict(runtime_version='0.3'),dict(provider='gemini'),dict(cases=[1,3]),
                       dict(cases=[3]),dict(cases=[]),dict(cases=[1,1]),dict(batch_seconds=120)):
            with self.subTest(change=change),self.assertRaisesRegex(Exception,'TIMEOUT_PROFILE_SCOPE_INVALID'):
                await main_async(self.args(**change))
    async def test_scope_and_limits_binding_change(self):
        old=await main_async(self.args(timeout_profile='default'));new=await main_async(self.args())
        self.assertNotEqual(old['experiment_binding']['scope_hash'],new['experiment_binding']['scope_hash'])
        self.assertNotEqual(old['bindings']['L03-01']['limits_hash'],new['bindings']['L03-01']['limits_hash'])
        self.assertEqual(new['experiment_binding']['scope_hash'],canonical_hash(new['experiment_scope']))
        stripped=deepcopy(new['experiment_scope']);stripped.pop('timeout_profile')
        self.assertNotEqual(canonical_hash(stripped),new['experiment_binding']['scope_hash'])
    async def test_old_case_approval_rejected(self):
        old=await main_async(self.args(timeout_profile='default'));b=old['bindings']['L03-01']
        b.update(approved=True,operator_reference='SYNTHETIC_TEST_ONLY',
                 expires_at=(datetime.now(timezone.utc)+timedelta(minutes=5)).isoformat())
        with self.assertRaisesRegex(LiveError,'APPROVAL_SCOPE_INVALID'):
            Approval(**b).check('openai',make_case(1)['input'],replace(LiveLimits(),request_timeout=60),Budget(10,'3.00'))
    async def test_old_experiment_approval_rejected_without_files(self):
        old=await main_async(self.args(timeout_profile='default'));new=await main_async(self.args())
        approval=old['experiment_binding'];approval.update(approved=True,operator_reference='SYNTHETIC_TEST_ONLY',
            expires_at=(datetime.now(timezone.utc)+timedelta(minutes=5)).isoformat())
        with tempfile.TemporaryDirectory(dir=ROOT/'temp') as td:
            with self.assertRaisesRegex(SafetyError,'APPROVAL_SCOPE_INVALID'):
                SafetyGate(td,approval,new['experiment_scope'],test_only=True)
            self.assertEqual(list(Path(td).iterdir()),[])
    async def test_profile_without_approval_no_private_access(self):
        with patch('producer_live_experiment.private_root',side_effect=AssertionError('PRIVATE_FORBIDDEN')),patch(
            'producer_live_experiment.load_private_approval',side_effect=AssertionError('PRIVATE_FORBIDDEN')):
            p=await main_async(self.args(mode='live'))
        self.assertEqual(p['error'],'LIVE_NOT_APPROVED');self.assertEqual(p['provider_requests'],0)
    async def test_adapter_explicit_60_and_default_ceiling(self):
        a=self.adapter();self.assertEqual(a.limits.request_timeout,60)
        with self.assertRaisesRegex(LiveError,'V04_LIMIT_INVALID'):
            self.adapter(timeout_profile='default')
        normal=OptimizedAdapter(provider='openai',transport=StubTransport(),limits=LiveLimits(),budget=Budget(10,'3'))
        self.assertEqual(normal.limits.request_timeout,30)
    async def test_adapter_unknown_profile_rejected(self):
        with self.assertRaisesRegex(LiveError,'TIMEOUT_PROFILE_INVALID'):self.adapter(timeout_profile='typo')
    async def test_above_60_and_nonfinite_rejected(self):
        for value in (60.01,61,float('inf'),float('nan'),True):
            with self.subTest(value=value),self.assertRaises(LiveError):
                self.adapter(limits=replace(LiveLimits(),request_timeout=value))
    async def test_profile_cannot_change_other_limits(self):
        for change in (dict(request_timeout=30),dict(active_seconds=119),dict(max_model_calls=6),
                       dict(max_tool_calls=21),dict(max_input_tokens=200001),dict(max_output_tokens=8193),
                       dict(case_usd='1.31'),dict(sdk_retries=1)):
            with self.subTest(change=change),self.assertRaises(LiveError):
                self.adapter(limits=replace(LiveLimits(),request_timeout=60,**change) if 'request_timeout' not in change else replace(LiveLimits(),**change))
        for args in (dict(case_id='L03-03'),dict(budget=Budget(11,'3.00')),dict(budget=Budget(10,'3.01'))):
            with self.subTest(args=args),self.assertRaises(LiveError):self.adapter(**args)
    async def test_deadline_minimum_request_case_batch(self):
        for started,batch,expected in ((90,500,160),(0,500,120),(90,130,130)):
            a=self.adapter();rt=OptimizedRuntime(a,ProducerMockTools(self.c['input'],self.c['backend']))
            rt.original=self.c['input'];rt.host=HostContext.from_input(rt.original);rt.started=started
            rt.batch_deadline=batch;rt.model_calls=1;rt.tools.calls=[dict(status='PASS'),dict(status='PASS')]
            deadlines=[]
            class ClockContext:
                def __init__(self,deadline):deadlines.append(deadline)
                async def __aenter__(self):return self
                async def __aexit__(self,*args):return False
            with patch('producer_optimization_v04.time',SimpleNamespace(monotonic=lambda:100)),patch(
                'producer_optimization_v04.asyncio',SimpleNamespace(timeout_at=ClockContext)),patch.object(a,'complete',AsyncMock(return_value='STUB')):
                await rt.model_turn(dict(messages=[{},{}]),('search_evidence','get_rates'))
            self.assertEqual(deadlines,[expected]);self.assertEqual(a.request_deadline,expected)
    async def test_timeout_retains_reservation_and_blocks_followup(self):
        a=self.adapter(self.replies());rt=OptimizedRuntime(a,ProducerMockTools(self.c['input'],self.c['backend']))
        class ImmediateWatchdog:
            def __init__(self,deadline):pass
            async def __aenter__(self):return self
            async def __aexit__(self,typ,exc,tb):
                if isinstance(exc,asyncio.CancelledError):raise TimeoutError
                return False
        async def cancelled(*args):raise asyncio.CancelledError
        clock=SimpleNamespace(timeout_at=ImmediateWatchdog,CancelledError=asyncio.CancelledError)
        with patch('producer_optimization_v04.asyncio',clock),patch.object(StubTransport,'send',cancelled):
            out=await rt.run(self.c['input'],HostContext.from_input(self.c['input']))
        self.assertEqual(out['error'],'RUNTIME_MODEL_TIMEOUT');self.assertEqual(a.request_count,1)
        self.assertGreater(a.reserved,0);reserved=a.reserved;self.assertEqual(a.usage,[])
        self.assertTrue(a.budget.halted);self.assertTrue(a.finished)
        with self.assertRaises(LiveError):await a.complete({},[],max_output_tokens=8192)
        self.assertEqual(a.request_count,1);self.assertEqual(a.reserved,reserved)
        ends=[r for r in out['diagnostics'] if r['event']=='request_end']
        self.assertGreaterEqual(len(ends),2)
        self.assertEqual({r['model_request_index'] for r in ends},{1})
    async def test_profile_full_output_mapper_and_multiple_tools(self):
        a=self.adapter(self.replies());rt=OptimizedRuntime(a,ProducerMockTools(self.c['input'],self.c['backend']))
        out=await rt.run(self.c['input'],HostContext.from_input(self.c['input']))
        self.assertEqual(out['status'],'PASS',out);self.assertEqual(out['timeout_profile'],PROFILE)
        self.assertEqual(out['save_request']['producer_result'],out['output'])
        self.assertFalse(out['output']['handoff']['can_submit_estimate'])
        self.assertEqual(out['forbidden_calls'],dict(save=0,B29=0,B14=0,human_review=0))
        self.assertTrue(a.transport.requests[0]['parallel_tool_calls'])
        self.assertTrue(a.transport.requests[0]['text']['format']['strict'])
        self.assertFalse(any(c['actor']=='model_requested' and c['operation'] in ('B04','B06') for c in out['tool_calls']))
        self.assertTrue(rt.tools.returned_matches)
        self.assertEqual({r['as_of'] for r in rt.tools.returned_rates},{r['as_of'] for r in self.c['input']['rate_snapshots']})
    async def test_profile_host_duplicate_rejected(self):
        a=self.adapter([response(calls=[('x','get_project',{})])])
        out=await OptimizedRuntime(a,ProducerMockTools(self.c['input'],self.c['backend'])).run(self.c['input'],HostContext.from_input(self.c['input']))
        self.assertEqual(out['error'],'TOOL_NOT_ALLOWED')
    async def test_profile_mock_subclass_rejected(self):
        class OtherTools(ProducerMockTools):pass
        a=self.adapter()
        out=await OptimizedRuntime(a,OtherTools(self.c['input'],self.c['backend'])).run(self.c['input'],HostContext.from_input(self.c['input']))
        self.assertEqual(out['error'],'MOCK_ONLY');self.assertEqual(a.request_count,0)

    async def test_cli_profile_timeout_keeps_synthetic_persistent_reservation(self):
        args=self.args();p=await main_async(args)
        expiry=(datetime.now(timezone.utc)+timedelta(minutes=5)).isoformat()
        for approval in (p['experiment_binding'],*p['bindings'].values()):
            approval.update(approved=True,expires_at=expiry,operator_reference='SYNTHETIC_TEST_ONLY')
        args.mode='live';args.approval_file='SYNTHETIC_IN_MEMORY_ONLY'
        class ImmediateWatchdog:
            def __init__(self,deadline):pass
            async def __aenter__(self):return self
            async def __aexit__(self,typ,exc,tb):
                if isinstance(exc,asyncio.CancelledError):raise TimeoutError
                return False
        async def cancelled(*args):raise asyncio.CancelledError
        with tempfile.TemporaryDirectory(dir=ROOT/'temp') as td:
            with patch('producer_live_experiment.private_root',return_value=Path(td)),patch(
                'producer_live_experiment.load_private_approval',return_value=dict(experiment=p['experiment_binding'],cases=p['bindings'])),patch(
                'producer_live_experiment.SafetyGate',side_effect=lambda root,a,s:SafetyGate(root,a,s,test_only=True)),patch(
                'producer_live_experiment.HTTPTransport',side_effect=lambda:StubTransport()),patch.object(StubTransport,'send',cancelled),patch(
                'producer_optimization_v04.asyncio',SimpleNamespace(timeout_at=ImmediateWatchdog,CancelledError=asyncio.CancelledError)):
                out=await main_async(args)
            self.assertEqual(len(out['records']),1);self.assertEqual(out['provider_requests'],1)
            self.assertEqual(out['records'][0]['result']['error'],'RUNTIME_MODEL_TIMEOUT')
            self.assertEqual(out['records'][0]['result']['timeout_profile'],PROFILE)
            state=json.loads(next(Path(td).glob('*.ledger.json')).read_text())['body']
            self.assertEqual(len(state['requests']),1);self.assertIsNone(state['requests'][0]['usage'])
            self.assertGreater(Decimal(state['requests'][0]['reserved_usd']),0)
            self.assertEqual(Decimal(out['reserved_usd']),Decimal(state['requests'][0]['reserved_usd']))
            self.assertLessEqual(Decimal(out['reserved_usd']),Decimal('1.30'))

    async def test_profile_gate_without_marker_rejected(self):
        with self.assertRaisesRegex(LiveError,'APPROVAL_SCOPE_INVALID'):
            self.adapter(safety_gate=SimpleNamespace(scope={}))

    async def test_direct_adapter_rejects_gate_profile_scope_drift(self):
        prepared=await main_async(self.args());scope=prepared['experiment_scope']
        self.adapter(safety_gate=SimpleNamespace(scope=scope))
        changes=[dict(runtime_version='0.3'),dict(batch_seconds=120),dict(provider='gemini'),
                 dict(model='OTHER'),dict(cases=[]),dict(cases=[dict(case_id='L03-03')]),
                 dict(cases=[*scope['cases'],dict(case_id='L03-03')])]
        for change in changes:
            with self.subTest(change=change),self.assertRaisesRegex(LiveError,'APPROVAL_SCOPE_INVALID'):
                self.adapter(safety_gate=SimpleNamespace(scope={**scope,**change}))

if __name__=='__main__':unittest.main()
