"""STEP02-C.2와 Workflow의 독립 실행 증거. 이전 증거는 덮어쓰지 않는다."""
import argparse
from datetime import datetime,timezone,timedelta
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]; REPO=ROOT.parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tests')]
from run_foundation_tests import run


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path)
    args=parser.parse_args(); now=datetime.now(timezone(timedelta(hours=9)))
    target=args.output or ROOT/'evidence'/('step02c_results_'+now.strftime('%Y%m%d_%H%M%S_%f')+'.json')
    if target.exists(): raise SystemExit('기존 증거 보존: 새 출력 경로가 필요합니다.')
    loader=unittest.TestLoader(); results={}
    groups={'foundation':['test_canonical','test_context','test_foundation','test_journal','test_references','test_schemas'],
        'engine':['test_engine'],'review_lifecycle':['test_review_lifecycle'],
        'handoff_contract':['test_proposal_lifecycle'],'workflow':['test_workflow_cli'],'boundaries':['test_workflow_boundaries'],
        'review_findings':['test_c2_review_findings']}
    for name,modules in groups.items():
        results[name]=run(unittest.TestSuite(loader.loadTestsFromModule(importlib.import_module(m)) for m in modules))
    spec=importlib.util.spec_from_file_location('jcs_c2',ROOT.parent/'test_negotiator_jcs_dependency_step02a.py')
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module); results['jcs']=run(loader.loadTestsFromModule(module))
    discovery=run(loader.discover(str(ROOT/'tests')))
    pip=subprocess.run([sys.executable,'-B','-m','pip','--isolated','--disable-pip-version-check','check'],capture_output=True,text=True)
    with tempfile.TemporaryDirectory(dir=ROOT/'.local') as folder:
        command=[sys.executable,'-B',str(ROOT/'tools/negotiator_cli.py'),'--db',str(Path(folder)/'demo.sqlite3'),'demo','all']
        process=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',timeout=90)
        demo=dict(command=command,exit_code=process.returncode,stdout=json.loads(process.stdout),stderr=process.stderr)
        retry=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',timeout=90)
        demo_retry=dict(exit_code=retry.returncode,stdout=json.loads(retry.stdout),stderr=retry.stderr)
    source_hashes={str(p.relative_to(REPO)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest()
        for directory in ('src','tests','tools','schemas','demo') for p in (ROOT/directory).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    evidence=dict(executed_at_kst=now.isoformat(),scope='STEP02-C.2 및 합성 Offline Workflow',python=platform.python_version(),
        results=results,discovery=discovery,pip_check=dict(exit_code=pip.returncode,stdout=pip.stdout),demo=demo,demo_retry=demo_retry,
        source_hashes=source_hashes,operational_trust='REVIEW_REQUIRED',step03='NOT_TESTED')
    with target.open('x',encoding='utf-8') as f: json.dump(evidence,f,ensure_ascii=False,indent=2)
    for name,value in {**results,'discovery':discovery}.items():
        print(name,{k:value[k] for k in ('tests','passed','failures','errors','skipped')})
        if not value['successful']: print(value['output'])
    print('demo',process.returncode,'retry',retry.returncode,'pip_check',pip.returncode)
    return 0 if all(r['successful'] and r['skipped']==0 for r in [*results.values(),discovery]) and not any([process.returncode,retry.returncode,pip.returncode]) else 1

if __name__=='__main__': raise SystemExit(main())
