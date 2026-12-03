"""Reproducible offline final review; product and official source files stay unchanged."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

SERVICE = Path(__file__).resolve().parents[2]
REPO = SERVICE.parent
OUT = Path(__file__).resolve().parent
PIN = '1b6b6a7a78b708c55d0826d1711cca659c908c93'
OLD = SERVICE / 'evidence/producer-plan-20261203T170521420551+0900'
AUTHORED = ['producer_plan_mapper.py', 'producer_plan_offline.py', 'tests/test_producer_plan_mapping.py',
            'verify_producer_plan.py', 'PRODUCER_PHASE_B_PLAN_20261203.md',
            'PRODUCER_DEVELOPMENT_LOG_20261203.md', 'P2_AI_Producer_Plan_Mapping_김형석_20261203_v0.1.md',
            'producer_references/README.md']


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args, cwd=REPO):
    return subprocess.check_output(['git', '-c', 'safe.directory=' + str(cwd), *args], cwd=cwd)


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


GUARD = '''import sys, os, json
from pathlib import Path
log = Path(os.environ['REVIEW_GUARD_LOG'])
def record(event):
    with log.open('a', encoding='utf-8') as f:
        f.write(json.dumps({'pid':os.getpid(), 'event':event})+'\\n')
record('guard_loaded')
def audit(event, args):
    if event in ('socket.connect','socket.getaddrinfo','socket.sendto'):
        # CPython Windows socketpair may implement asyncio's internal wakeup pipe
        # using a private loopback connection. This is not an HTTP/DB connection.
        frame = sys._getframe(1)
        while frame:
            if frame.f_code.co_filename.endswith('socket.py') and frame.f_code.co_name in ('socketpair','_fallback_socketpair'):
                record('internal_socketpair')
                return
            frame = frame.f_back
        record('BLOCKED_'+event)
        raise RuntimeError('OFFLINE_NETWORK_FORBIDDEN')
    if event == 'import' and args[0].split('.')[0] in ('psycopg','psycopg2','sqlalchemy','sqlite3','pymysql'):
        record('BLOCKED_database_import')
        raise RuntimeError('OFFLINE_DATABASE_FORBIDDEN')
sys.addaudithook(audit)
'''

RUNNER = '''import json, sys, unittest, time
from pathlib import Path
class Result(unittest.TextTestResult):
    records=[]
    def addSuccess(self,t):
        super().addSuccess(t); self.records.append({'test':t.id(),'status':'PASS'})
    def addFailure(self,t,e):
        super().addFailure(t,e); self.records.append({'test':t.id(),'status':'FAIL'})
    def addError(self,t,e):
        super().addError(t,e); self.records.append({'test':t.id(),'status':'ERROR'})
    def addSkip(self,t,r):
        super().addSkip(t,r); self.records.append({'test':t.id(),'status':'SKIP'})
started=time.perf_counter()
suite=unittest.defaultTestLoader.discover('tests',pattern='test_*.py')
result=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)
Path(sys.argv[1]).write_text(json.dumps({'total':result.testsRun,'passed':sum(x['status']=='PASS' for x in result.records),
 'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),
 'elapsed_seconds':time.perf_counter()-started,'records':result.records}),encoding='utf-8')
sys.exit(0 if result.wasSuccessful() else 1)
'''


def main():
    started = time.perf_counter()
    report = dict(started_at=datetime.now(timezone(timedelta(hours=9))).isoformat(),
                  status='FAIL', exit_code=1, scope='FINAL_OFFLINE_REVIEW', source_commit=PIN)
    try:
        baseline = read(OLD / 'report.json')
        report['previous_producer_result'] = dict(report=str(OLD / 'report.json'), tests=baseline['tests'],
            elapsed_seconds=baseline['elapsed_seconds'], exit_code=baseline['exit_code'])
        report['git_before'] = dict(branch=git('branch','--show-current').decode().strip(),
            head=git('rev-parse','HEAD').decode().strip(), status=git('-c','core.quotepath=false','status','--short','--untracked-files=all').decode())
        report['authored_eight'] = [{'path':str(SERVICE / p), 'sha256':digest(SERVICE / p)} for p in AUTHORED]
        report['prior_source_unchanged'] = {p:digest(SERVICE / p)==sha for p,sha in baseline['source_hashes'].items()}
        assert all(report['prior_source_unchanged'].values())
        report['original_references_unchanged'] = {p:digest(SERVICE / 'producer_references' / p)==v['sha256']
            for p,v in baseline['references'].items()}
        assert all(report['original_references_unchanged'].values())
        reused = list(baseline['reused_modules'])
        report['reused_communication_modules'] = {}
        for name in reused:
            current = (SERVICE / name).read_bytes()
            pinned = git('show',PIN+':agent-service/'+name)
            assert current == pinned
            report['reused_communication_modules'][name] = dict(sha256=digest(SERVICE / name), byte_match=True)
        communication = REPO.parent / 'p2-hope-ai-production-manager'
        tracked = git('ls-files','-z','agent-service','docs/communication-agent',cwd=communication).decode().split('\0')
        tracked = [p for p in tracked if p and '/evidence/' not in p]
        before = {p:digest(communication / p) for p in tracked if (communication / p).is_file()}
        report['communication_worktree_before'] = dict(head=git('rev-parse','HEAD',cwd=communication).decode().strip(),
            status=git('status','--porcelain',cwd=communication).decode(), hashes=before)
        # Recalculate counts from actual method/path ledger, not stored counters.
        previews = read(SERVICE / 'producer_references/preview-expected.json')
        report['group_a_audit'] = []
        for expected in previews['cases']:
            data = read(OLD / (expected['case_id']+'.json'))
            calls = data['calls']
            saved, detail = data['saved']['data'], data['detail']['data']
            pid = detail['project_id']
            assert data['request'] == expected['request']
            assert [(c['method'],c['path']) for c in calls] == [('POST',f'/api/v1/projects/{pid}/production-plans'),
                ('GET','/api/v1/production-plans/'+saved['plan_version_id'])]
            assert calls[0]['body'] == data['request']
            assert detail['producer_result'] == data['request']['producer_result']
            assert all(saved[k] == detail[k] for k in ('plan_id','plan_version_id','version','content_hash'))
            counts = dict(B29=sum(c['path'].endswith('/transitions') for c in calls),
                B14=sum(c['method']=='POST' and c['path'].endswith('/estimates') for c in calls),
                human_review=sum(c['path'].endswith('/reviews') for c in calls))
            assert all(v == 0 for v in counts.values())
            assert data['disposition'] == expected['expected_disposition'] == 'REVIEW_REQUIRED'
            report['group_a_audit'].append(dict(case_id=expected['case_id'],decision=data['producer_decision'],
                request_match=True,save_detail_link=True,disposition=data['disposition'],counts=counts,
                actual_calls=calls,status='PASS'))
        group_b = baseline['group_b']
        review, detail = group_b['external_review']['data'], group_b['detail']['data']
        candidate = group_b['candidate']
        assert candidate['plan_version_id'] == review['plan_version_id'] == detail['plan_version_id']
        assert candidate['plan_review_id'] == review['review_id'] == detail['review']['review_id']
        report['group_b_audit'] = dict(status='PASS',candidate=candidate,selected_option=review['selected_option_id'],
            actual_calls=group_b['calls'])
        # Build an isolated pinned test snapshot. No checkout/branch/worktree mutation.
        with tempfile.TemporaryDirectory(prefix='producer-final-review-') as tmp:
            temp = Path(tmp).resolve()
            assert temp.parent == Path(tempfile.gettempdir()).resolve()
            snapshot, guard = temp / 'snapshot', temp / 'guard'
            guard.mkdir()
            (guard / 'sitecustomize.py').write_text(GUARD,encoding='utf-8')
            (OUT / 'sitecustomize.py.txt').write_text(GUARD,encoding='utf-8')
            paths = git('ls-tree','-r','--name-only','-z',PIN,'agent-service','docs/communication-agent').decode().split('\0')
            manifest = {}
            for p in paths:
                if not p or '/evidence/' in p:
                    continue
                if not (p.endswith(('.py','.json','.txt')) or '/prompts/' in p):
                    continue
                data = git('show', PIN+':'+p)
                dest = snapshot / p
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(data)
                manifest[p] = hashlib.sha256(data).hexdigest()
            # The exact reused files under review are used in regression, with equality proven above.
            for p in reused:
                (snapshot / 'agent-service' / p).write_bytes((SERVICE / p).read_bytes())
            runner = snapshot / 'agent-service/run_final_regression.py'
            runner.write_text(RUNNER,encoding='utf-8')
            (OUT / 'regression_runner.py.txt').write_text(RUNNER,encoding='utf-8')
            write('communication-source-manifest.json',manifest)
            environment = {k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','TEMP','TMP','PATH','PATHEXT','COMSPEC',
                'USERPROFILE','LOCALAPPDATA','APPDATA') if k in os.environ}
            environment.update(PYTHONUTF8='1',PYTHONIOENCODING='utf-8',PYTHONDONTWRITEBYTECODE='1',
                PYTHONPATH=str(guard),REVIEW_GUARD_LOG=str(OUT / 'offline-guard.jsonl'))
            cmd = [sys.executable,'-B',str(runner),str(OUT / 'communication-tests.json')]
            run = subprocess.run(cmd,cwd=runner.parent,env=environment,capture_output=True,encoding='utf-8',timeout=120)
            (OUT / 'communication-unittest.txt').write_text(run.stdout+run.stderr,encoding='utf-8')
            report['communication_regression'] = dict(command=cmd,exit_code=run.returncode,
                **read(OUT / 'communication-tests.json'))
            assert run.returncode == 0, 'Communication regression failed'
            assert all(digest(snapshot / p)==sha for p,sha in manifest.items())
            report['isolated_snapshot_unchanged'] = True
            producer_run = subprocess.run([sys.executable,'-B','verify_producer_plan.py'],cwd=SERVICE,
                env=environment,capture_output=True,encoding='utf-8',timeout=60)
            (OUT / 'producer-rerun.txt').write_text(producer_run.stdout+producer_run.stderr,encoding='utf-8')
            report['producer_rerun'] = dict(command=[sys.executable,'-B','verify_producer_plan.py'],
                process_exit_code=producer_run.returncode,**json.loads(producer_run.stdout))
            assert producer_run.returncode == 0
        guard_events = [json.loads(line) for line in (OUT / 'offline-guard.jsonl').read_text().splitlines()]
        report['offline_guard'] = dict(loaded_processes=sum(e['event']=='guard_loaded' for e in guard_events),
            blocked_events=[e for e in guard_events if e['event'].startswith('BLOCKED')],
            internal_socketpair_events=sum(e['event']=='internal_socketpair' for e in guard_events),
            credentials_inherited=False)
        assert not report['offline_guard']['blocked_events']
        after = {p:digest(communication / p) for p in before}
        assert after == before
        assert git('status','--porcelain',cwd=communication).decode() == report['communication_worktree_before']['status']
        report['communication_worktree_unchanged'] = dict(files_compared=len(before),all_equal=True)
        # Secret scan emits only file/line/rule, never matched values.
        patterns = {'private_key':r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
            'provider_key':r'\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{24,}|AIza[A-Za-z0-9_-]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})',
            'aws_access_key':r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
            'credential_url':r'(?:postgres(?:ql)?|mysql)://[^\s/:]+:[^\s/@]+@'}
        findings, files = [], []
        for p in SERVICE.rglob('*'):
            if not p.is_file() or p.suffix not in ('.py','.json','.jsonl','.md','.txt'):
                continue
            files.append(str(p.relative_to(REPO)))
            for line_no,line in enumerate(p.read_text(encoding='utf-8-sig').splitlines(),1):
                for rule,pattern in patterns.items():
                    if re.search(pattern,line):
                        findings.append(dict(file=str(p.relative_to(REPO)),line=line_no,rule=rule))
        sensitive = [str(p.relative_to(REPO)) for p in SERVICE.rglob('*') if p.is_file() and
            (p.name in ('.env','credentials.json','token.json') or p.suffix in ('.db','.sqlite','.sqlite3','.pem','.key'))]
        report['security_scan'] = dict(scope='all current agent-service text/evidence files; pattern scan, not a universal secret proof',
            files_scanned=len(files),rules=list(patterns),findings=findings,sensitive_files=sensitive)
        assert not findings and not sensitive
        report['git_diff_check'] = subprocess.run(['git','diff','--check'],cwd=REPO,capture_output=True,text=True).returncode
        assert report['git_diff_check'] == 0
        assert git('diff','--name-only').decode() == ''
        assert git('diff','--cached','--name-only').decode() == ''
        report['git_after'] = dict(branch=git('branch','--show-current').decode().strip(),
            head=git('rev-parse','HEAD').decode().strip(),
            status=git('-c','core.quotepath=false','status','--short','--untracked-files=all').decode())
        report.update(status='PASS',exit_code=0)
    except Exception as exc:
        report['failure'] = dict(type=type(exc).__name__,message=str(exc) if isinstance(exc,AssertionError) else 'Review stopped; inspect logs')
    report['elapsed_seconds'] = time.perf_counter()-started
    write('report.json',report)
    print(json.dumps({k:report.get(k) for k in ('status','exit_code','elapsed_seconds','failure')},ensure_ascii=True))
    return report['exit_code']


if __name__ == '__main__':
    sys.exit(main())
