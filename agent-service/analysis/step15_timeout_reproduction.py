"""Offline analysis only; no production modifications or private-store access."""
import asyncio,json,pathlib,sys,time,socket,hashlib
from dataclasses import replace
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from producer_live_adapter import ProducerModelAdapter,StubTransport,LiveLimits,output_schema,SCHEMES,encode
from producer_live_runtime import ProducerPreparedRuntime
from producer_runtime import HostContext
from producer_runtime_tools import ProducerMockTools
from producer_live_cases import make_case
from producer_live_safety import SafetyGate
from test_producer_live_preparation import response
import httpx2

async def main():
 rows=[]
 async def run(name,transport,request=.5,outer=None,active=2):
  c=make_case(1);a=ProducerModelAdapter(provider='openai',transport=transport,limits=replace(LiveLimits(),request_timeout=request,active_seconds=max(request,active)))
  rt=ProducerPreparedRuntime(a,ProducerMockTools(c['input'],c['backend']))
  rt.limits=replace(rt.limits,model_timeout=outer if outer else request,active_seconds=active)
  result=await rt.run(c['input'],HostContext.from_input(c['input']))
  rows.append(dict(name=name,error=result.get('error'),requests=a.request_count,usage=len(a.usage),tools=result.get('tool_counts'),elapsed=result.get('elapsed_seconds'),halted=a.budget.halted))
  return result
 with patch.object(socket.socket,'connect',side_effect=AssertionError('NETWORK_FORBIDDEN')),patch.object(socket.socket,'connect_ex',side_effect=AssertionError('NETWORK_FORBIDDEN')):
  r=await run('runtime_outer',StubTransport([response({})],delay=.3),request=.5,outer=.05);assert r['error']=='TIME_LIMIT'
  r=await run('adapter_inner',StubTransport([response({})],delay=.3),request=.05,outer=.5);assert r['error']=='MODEL_TIMEOUT'
  r=await run('http_client_exception_injected',StubTransport([httpx2.ReadTimeout('offline')]),request=.5);assert r['error']=='MODEL_RESPONSE_OR_TRANSPORT_ERROR'
  r=await run('case_deadline',StubTransport([response({})],delay=1),request=1.5,outer=1.5,active=.5);assert r['error']=='TIME_LIMIT' and r['provider_requests']==1
  calls=[('p','get_project',{}),('e','get_project_emails',{'limit':100,'cursor':None}),('c','get_rates',{'kind':'crew','as_of':'2026-12-21'}),('q','get_rates',{'kind':'equipment','as_of':'2026-12-21'})]
  tr=StubTransport([response(calls=[c]) for c in calls]);original=StubTransport.send
  async def delayed(self,*args):
   if len(self.requests)==4: await asyncio.sleep(.4)
   return await original(self,*args)
  with patch.object(StubTransport,'send',delayed):
   r=await run('four_tools_then_fifth_timeout',tr,request=.12,outer=.12,active=3)
  assert r['error']=='TIME_LIMIT' and r['provider_requests']==5 and len(r['usage'])==4 and r['tool_counts']['dispatched']==6
  g=object.__new__(SafetyGate);g.seconds=.01;g.started=time.monotonic()-.02
  try:g.remaining();raise AssertionError('expected timeout')
  except Exception as e:assert getattr(e,'code',None)=='BATCH_TIMEOUT';rows.append(dict(name='safety_remaining',error=e.code))
  # Real asyncio batch cancellation primitive; not a replay of private approval flow.
  try:
   async with asyncio.timeout(.02):await StubTransport([],delay=.3).send('openai',{},.5)
  except TimeoutError:rows.append(dict(name='batch_outer_primitive',error='TimeoutError -> CLI BATCH_TIMEOUT mapping by source inspection'))
 schema=output_schema('openai');original=SCHEMES['$defs']['ProducerOutput']
 metrics=dict(original_root_required=original.get('required'),provider_json_bytes=len(encode(schema).encode()),provider_defs=len(schema.get('$defs',{})),provider_schema_hash=hashlib.sha256(encode(schema).encode()).hexdigest())
 result=dict(new_analysis_tests=len(rows),passed=len(rows),existing_regression_tests_run=0,network='BLOCKED',private_store_access=False,live_cause='NOT_DETERMINED',rows=rows,schema=metrics)
 (ROOT/'evidence/step15-root-cause').mkdir(parents=True,exist_ok=True)
 (ROOT/'evidence/step15-root-cause/report.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 print(json.dumps(result))
if __name__=='__main__':asyncio.run(main())
