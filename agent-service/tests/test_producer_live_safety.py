"""Synthetic approvals only, ignored temporary stores, no real HTTP or credentials."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict,replace
from datetime import datetime,timedelta,timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import uuid

from agent_runtime import canonical_hash
from producer_live_adapter import Approval,Budget,HTTPTransport,LiveLimits,MODELS,PRICE_DATE,ProducerModelAdapter,StubTransport
from producer_live_cases import make_case
from producer_live_runtime import ProducerPreparedRuntime
from producer_runtime import HostContext
from producer_runtime_tools import ProducerMockTools
from producer_live_safety import SafetyGate,SafetyError,experiment_scope
from test_producer_live_preparation import response

ROOT=Path(__file__).resolve().parents[1]
CHILD='''
import json,sys,time,os,socket
from pathlib import Path
from decimal import Decimal
from producer_live_safety import SafetyGate
socket.socket.connect=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('NETWORK_FORBIDDEN'))
root,approval,scope,mode,trigger=sys.argv[1:]
try:
 g=SafetyGate(root,json.loads(approval),json.loads(scope),test_only=True)
 if trigger:
  print('READY',flush=True)
  while not Path(trigger).exists():time.sleep(.01)
 if mode=='inspect': print(json.dumps(g.inspect()),flush=True)
 else:
  g.reserve(g.scope['cases'][0]['input_hash'],Decimal('.80'))
  if mode=='crash':os._exit(17)
  print('RESERVED',flush=True)
except Exception as e:print(getattr(e,'code','ERROR'),flush=True)
'''


class SafetyTests(unittest.IsolatedAsyncioTestCase):
    network_attempts=0
    def setUp(self):
        def blocked(*a,**k):
            type(self).network_attempts+=1;raise AssertionError('NETWORK_FORBIDDEN')
        p=patch.object(socket.socket,'connect',side_effect=blocked);p.start();self.addCleanup(p.stop)
        (ROOT/'temp').mkdir(exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(prefix='safety-fake-',dir=ROOT/'temp');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.cases=[make_case(1),make_case(3)]
        self.limits=LiveLimits();self.budget=Budget(max_requests=10,max_usd='3.00')
        self.scope=experiment_scope('openai',MODELS['openai'],self.limits,self.budget,self.cases,240,PRICE_DATE)
        self.approval=dict(approved=True,experiment_id=str(uuid.uuid4()),scope_hash=canonical_hash(self.scope),expires_at=(datetime.now(timezone.utc)+timedelta(minutes=10)).isoformat(),operator_reference='SYNTHETIC-OFFLINE-TEST')

    def gate(self):return SafetyGate(self.root,self.approval,self.scope,test_only=True)
    def key(self,n=0):return self.scope['cases'][n]['input_hash']
    def update(self):self.approval['scope_hash']=canonical_hash(self.scope)
    def child(self,mode='reserve',trigger=''):
        return subprocess.Popen([sys.executable,'-B','-c',CHILD,str(self.root),json.dumps(self.approval),json.dumps(self.scope),mode,str(trigger)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    def ctx(self):return dict(system_prompt='Producer',decision_rules='PR',skills='PS',request={},brief={},source_registry=[],messages=[])
    def adapter(self,g,replies,delay=0):
        return ProducerModelAdapter(provider='openai',transport=StubTransport(replies,delay),limits=self.limits,budget=self.budget,safety_gate=g)

    async def test_same_approval_reuse(self):
        a=self.gate();a.reserve(self.key(),Decimal('.1'))
        with self.assertRaisesRegex(SafetyError,'APPROVAL_CONSUMED'):self.gate().reserve(self.key(),Decimal('.1'))

    async def test_new_process_reuse(self):
        self.gate().reserve(self.key(),Decimal('.1'));p=self.child();out,err=p.communicate(timeout=10)
        self.assertEqual(p.returncode,0,err);self.assertIn('APPROVAL_CONSUMED',out)

    async def test_two_processes_one_approval(self):
        trigger=self.root/'start';workers=[self.child(trigger=trigger) for _ in range(2)]
        for p in workers:self.assertEqual(p.stdout.readline().strip(),'READY')
        trigger.touch();results=[p.communicate(timeout=10)[0].strip() for p in workers]
        self.assertEqual(results.count('RESERVED'),1,results)
        self.assertTrue(any(x in ('APPROVAL_CONSUMED','LEDGER_UNAVAILABLE') for x in results),results)
        self.assertEqual(self.gate().inspect()['requests'],1)

    async def test_crash_preserves_consumption_and_budget(self):
        p=self.child('crash');p.communicate(timeout=10);self.assertEqual(p.returncode,17)
        g=self.gate();self.assertEqual(g.inspect()['reserved_usd'],'0.80')
        with self.assertRaisesRegex(SafetyError,'APPROVAL_CONSUMED'):g.reserve(self.key(),Decimal('.1'))

    async def test_restart_reads_budget(self):
        self.gate().reserve(self.key(),Decimal('.8'));p=self.child('inspect');out,err=p.communicate(timeout=10)
        self.assertEqual(p.returncode,0,err);data=json.loads(out);self.assertEqual(data['requests'],1);self.assertEqual(data['reserved_usd'],'0.8')

    async def test_expired_approval(self):
        self.approval['expires_at']='2000-01-01T00:00:00+00:00'
        with self.assertRaisesRegex(SafetyError,'APPROVAL_EXPIRED'):self.gate()
        self.assertEqual(list(self.root.glob('*.json')),[])

    async def test_changed_scope(self):
        self.scope['batch_seconds']=239
        with self.assertRaisesRegex(SafetyError,'APPROVAL_SCOPE_INVALID'):self.gate()

    async def test_changed_approval_after_admission(self):
        g=self.gate();g.approval['operator_reference']='ALTERED'
        with self.assertRaisesRegex(SafetyError,'APPROVAL_SCOPE_INVALID'):g.reserve(self.key(),Decimal('.1'))

    async def test_case_budget_exceeded(self):
        g=self.gate();g.reserve(self.key(),Decimal('1.2'))
        with self.assertRaisesRegex(SafetyError,'CASE_BUDGET_LIMIT'):g.reserve(self.key(),Decimal('.2'))
        self.assertEqual(self.gate().inspect()['reserved_usd'],'1.2')

    async def test_batch_budget_exceeded(self):
        self.scope['budget']['max_usd']='1.00';self.update();g=self.gate();g.reserve(self.key(),Decimal('.8'))
        with self.assertRaisesRegex(SafetyError,'EXPERIMENT_BUDGET_LIMIT'):g.reserve(self.key(1),Decimal('.3'))

    async def test_concurrent_reservations_no_overspend(self):
        g=self.gate()
        def request():
            try:g.reserve(self.key(),Decimal('.8'));return 'PASS'
            except SafetyError:return 'BLOCKED'
        with ThreadPoolExecutor(max_workers=2) as pool:r=list(pool.map(lambda _:request(),range(2)))
        self.assertEqual(r.count('PASS'),1);self.assertEqual(self.gate().inspect()['requests'],1)

    async def test_request_count_limit(self):
        self.scope['budget']['max_requests']=1;self.update();g=self.gate();g.reserve(self.key(),Decimal('.1'))
        with self.assertRaisesRegex(SafetyError,'EXPERIMENT_BUDGET_LIMIT'):g.reserve(self.key(1),Decimal('.1'))

    async def test_marker_corruption(self):
        g=self.gate();g.reserve(self.key(),Decimal('.1'));g.marker.write_text('{broken')
        with self.assertRaisesRegex(SafetyError,'LEDGER_INVALID'):self.gate().reserve(self.key(),Decimal('.1'))

    async def test_ledger_corruption(self):
        g=self.gate();g.reserve(self.key(),Decimal('.1'));g.path.write_text('{}')
        with self.assertRaisesRegex(SafetyError,'LEDGER_INVALID'):g.reserve(self.key(),Decimal('.1'))

    async def test_missing_ledger_after_consumption(self):
        g=self.gate();g.reserve(self.key(),Decimal('.1'));g.path.unlink()
        with self.assertRaisesRegex(SafetyError,'LEDGER_INVALID'):self.gate().reserve(self.key(),Decimal('.1'))

    async def test_write_failure_before_dispatch(self):
        g=self.gate();a=self.adapter(g,[response({})]);a.admit(self.cases[0]['input'])
        with patch.object(g,'_write',side_effect=OSError('FAIL')):
            with self.assertRaisesRegex(SafetyError,'LEDGER_UNAVAILABLE'):await a.complete(self.ctx(),[],max_output_tokens=8192)
        self.assertEqual(a.transport.requests,[])

    async def test_partial_consumption_never_recovers(self):
        g=self.gate();original=g._write
        def fail(path,body,**kw):
            if path==g.path:raise OSError('FAILED')
            return original(path,body,**kw)
        with patch.object(g,'_write',side_effect=fail):
            with self.assertRaises(SafetyError):g.reserve(self.key(),Decimal('.1'))
        self.assertTrue(g.marker.exists())
        with self.assertRaisesRegex(SafetyError,'LEDGER_INVALID'):self.gate().reserve(self.key(),Decimal('.1'))

    async def test_usage_separate_no_refund(self):
        g=self.gate();i=g.reserve(self.key(),Decimal('.8'));g.dispatch(i)
        g.record_usage(i,dict(estimated_usd='.02',input_tokens=100,output_tokens=100,reasoning_tokens=0))
        d=self.gate().inspect();self.assertEqual(d['reserved_usd'],'0.8');self.assertEqual(d['estimated_usd'],'0.02')

    async def test_duplicate_dispatch(self):
        g=self.gate();i=g.reserve(self.key(),Decimal('.1'));g.dispatch(i)
        with self.assertRaisesRegex(SafetyError,'REQUEST_ALREADY_DISPATCHED'):g.dispatch(i)

    async def test_batch_expired_before_first_request(self):
        g=self.gate();g.started-=241
        with self.assertRaisesRegex(SafetyError,'BATCH_TIMEOUT'):g.reserve(self.key(),Decimal('.1'))

    async def test_batch_expired_no_next_request(self):
        g=self.gate();g.reserve(self.key(),Decimal('.1'));g.started-=241
        with self.assertRaisesRegex(SafetyError,'BATCH_TIMEOUT'):g.reserve(self.key(),Decimal('.1'))
        self.assertEqual(self.gate().inspect()['requests'],1)

    async def test_remaining_time_caps_stub_request(self):
        self.scope['batch_seconds']=.1;self.update();g=self.gate();a=self.adapter(g,[response({})],delay=.5);a.admit(self.cases[0]['input'])
        t=time.monotonic()
        with self.assertRaisesRegex(SafetyError,'BATCH_TIMEOUT'):await a.complete(self.ctx(),[],max_output_tokens=8192)
        self.assertLess(time.monotonic()-t,.4);self.assertEqual(len(a.transport.requests),1)
        d=g.inspect();self.assertEqual(d['requests'],1);self.assertEqual(d['uncertain_requests'],1)

    async def test_cancelled_request_keeps_reservation(self):
        g=self.gate();a=self.adapter(g,[response({})],delay=5);a.admit(self.cases[0]['input'])
        task=asyncio.create_task(a.complete(self.ctx(),[],max_output_tokens=8192))
        while not a.transport.requests:await asyncio.sleep(.001)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):await task
        self.assertTrue(g.halted);self.assertEqual(g.inspect()['requests'],1)

    async def test_unapproved_live_still_blocked(self):
        a=ProducerModelAdapter(provider='openai',transport=HTTPTransport())
        with self.assertRaisesRegex(Exception,'LIVE_NOT_APPROVED'):a.admit(self.cases[0]['input'])

    async def test_approved_legacy_live_needs_persistence(self):
        from producer_live_experiment import binding
        cfg=binding(self.cases[0],'openai',self.limits,self.budget);cfg.update(approved=True,expires_at=self.approval['expires_at'],operator_reference='SYNTHETIC')
        a=ProducerModelAdapter(provider='openai',transport=HTTPTransport(),limits=self.limits,budget=self.budget,approval=Approval(**cfg));a.admit(self.cases[0]['input'])
        with self.assertRaisesRegex(Exception,'PERSISTENT_GATE_REQUIRED'):await a.complete(self.ctx(),[],max_output_tokens=8192)
        self.assertEqual(a.request_count,0)

    async def test_fake_store_cannot_enable_http(self):
        from producer_live_experiment import binding
        cfg=binding(self.cases[0],'openai',self.limits,self.budget);cfg.update(approved=True,expires_at=self.approval['expires_at'],operator_reference='SYNTHETIC')
        a=ProducerModelAdapter(provider='openai',transport=HTTPTransport(),limits=self.limits,budget=self.budget,approval=Approval(**cfg),safety_gate=self.gate());a.admit(self.cases[0]['input'])
        with self.assertRaisesRegex(Exception,'PERSISTENT_GATE_REQUIRED'):await a.complete(self.ctx(),[],max_output_tokens=8192)

    async def test_mock_only_runtime(self):
        a=self.adapter(self.gate(),[]);rt=ProducerPreparedRuntime(a,object())
        r=await rt.run(self.cases[0]['input'],HostContext.from_input(self.cases[0]['input']))
        self.assertEqual(r['error'],'MOCK_ONLY');self.assertEqual(a.request_count,0)

    async def test_adapter_usage_persisted(self):
        g=self.gate();a=self.adapter(g,[response(calls=[('x','get_project',{})])]);a.admit(self.cases[0]['input'])
        await a.complete(self.ctx(),[dict(name='get_project',parameters={})],max_output_tokens=8192)
        d=g.inspect();self.assertEqual(d['requests'],1);self.assertEqual(d['estimated_usd'],'0.000600');self.assertEqual(d['uncertain_requests'],0)

    async def test_changed_input_or_limits_blocks(self):
        g=self.gate();inp=make_case(2)['input']
        with self.assertRaisesRegex(SafetyError,'APPROVAL_SCOPE_INVALID'):g.check_adapter('openai',inp,self.limits,self.budget)
        with self.assertRaisesRegex(SafetyError,'APPROVAL_SCOPE_INVALID'):g.check_adapter('openai',self.cases[0]['input'],replace(self.limits,max_output_tokens=4096),self.budget)

    async def test_invalid_config_no_budget_expansion(self):
        self.scope['budget']['max_usd']='3.01';self.update()
        with self.assertRaisesRegex(SafetyError,'SAFETY_CONFIG_INVALID'):self.gate()

    async def test_expiry_between_reserve_and_dispatch(self):
        g=self.gate();i=g.reserve(self.key(),Decimal('.1'))
        with patch('producer_live_safety.utc',return_value=datetime.now(timezone.utc)+timedelta(days=1)):
            with self.assertRaisesRegex(SafetyError,'APPROVAL_EXPIRED'):g.dispatch(i)
        self.assertEqual(g.inspect()['uncertain_requests'],1)

    async def test_private_live_root_required(self):
        with self.assertRaises(SafetyError):SafetyGate(self.root,self.approval,self.scope)

    async def test_mutated_ledger_valid_checksum_still_invalid(self):
        g=self.gate();g.reserve(self.key(),Decimal('.1'));raw=json.loads(g.path.read_text());raw['body']['requests'][0]['reserved_usd']='-1';raw['checksum']=canonical_hash(raw['body']);g.path.write_text(json.dumps(raw))
        with self.assertRaisesRegex(SafetyError,'LEDGER_INVALID'):g.inspect()

    async def test_request_timeout_retains_unknown_cost(self):
        self.limits=replace(self.limits,request_timeout=.01);self.scope['limits']=asdict(self.limits);self.update()
        g=self.gate();a=self.adapter(g,[response({})],delay=.2);a.admit(self.cases[0]['input'])
        with self.assertRaisesRegex(Exception,'MODEL_TIMEOUT'):await a.complete(self.ctx(),[],max_output_tokens=8192)
        self.assertEqual(g.inspect()['uncertain_requests'],1)

    async def test_usage_write_failure_stops_next_request(self):
        g=self.gate();i=g.reserve(self.key(),Decimal('.1'));g.dispatch(i)
        with patch.object(g,'_write',side_effect=OSError('FAILED')):
            with self.assertRaises(SafetyError):g.record_usage(i,dict(estimated_usd='.001',input_tokens=1,output_tokens=1,reasoning_tokens=0))
        with self.assertRaisesRegex(SafetyError,'EXPERIMENT_HALTED'):g.reserve(self.key(),Decimal('.1'))
        self.assertEqual(self.gate().inspect()['uncertain_requests'],1)

    async def test_two_cases_share_persistent_budget(self):
        g=self.gate()
        for c in self.cases:
            a=self.adapter(g,[response(calls=[('x','get_project',{})])]);a.admit(c['input'])
            await a.complete(self.ctx(),[dict(name='get_project',parameters={})],max_output_tokens=8192)
        self.assertEqual(g.inspect()['requests'],2);self.assertEqual(g.inspect()['estimated_usd'],'0.001200')

    async def test_owner_fork_or_pid_change_denied(self):
        g=self.gate()
        with patch('producer_live_safety.os.getpid',return_value=g.pid+1):
            with self.assertRaisesRegex(SafetyError,'APPROVAL_OWNER_INVALID'):g.reserve(self.key(),Decimal('.1'))

    async def test_private_acl_failure(self):
        with patch('producer_live_safety.verify_private_directory',side_effect=SafetyError('PRIVATE_ACL_REQUIRED')):
            with self.assertRaisesRegex(SafetyError,'PRIVATE_ACL_REQUIRED'):SafetyGate(self.root,self.approval,self.scope)

    async def test_changed_backend_changes_scope(self):
        changed=make_case(1);changed['backend']['project_response']['data']['title']='ALTERED'
        altered=experiment_scope('openai',MODELS['openai'],self.limits,self.budget,[changed,self.cases[1]],240,PRICE_DATE)
        with self.assertRaisesRegex(SafetyError,'APPROVAL_SCOPE_INVALID'):SafetyGate(self.root,self.approval,altered,test_only=True)

    async def test_fsync_failure_before_network(self):
        g=self.gate();a=self.adapter(g,[response({})]);a.admit(self.cases[0]['input'])
        with patch('producer_live_safety.os.fsync',side_effect=OSError('NO_DISK')):
            with self.assertRaisesRegex(SafetyError,'LEDGER_UNAVAILABLE'):await a.complete(self.ctx(),[],max_output_tokens=8192)
        self.assertEqual(a.transport.requests,[])

    async def test_corruption_before_http_gate(self):
        g=self.gate();i=g.reserve(self.key(),Decimal('.1'));g.dispatch(i);g.path.write_text('{}')
        with self.assertRaisesRegex(SafetyError,'LEDGER_INVALID'):g.verify_dispatch(i)

    async def test_reserved_not_dispatched_rejected(self):
        g=self.gate();i=g.reserve(self.key(),Decimal('.1'))
        with self.assertRaisesRegex(SafetyError,'LEDGER_INVALID'):g.verify_dispatch(i)

    async def test_private_approval_location_required(self):
        from producer_live_safety import load_private_approval
        outside=self.root/'outside';outside.mkdir();p=outside/'fake.json';p.write_text('{}')
        with patch('producer_live_safety.private_root',return_value=self.root),patch('producer_live_safety.verify_private_directory'):
            with self.assertRaisesRegex(SafetyError,'PRIVATE_APPROVAL_REQUIRED'):load_private_approval(p)

    async def test_corrupt_approval_file_rejected(self):
        from producer_live_safety import load_private_approval
        p=self.root/'fake.json';p.write_text('{broken')
        with patch('producer_live_safety.private_root',return_value=self.root),patch('producer_live_safety.verify_private_directory'):
            with self.assertRaisesRegex(SafetyError,'APPROVAL_INVALID'):load_private_approval(p)

    async def test_cli_batch_timeout_stops_second_case(self):
        import argparse
        from producer_live_experiment import binding,main_async
        self.scope['batch_seconds']=2;self.update()
        inner={}
        for c in self.cases:
            cfg=binding(c,'openai',self.limits,self.budget);cfg.update(approved=True,expires_at=self.approval['expires_at'],operator_reference='SYNTHETIC')
            inner[c['case_id']]=cfg
        transports=[]
        def stub():
            t=StubTransport([response({})],delay=5);transports.append(t);return t
        with patch('producer_live_experiment.load_private_approval',return_value=dict(experiment=self.approval,cases=inner)),patch('producer_live_experiment.private_root',return_value=self.root),patch('producer_live_experiment.SafetyGate',side_effect=lambda root,a,s:SafetyGate(root,a,s,test_only=True)),patch('producer_live_experiment.HTTPTransport',side_effect=stub):
            result=await main_async(argparse.Namespace(mode='live',provider='openai',cases=[1,3],approval_file='SYNTHETIC',batch_seconds=2))
        self.assertEqual(len(transports[0].requests),1);self.assertEqual(transports[1].requests,[])
        self.assertTrue(result.get('error')=='BATCH_TIMEOUT' or result['records'][0]['result'].get('error')=='BATCH_TIMEOUT',result)


if __name__=='__main__':unittest.main()
