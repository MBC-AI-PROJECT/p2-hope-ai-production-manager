"""Same deterministic information-acquisition policy, V0.3 defaults versus V0.4."""
import asyncio,json,pathlib,sys,socket,time
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from producer_live_adapter import ProducerModelAdapter,StubTransport,Budget
from producer_live_runtime import ProducerPreparedRuntime
from producer_optimization_v04 import OptimizedAdapter,OptimizedRuntime
from producer_runtime_tools import ProducerMockTools
from producer_runtime import HostContext
from producer_runtime_fixtures import load_case
from test_producer_live_preparation import response

async def main():
 c=load_case(1);rows=[]
 for optimized in (False,True):
  transport=StubTransport();done=set()
  required=[('get_project',{}),('get_project_emails',dict(limit=100,cursor=None)),('search_evidence',dict(query='synthetic production',top_k=5))]
  required += [('get_rates',dict(kind=k,as_of=s['as_of'])) for s in c['input']['rate_snapshots'] for k in ('crew','equipment')]
  async def policy(t,provider,payload,timeout):
   t.requests.append(payload);available={x['name'] for x in payload['tools']}
   remaining=[(n,a) for n,a in required if n in available and (n,json.dumps(a,sort_keys=True)) not in done]
   if not remaining:return response(c['expected_output'])
   selected=remaining if payload['parallel_tool_calls'] else remaining[:1]
   calls=[]
   for i,(n,a) in enumerate(selected):
    done.add((n,json.dumps(a,sort_keys=True)));calls.append((f'call{len(t.requests)}-{i}',n,a))
   return response(calls=calls)
  a=(OptimizedAdapter if optimized else ProducerModelAdapter)(provider='openai',transport=transport,budget=Budget(10,'3.00'))
  tools=ProducerMockTools(c['input'],c['backend']);rt=(OptimizedRuntime if optimized else ProducerPreparedRuntime)(a,tools)
  with patch.object(StubTransport,'send',policy),patch.object(socket.socket,'connect',side_effect=AssertionError('NETWORK_FORBIDDEN')):
   result=await rt.run(c['input'],HostContext.from_input(c['input']))
  keys=[(x['name'],x['request_digest']) for x in tools.calls]
  rows.append(dict(version='0.4' if optimized else '0.3-default',status=result['status'],error=result.get('error'),model_requests=a.request_count,
   mock_calls=len(tools.calls),duplicates=len(keys)-len(set(keys)),first_payload_bytes=len(json.dumps(transport.requests[0],ensure_ascii=False).encode()),
   total_payload_bytes=sum(len(json.dumps(p,ensure_ascii=False).encode()) for p in transport.requests),final_output='output' in result,
   schema_and_business_validation='PASS' if result['status']=='PASS' else 'NOT_REACHED',elapsed_seconds=result['elapsed_seconds'],
   rate_coverage=sorted({(x['as_of'],x['rate']['kind']) for x in tools.returned_rates}),evidence_matches=len(tools.returned_matches),
   timeout_diagnostics=result.get('diagnostics',[])))
 assert rows[1]['status']=='PASS' and rows[1]['duplicates']==0
 (ROOT/'evidence/optimization-20261204/comparison.json').write_text(json.dumps({'scenario':'P01 existing synthetic fixture; deterministic policy responds to exposed tools and parallel flag; not real LLM','rows':rows},indent=2),encoding='utf8')
 print(json.dumps([{k:v for k,v in r.items() if k!='timeout_diagnostics'} for r in rows]))
asyncio.run(main())
