"""Persist separate Runtime/Mapper results and actual offline call ledgers."""
import asyncio
from collections import Counter
from dataclasses import asdict
from datetime import datetime
import hashlib
import importlib.metadata
import io
import json
from pathlib import Path
import platform
import socket
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

from producer_runtime import ProducerRuntime, HostContext, RuntimeLimits
from producer_runtime_tools import ProducerMockTools
from producer_runtime_fixtures import load_case, scripted_plan
from verify_producer_plan import ROOT, KST, COMMON, BACKEND, RecordedResult, git, write


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


async def cases(destination):
    results=[]
    # Install after Windows event-loop socketpair initialization.
    with patch.object(socket.socket,'connect',side_effect=AssertionError('NETWORK_FORBIDDEN')) as network:
        for index in range(7):
            case=load_case(index);inp=case['input']
            runtime=ProducerRuntime(scripted_plan(case),ProducerMockTools(inp,case['backend']))
            result=await runtime.run(inp,HostContext.from_input(inp))
            assert result['status']=='PASS',result.get('error')
            assert result['output']['decision']==case['expected_output']['decision']
            assert result['disposition']=='REVIEW_REQUIRED'
            assert result['output']['handoff']['can_submit_estimate'] is False
            assert result['save_request']['producer_result']==result['output']
            assert all(c['operation'] in ('B04','B06','B12','B13') for c in result['tool_calls'])
            assert not any(result['forbidden_calls'].values())
            write(destination/(case['case_id']+'.json'),result)
            results.append(dict(case_id=case['case_id'],status=result['status'],decision=result['output']['decision'],
                disposition=result['disposition'],can_submit_estimate=False,mapper_match=True,
                response_origin=result['response_origin'],model_calls=result['model_calls'],
                operations=dict(Counter(c['operation'] for c in result['tool_calls'])),
                forbidden_calls=result['forbidden_calls'],elapsed_seconds=result['elapsed_seconds']))
        assert network.call_count==0
    return results,network.call_count


def main():
    start=datetime.now(KST);timer=time.perf_counter()
    destination=ROOT/'evidence'/('producer-runtime-'+start.strftime('%Y%m%dT%H%M%S%f%z'))
    destination.mkdir(parents=True,exist_ok=False)
    protected=[ROOT.parent/p for p in git('ls-files','-z').decode('utf-8').split('\0') if p]
    preserved=['PRODUCER_DAY04_DRIVE_RECEIPT_20261204.json','PRODUCER_DAY04_GITHUB_HANDOVER_20261204_v0.1.md',
        'PRODUCER_DEVELOPMENT_LOG_20261204_v0.1.md','evidence/final-review-20261203/completed/final-state.json',
        'evidence/final-review-20261203/regression_runner.py.txt','evidence/final-review-20261203/sitecustomize.py.txt',
        'evidence/independent-env-20261204/cache-recovery-final.txt','evidence/independent-env-20261204/cache-recovery.txt']
    protected += [ROOT/p for p in preserved]
    before={str(p.relative_to(ROOT.parent)):digest(p) for p in protected if p.is_file()}
    report=dict(status='FAIL',exit_code=1,started_at=start.isoformat(),command=[sys.executable,'-B','verify_producer_runtime.py'],
        cwd=str(ROOT),branch=git('branch','--show-current').decode().strip(),head=git('rev-parse','HEAD').decode().strip(),
        python=platform.python_version(),executable=sys.executable,common_commit=COMMON,backend_commit=BACKEND,
        dependencies={n:importlib.metadata.version(n) for n in ('jsonschema','referencing','httpx2')},
        limits=asdict(RuntimeLimits()),limit_policy='OFFLINE_TEST_ONLY_NOT_JOINTLY_APPROVED',
        live_llm='NOT_TESTED',live_backend='NOT_TESTED',live_rag='NOT_TESTED',db='NOT_TESTED',
        real_authentication='NOT_TESTED',team_integration='REVIEW_REQUIRED',drive_status='NOT_SAVED')
    try:
        suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_producer_runtime.py')
        stream=io.StringIO();t=time.perf_counter()
        result=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=RecordedResult).run(suite)
        (destination/'runtime-unittest.txt').write_text(stream.getvalue(),encoding='utf-8')
        report['runtime_tests']=dict(total=result.testsRun,passed=sum(r['status']=='PASS' for r in result.records),
            failed=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
            elapsed_seconds=time.perf_counter()-t,exit_code=0 if result.wasSuccessful() else 1,records=result.records)
        assert result.wasSuccessful(),'Runtime tests failed'
        report['cases'],report['case_socket_connect_attempts']=asyncio.run(cases(destination))
        command=[sys.executable,'-B','verify_producer_plan.py'];t=time.perf_counter()
        child=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
        (destination/'mapper-run.stdout.txt').write_text(child.stdout,encoding='utf-8')
        (destination/'mapper-run.stderr.txt').write_text(child.stderr,encoding='utf-8')
        summary=json.loads(child.stdout.strip().splitlines()[-1]);mapper=json.loads(Path(summary['report']).read_text(encoding='utf-8'))
        report['mapper_regression']=dict(command=command,exit_code=child.returncode,wall_seconds=time.perf_counter()-t,
            report=summary['report'],tests=mapper['tests'],status=mapper['status'],elapsed_seconds=mapper['elapsed_seconds'],
            socket_connect_attempts=mapper['socket_connect_attempts'])
        assert child.returncode==0 and mapper['status']=='PASS' and mapper['tests']['total']==42
        after={str(p.relative_to(ROOT.parent)):digest(p) for p in protected if p.is_file()}
        report['protected_files']=dict(count=len(before),before=before,after=after,equal=before==after)
        assert before==after,'Protected files changed'
        report['tracked_diff']=git('--no-pager','diff','HEAD','--name-only').decode('utf-8')
        assert not report['tracked_diff'],'Tracked files changed'
        report.update(status='PASS',exit_code=0)
    except Exception as exc:
        report['failure']=dict(type=type(exc).__name__,message=str(exc) if isinstance(exc,AssertionError) else 'Verification stopped')
    report['source_hashes']={p.name:digest(p) for p in [ROOT/'producer_runtime.py',ROOT/'producer_runtime_tools.py',
        ROOT/'producer_runtime_fixtures.py',ROOT/'producer_runtime_policy.json',ROOT/'verify_producer_runtime.py',ROOT/'tests/test_producer_runtime.py']}
    report['elapsed_seconds']=time.perf_counter()-timer;report['finished_at']=datetime.now(KST).isoformat()
    write(destination/'report.json',report)
    print(json.dumps(dict(status=report['status'],exit_code=report['exit_code'],report=str(destination/'report.json'))))
    return report['exit_code']


if __name__=='__main__':sys.exit(main())
