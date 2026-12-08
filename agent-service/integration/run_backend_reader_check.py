"""V2.2 approved PRJ-001 GET-only probe. No server startup or write tools.

Read token must already be injected into this process by the approved host.
No .env loading, secrets output, Agent/Operator/Approver credentials required.
"""
import argparse
import asyncio
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from .backend import CommonBackendAdapter, HTTPActivationGrant, BackendFailure

async def run(args):
    token=os.environ.get('P2_READ_TOKEN')
    if not token:
        print('BLOCKED: P2_READ_TOKEN is not injected; no HTTP request performed.')
        return 2
    operations=frozenset({'B41','B04','B06','B13','B16','B21','candidateProductionPlanList'})
    grant=HTTPActivationGrant('http://127.0.0.1:8000',frozenset({'PRJ-001'}),operations,
        frozenset(),'USER_MASTER_V2.2_READER_ONLY')
    out=Path(__file__).resolve().parents[2]/'docs/multi-agent-integration/evidence'/datetime.now(timezone.utc).strftime('backend-reader-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True,exist_ok=False)
    records=[]
    # Constructor requires distinct role fields; Agent role is disabled by grant.
    async with CommonBackendAdapter(base_url=grant.base_url,read_token=token,
            agent_token='DISABLED-NO-AGENT-CREDENTIAL',project_ids=grant.project_ids,
            mode='http',activation=grant,timeout=10) as backend:
        calls=[('B41',{}),('B04',{'resource_id':'PRJ-001'}),
            ('B06',{'resource_id':'PRJ-001','params':{'limit':100}}),
            ('candidateProductionPlanList',{'resource_id':'PRJ-001','params':{'limit':100}}),
            ('B16',{'resource_id':'PRJ-001','params':{'limit':100}}),
            ('B21',{'params':{'project_id':'PRJ-001','limit':100}}),
            ('B13',{'params':{'as_of':args.as_of}})]
        for operation,kwargs in calls:
            method,path,_=backend.operations[operation]
            assert method=='GET'
            entry={'operation':operation,'method':method,'path':path.replace('{id}','PRJ-001'),'query':kwargs.get('params',{})}
            try:
                response=await backend.call(operation,project_id='PRJ-001',**kwargs)
                entry.update(verdict='PASS',response=response,http_status=backend.events[-1].get('http_status'))
                if operation=='B04' and response['data'].get('synthetic') is not True:
                    raise BackendFailure('SYNTHETIC_PROJECT_REQUIRED')
                if isinstance(response['data'],dict) and response['data'].get('next_cursor'):
                    entry['coverage']='FIRST_PAGE_ONLY_REVIEW_REQUIRED'
            except BackendFailure as exc:
                entry.update(verdict='FAIL',code=exc.code,http_status=exc.http_status)
                records.append(entry)
                break
            records.append(entry)
    report={'scope':'PRJ-001 approved Reader only','records':records,'mutations':0,
        'server_started_by_probe':False,'pricing_date':args.as_of,
        'complete':len(records)==len(calls) and all(r['verdict']=='PASS' for r in records)}
    (out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'SHA256.json').write_text(json.dumps({'results.json':hashlib.sha256((out/'results.json').read_bytes()).hexdigest()}),encoding='utf-8')
    print(json.dumps({'complete':report['complete'],'requests':len(records),'evidence':str(out)},ensure_ascii=True))
    return 0 if report['complete'] else 1

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--as-of',default='2026-12-07')
    return asyncio.run(run(parser.parse_args()))

if __name__=='__main__':raise SystemExit(main())
