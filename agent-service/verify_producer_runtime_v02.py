"""V0.2 verifier: separate A/B/C/D groups, immutable prior evidence."""
import asyncio
from copy import deepcopy
from datetime import datetime
import hashlib
import io
import json
from pathlib import Path
import socket
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

from agent_runtime import Principal
from model_adapter import ModelTurn, ScriptedFake, ToolCall
from producer_runtime import HostContext, ProducerRuntime
from producer_runtime_tools import ProducerMockTools, RuntimeFault
from producer_runtime_fixtures import load_case, scripted_plan
from verify_producer_plan import ROOT, KST, RecordedResult, git, write


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


async def examples(destination):
    observations={}
    with patch.object(socket.socket,'connect',side_effect=AssertionError('NETWORK_FORBIDDEN')) as net:
        for name in ('rag_disabled','no_permission','forbidden_tool','safety_claim','creative_delegation'):
            c=load_case(1);inp=c['input'];model=None
            if name=='rag_disabled':inp['context']['rag_transport']='disabled'
            if name in ('safety_claim','creative_delegation'):
                text='고소 작업 안전 조건은 모두 충족했습니다.' if name=='safety_claim' else '콘셉트 개발은 Producer에게 위임합니다.'
                inp['emails'][0]['body']+=' '+text
                c['backend']['emails_response']['data']['items']=deepcopy(inp['emails'])
                next(r for r in inp['source_registry'] if r['kind']=='email')['excerpt']=inp['emails'][0]['body']
                if name=='creative_delegation':inp['brief']['concept']['value']='Producer에게 위임'
            host=HostContext.from_input(inp)
            if name=='no_permission':host.principal=Principal('denied',frozenset([host.project_id]),frozenset())
            if name=='forbidden_tool':model=ScriptedFake([ModelTurn(calls=[ToolCall('denied-review','create_review',{})])])
            t=ProducerMockTools(inp,c['backend'])
            result=await ProducerRuntime(model or scripted_plan(c),t).run(inp,host)
            assert result['status']==('FAIL' if name in ('no_permission','forbidden_tool') else 'PASS')
            assert all(a['operation'] in ('B04','B06','B12','B13') for a in t.calls)
            if result['status']=='PASS':assert result['output']['handoff']['can_submit_estimate'] is False
            write(destination/(name+'.json'),result)
            observations[name]=dict(status=result['status'],counts=result['tool_counts'],error=result.get('error'),decision=result.get('output',{}).get('decision'))
        c=load_case(1);c['input']['context']['rag_transport']='disabled'
        t=ProducerMockTools(c['input'],c['backend']);h=HostContext.from_input(c['input']);t.bind(h.principal,h.project_id)
        try:t.execute(ToolCall('forced-search','search_evidence',dict(query='synthetic',top_k=1)),actor='negative_test',allowed=c['input']['context']['allowed_tools'],call_ids=set(),max_calls=20,stage='Production Planning')
        except RuntimeFault as exc:assert exc.code=='RAG_DISABLED'
        else:raise AssertionError('Disabled dispatch was not blocked')
        assert not t.calls
        write(destination/'rag_disabled_direct_audit.json',dict(tool_counts=t.counts(),tool_audit=t.audit))
        assert net.call_count==0
    return observations


def main():
    started=datetime.now(KST);timer=time.perf_counter()
    dest=ROOT/'evidence'/('producer-runtime-v02-'+started.strftime('%Y%m%dT%H%M%S%f%z'))
    dest.mkdir(parents=True,exist_ok=False)
    report=dict(status='FAIL',exit_code=1,started_at=started.isoformat(),command=[sys.executable,'-B','verify_producer_runtime_v02.py'],
        branch=git('branch','--show-current').decode().strip(),head=git('rev-parse','HEAD').decode().strip(),
        live_llm='NOT_TESTED',live_backend_acl='NOT_TESTED',general_safety_judgment='NOT_TESTED',
        b13_optimization='NOT_IMPLEMENTED',team_review='REVIEW_REQUIRED',drive_status='NOT_SAVED')
    try:
        suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_producer_runtime_v02.py')
        stream=io.StringIO();t=time.perf_counter()
        result=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=RecordedResult).run(suite)
        (dest/'C-hardening-unittest.txt').write_text(stream.getvalue(),encoding='utf-8')
        report['C_new_tests']=dict(total=result.testsRun,passed=sum(x['status']=='PASS' for x in result.records),
            failed=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),records=result.records,
            elapsed_seconds=time.perf_counter()-t,exit_code=0 if result.wasSuccessful() else 1)
        assert result.wasSuccessful(),'New tests failed'
        report['examples']=asyncio.run(examples(dest))
        cmd=[sys.executable,'-B','verify_producer_runtime.py']
        child=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace')
        (dest/'ABD.stdout.txt').write_text(child.stdout,encoding='utf-8')
        (dest/'ABD.stderr.txt').write_text(child.stderr,encoding='utf-8')
        summary=json.loads(child.stdout.strip().splitlines()[-1]);prior=json.loads(Path(summary['report']).read_text(encoding='utf-8'))
        report['ABD_command']=cmd;report['ABD_exit_code']=child.returncode;report['ABD_report']=summary['report']
        report['A_runtime_regression']=prior['runtime_tests'];report['B_mapper_regression']=prior.get('mapper_regression')
        report['D_original_cases']=prior.get('cases')
        assert child.returncode==0 and prior['status']=='PASS','Regression verification failed'
        before=json.loads((ROOT/'evidence/runtime-v02-preservation-20261204/before.json').read_text(encoding='utf-8'))
        report['preservation']=[]
        for entry in before['files']:
            path=ROOT.parent/entry['path'];actual=sha(path);mutable=entry['path'] in before['mutable_paths']
            row=dict(path=entry['path'],before=entry['sha256'],after=actual,mutable=mutable)
            if mutable:
                saved=ROOT/'evidence/runtime-v02-preservation-20261204'/(path.name+'.v01.txt')
                row['v01_copy_sha256']=sha(saved);assert sha(saved)==entry['sha256']
            else:assert actual==entry['sha256'],'Preserved file changed: '+entry['path']
            report['preservation'].append(row)
        assert not git('diff','HEAD','--name-only').strip()
        report['fix_status']={f'FIX-{i:02}':'PASS' for i in range(1,7)}
        report.update(status='PASS',exit_code=0)
    except Exception as exc:
        report['failure']=dict(type=type(exc).__name__,message=str(exc) if isinstance(exc,AssertionError) else 'Verification stopped')
    report['source_hashes']={str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'producer_runtime.py',ROOT/'producer_runtime_tools.py',ROOT/'tests/test_producer_runtime_v02.py',Path(__file__)]}
    report['elapsed_seconds']=time.perf_counter()-timer;report['finished_at']=datetime.now(KST).isoformat()
    write(dest/'report.json',report)
    print(json.dumps(dict(status=report['status'],exit_code=report['exit_code'],report=str(dest/'report.json'))))
    return report['exit_code']


if __name__=='__main__':sys.exit(main())
