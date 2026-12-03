"""Finish unaffected audit checks; preserve the initial failed preservation audit."""
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from review import SERVICE, REPO, OUT, OLD, AUTHORED, PIN, digest, git, read


def main():
    previous = read(OUT / 'report.json')
    report = dict(previous)
    report['initial_audit'] = dict(path=str(OUT / 'report.json'), sha256=digest(OUT / 'report.json'),
        status=previous['status'],exit_code=previous['exit_code'],
        reason='Concurrent changes in the separate Communication worktree failed the preservation assertion after both test suites passed')
    report.pop('failure',None)
    source = REPO.parent / 'p2-hope-ai-production-manager'
    before = previous['communication_worktree_before']['hashes']
    after = {p:digest(source / p) for p in before}
    changed = [p for p in before if before[p] != after[p]]
    report['communication_worktree_unchanged'] = dict(status='REVIEW_REQUIRED',
        files_compared=len(before),all_equal=not changed, changed_paths=changed,
        before_hashes={p:before[p] for p in changed},after_hashes={p:after[p] for p in changed},
        current_status=git('status','--porcelain',cwd=source).decode(),
        current_head=git('rev-parse','HEAD',cwd=source).decode().strip(),
        attribution='Observed concurrent changes; actor unknown. This review writes only its own worktree and temporary snapshot.')
    report['authored_eight_unchanged'] = {r['path']:digest(Path(r['path']))==r['sha256'] for r in previous['authored_eight']}
    assert all(report['authored_eight_unchanged'].values())
    old_result = read(OLD / 'report.json')
    rerun = read(Path(previous['producer_rerun']['report']))
    assert rerun['status']=='PASS' and rerun['tests']['total']==42
    assert rerun['source_hashes']==old_result['source_hashes']
    assert rerun['references']==old_result['references']
    assert rerun['reused_modules']==old_result['reused_modules']
    report['producer_rerun']['results'] = rerun['tests']
    report['producer_rerun']['same_implementation_and_reference_hashes'] = True
    # Independent verification of the fresh ledgers, in addition to the original ones.
    fresh_dir = Path(previous['producer_rerun']['report']).parent
    fresh=[]
    for case in rerun['group_a']:
        observed=read(fresh_dir / (case['case_id']+'.json'))
        ledger=observed['calls']
        forbidden=[c for c in ledger if c['path'].endswith(('/transitions','/estimates','/reviews'))]
        assert len(ledger)==2 and not forbidden
        assert observed['request']==read(OLD/(case['case_id']+'.json'))['request']
        assert observed['disposition']=='REVIEW_REQUIRED'
        fresh.append(dict(case_id=case['case_id'],save=sum(c['method']=='POST' for c in ledger),
            detail=sum(c['method']=='GET' for c in ledger),forbidden_calls=len(forbidden),status='PASS'))
    report['fresh_call_ledger_audit']=fresh
    patterns={'private_key':r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
        'provider_key':r'\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{24,}|AIza[A-Za-z0-9_-]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})',
        'aws_access_key':r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
        'credential_url':r'(?:postgres(?:ql)?|mysql)://[^\s/:]+:[^\s/@]+@',
        'jwt':r'\beyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}'}
    findings=[]
    files=[]
    for p in SERVICE.rglob('*'):
        if not p.is_file() or p.suffix not in ('.py','.md','.json','.jsonl','.txt'):
            continue
        files.append(dict(path=str(p.relative_to(REPO)),sha256=digest(p)))
        for line_no,line in enumerate(p.read_text(encoding='utf-8-sig').splitlines(),1):
            for rule,pattern in patterns.items():
                if re.search(pattern,line):
                    findings.append(dict(file=str(p.relative_to(REPO)),line=line_no,rule=rule))
    sensitive=[str(p.relative_to(REPO)) for p in SERVICE.rglob('*') if p.is_file() and
        (p.name in ('.env','credentials.json','token.json') or p.suffix in ('.db','.sqlite','.sqlite3','.pem','.key'))]
    assert not findings and not sensitive
    report['security_scan']=dict(status='PASS',rules=list(patterns),files_scanned=len(files),
        findings=findings,sensitive_files=sensitive,files=files,
        limitation='Pattern scan and sensitive-filename scan; cannot prove absence of every possible secret. Test placeholder strings are not real credentials.')
    report['git_after']=dict(branch=git('branch','--show-current').decode().strip(),head=git('rev-parse','HEAD').decode().strip(),
        status=git('-c','core.quotepath=false','status','--short','--untracked-files=all').decode(),
        tracked_diff=git('diff','--name-only').decode(),staged_diff=git('diff','--cached','--name-only').decode())
    assert not report['git_after']['tracked_diff'] and not report['git_after']['staged_diff']
    report['git_diff_check']=subprocess.run(['git','diff','--check'],cwd=REPO,capture_output=True).returncode
    assert report['git_diff_check']==0
    report['status']='REVIEW_REQUIRED' if changed else 'PASS'
    report['exit_code']=0  # completed audit; REVIEW_REQUIRED is explicitly not all-PASS
    report['finished_at']=datetime.now(timezone(timedelta(hours=9))).isoformat()
    report['live_services']='NOT_TESTED; no actual LLM, Backend or DB requests'
    report['git_write_operations']='NONE: no commit/push/PR/merge/checkout/reset/stash'
    destination=OUT / 'completed'
    destination.mkdir(exist_ok=False)
    (destination/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=report['status'],communication_tests=report['communication_regression']['total'],
        producer_rerun=rerun['tests']['total'],security_findings=len(findings),security_files=len(files),
        changed_communication_paths=changed,report=str(destination/'report.json')),ensure_ascii=True))


if __name__=='__main__':
    main()
