"""Offline safety/regression runner. Never creates a real approval or live store."""
from datetime import datetime,timezone,timedelta
import hashlib
import argparse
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
MUTABLE=['producer_live_adapter.py','producer_live_experiment.py','producer_live_runtime.py']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def git(*a):return subprocess.check_output(['git',*a],cwd=ROOT).decode('utf-8')

class Recorded(unittest.TextTestResult):
    def __init__(self,*a,**kw):super().__init__(*a,**kw);self.records=[]
    def addSuccess(self,t):super().addSuccess(t);self.records.append(dict(test=t.id(),status='PASS'))
    def addFailure(self,t,e):super().addFailure(t,e);self.records.append(dict(test=t.id(),status='FAIL'))
    def addError(self,t,e):super().addError(t,e);self.records.append(dict(test=t.id(),status='ERROR'))
    def addSkip(self,t,r):super().addSkip(t,r);self.records.append(dict(test=t.id(),status='SKIP'))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--boundary-only',action='store_true');parser.add_argument('--previous-report');args=parser.parse_args()
    start=datetime.now(timezone(timedelta(hours=9)));timer=time.perf_counter()
    dest=ROOT/'evidence'/('producer-live-safety-'+start.strftime('%Y%m%dT%H%M%S%f%z'));dest.mkdir()
    r=dict(status='FAIL',exit_code=1,started_at=start.isoformat(),command=[sys.executable,'-B',Path(__file__).name,*sys.argv[1:]],head=git('rev-parse','HEAD').strip(),
        paid_requests=0,real_backend_requests=0,real_db_calls=0,real_rag_calls=0,live_model='NOT_TESTED',live_private_acl_setup='NOT_TESTED',human_approval='NOT_CREATED',groups={})
    def blocked(*a,**k):raise AssertionError('NETWORK_FORBIDDEN')
    try:
        with patch.object(socket,'create_connection',blocked):
            groups=[('new_safety','test_producer_live_safety.py'),('regression_preparation','test_producer_live_preparation.py'),('regression_runtime','test_producer_runtime.py'),('regression_mapper','test_producer_plan_mapping.py'),('regression_hardening','test_producer_runtime_v02.py')]
            if args.boundary_only:groups=groups[:2]
            for name,pattern in groups:
                suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern=pattern);stream=io.StringIO();t=time.perf_counter()
                result=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=Recorded).run(suite)
                (dest/(name+'.txt')).write_text(stream.getvalue(),encoding='utf-8')
                r['groups'][name]=dict(total=result.testsRun,passed=sum(x['status']=='PASS' for x in result.records),failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),elapsed_seconds=time.perf_counter()-t,records=result.records)
                assert result.wasSuccessful() and result.testsRun>0,name+' failed'
            from test_producer_live_safety import SafetyTests
            from test_producer_live_preparation import PreparationTests
            r['network_attempts']=SafetyTests.network_attempts+PreparationTests.network_attempts
        baseline=json.loads((ROOT/'evidence/live-safety-20261204/before.json').read_text(encoding='utf-8'))
        changed=[]
        for f in baseline['files']:
            p=ROOT.parent/f['path']
            if sha(p)!=f['sha256']:changed.append(f['path'])
        assert set(changed)=={'agent-service/'+p for p in MUTABLE}
        r['preservation']=dict(baseline=len(baseline['files']),unchanged=len(baseline['files'])-len(changed),authorized_changes=changed)
        saved=dest/'baseline-source';saved.mkdir()
        for name in MUTABLE:
            raw=subprocess.check_output(['git','show','HEAD:agent-service/'+name],cwd=ROOT)
            (saved/(name+'.v03.txt')).write_bytes(raw)
        (dest/'implementation.diff').write_text(git('--no-pager','diff','--',*[str(ROOT/n) for n in MUTABLE]),encoding='utf-8')
        carried=0
        if args.boundary_only:
            prior=json.loads(Path(args.previous_report).read_text(encoding='utf-8'));assert prior['status']=='PASS'
            assert prior['source_hashes']['producer_live_runtime.py']==sha(ROOT/'producer_live_runtime.py')
            retained={k:v for k,v in prior['groups'].items() if k in ('regression_runtime','regression_mapper','regression_hardening')}
            carried=sum(v['total'] for v in retained.values());assert carried==116
            r['carried_regression']=dict(report=args.previous_report,groups=retained,reason='Only provider/CLI safety boundaries changed after this run; original Runtime/Mapper/Hardening and wrapper unchanged.')
        r['totals']=dict(new=r['groups']['new_safety']['total'],regression=sum(v['total'] for k,v in r['groups'].items() if k.startswith('regression'))+carried)
        r.update(status='PASS',exit_code=0)
    except Exception as exc:r['failure']=dict(type=type(exc).__name__,message=str(exc) if isinstance(exc,AssertionError) else 'Offline verification failed')
    r['elapsed_seconds']=time.perf_counter()-timer
    r['source_hashes']={n:sha(ROOT/n) for n in MUTABLE+['producer_live_safety.py','tests/test_producer_live_safety.py','verify_producer_live_safety.py']}
    write(dest/'report.json',r);print(json.dumps(dict(status=r['status'],exit_code=r['exit_code'],report=str(dest/'report.json')),ensure_ascii=True));return r['exit_code']

if __name__=='__main__':sys.exit(main())
