"""Offline verification only: blocks network and never enables live approval."""
from collections import Counter
from datetime import datetime,timezone,timedelta
import hashlib
import importlib.metadata
import io
import json
from pathlib import Path
import socket
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT).decode('utf-8')


class Recorded(unittest.TextTestResult):
    def __init__(self,*a,**kw):super().__init__(*a,**kw);self.records=[]
    def addSuccess(self,t):super().addSuccess(t);self.records.append(dict(test=t.id(),status='PASS'))
    def addFailure(self,t,e):super().addFailure(t,e);self.records.append(dict(test=t.id(),status='FAIL'))
    def addError(self,t,e):super().addError(t,e);self.records.append(dict(test=t.id(),status='ERROR'))
    def addSkip(self,t,r):super().addSkip(t,r);self.records.append(dict(test=t.id(),status='SKIP'))


def schema_stats(schema):
    counts=Counter();properties=0;depth=0
    def walk(node,d=0,seen=()):
        nonlocal properties,depth
        if isinstance(node,dict):
            counts.update(k for k in node if k in ('$ref','$defs','anyOf','enum','additionalProperties','required','items'))
            if node.get('type')=='null':counts['null']+=1
            if node.get('type')=='object' or 'properties' in node:d+=1;depth=max(depth,d);properties+=len(node.get('properties',{}))
            if '$ref' in node:
                ref=node['$ref'].split('/')[-1]
                if ref not in seen:walk(schema.get('$defs',{}).get(ref,{}),d,seen+(ref,))
            for k,v in node.items():
                if k!='$defs':walk(v,d,seen)
        elif isinstance(node,list):
            for v in node:walk(v,d,seen)
    walk(schema)
    return dict(bytes=len(json.dumps(schema,ensure_ascii=False).encode()),keywords=dict(counts),expanded_properties=properties,object_depth=depth)


def main():
    started=datetime.now(timezone(timedelta(hours=9)));timer=time.perf_counter()
    dest=ROOT/'evidence'/('producer-live-preparation-'+started.strftime('%Y%m%dT%H%M%S%f%z'));dest.mkdir()
    report=dict(status='FAIL',exit_code=1,started_at=started.isoformat(),command=[sys.executable,'-B',str(Path(__file__).name)],head=git('rev-parse','HEAD').strip(),
        live_llm='NOT_TESTED',provider_api_acceptance='NOT_TESTED',account_model_access='NOT_VERIFIED',paid_requests=0,backend_requests=0,human_scores=None)
    def blocked(*a,**kw):raise AssertionError('NETWORK_FORBIDDEN')
    try:
        # IsolatedAsyncioTestCase creates a Windows loopback self-pipe BEFORE setUp.
        # Each test blocks socket.connect in setUp, after that internal pipe exists.
        with patch.object(socket,'create_connection',blocked):
            suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_producer_live_preparation.py');stream=io.StringIO()
            result=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=Recorded).run(suite)
            from test_producer_live_preparation import PreparationTests
            report['blocked_network_attempts']=PreparationTests.network_attempts
            (dest/'new-tests.txt').write_text(stream.getvalue(),encoding='utf-8')
            report['new_tests']=dict(total=result.testsRun,passed=sum(r['status']=='PASS' for r in result.records),failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),records=result.records)
            assert result.wasSuccessful(),'New tests failed'
            from producer_live_adapter import output_schema,SCHEMES
            from producer_live_cases import all_cases
            from producer_live_experiment import main_async
            import argparse,asyncio
            for p in ('openai','gemini'):
                schema=output_schema(p);write(dest/(p+'-provider-schema.json'),schema)
                report.setdefault('provider_schemas',{})[p]=schema_stats(schema)
            report['original_output_schema']=schema_stats(dict(SCHEMES['$defs']['ProducerOutput'],**{'$defs':SCHEMES['$defs']}))
            case_dir=ROOT/'producer_live_evaluation/inputs';case_dir.mkdir(exist_ok=True)
            report['synthetic_cases']=[]
            for c in all_cases():
                p=case_dir/(c['case_id']+'.json')
                if p.exists():assert json.loads(p.read_text(encoding='utf-8'))==c
                else:write(p,c)
                report['synthetic_cases'].append(dict(case_id=c['case_id'],path=str(p.relative_to(ROOT)),sha256=sha(p),model_judgment='NOT_TESTED'))
            config=asyncio.run(main_async(argparse.Namespace(mode='prepare',provider='openai',cases=[1,3],approval_file=None)))
            write(dest/'approval-bindings-disabled.json',config)
            denied=asyncio.run(main_async(argparse.Namespace(mode='live',provider='openai',cases=[1],approval_file=None)))
            assert denied['error']=='LIVE_NOT_APPROVED' and denied['provider_requests']==0
            report['unapproved_live_probe']=denied
        before=json.loads((ROOT/'evidence/live-preparation-20261204/before.json').read_text(encoding='utf-8'))
        mismatches=[e['path'] for e in before['files'] if sha(ROOT.parent/e['path'])!=e['sha256']]
        report['preservation']=dict(count=len(before['files']),mismatches=mismatches);assert not mismatches
        report['tracked_diff']=git('diff','HEAD','--name-only');assert not report['tracked_diff']
        report['dependencies']={p:importlib.metadata.version(p) for p in ('jsonschema','referencing','httpx2')}
        report.update(status='PASS',exit_code=0)
    except Exception as exc:report['failure']=dict(type=type(exc).__name__,message=str(exc) if isinstance(exc,AssertionError) else 'Verification failed')
    paths=[ROOT/n for n in ('producer_provider_common.py','producer_live_adapter.py','producer_live_runtime.py','producer_live_cases.py','producer_live_experiment.py','verify_producer_live_preparation.py','tests/test_producer_live_preparation.py')]
    report['source_hashes']={str(p.relative_to(ROOT)):sha(p) for p in paths}
    report['elapsed_seconds']=time.perf_counter()-timer;write(dest/'report.json',report)
    print(json.dumps(dict(status=report['status'],exit_code=report['exit_code'],report=str(dest/'report.json')),ensure_ascii=False))
    return report['exit_code']


if __name__=='__main__':sys.exit(main())
