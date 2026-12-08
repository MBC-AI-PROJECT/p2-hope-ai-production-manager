"""Re-run only preparation checks; refuses to train and never opens held-out evaluation."""
import ast
import os
import subprocess
import sys
from .core import ROOT,write_json


def main():
    evidence=ROOT/'docs/bert/evidence'
    env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',TEMP=str(ROOT/'temp'),TMP=str(ROOT/'temp'))
    commands=[('pip-check',[sys.executable,'-m','pip','check'],0,None),
        ('tests-final',[sys.executable,'-B','-m','unittest','discover','-s','experiments/communication_bert/tests','-v'],0,None),
        ('dataset-validation',[sys.executable,'-B','-m','experiments.communication_bert.validate_dataset'],0,None),
        ('train-guard',[sys.executable,'-B','-m','experiments.communication_bert.train','--check-only'],2,'REVIEW_REQUIRED'),
        ('evaluate-guard',[sys.executable,'-B','-m','experiments.communication_bert.evaluate','--allow-final-test'],2,'REVIEW_REQUIRED'),
        ('gpu-offline-console',[sys.executable,'-B','-m','experiments.communication_bert.verify_environment'],0,None)]
    results=[]
    for name,command,wanted,marker in commands:
        result=subprocess.run(command,cwd=ROOT,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace')
        text=result.stdout+'\n'+result.stderr
        (evidence/f'{name}.txt').write_text(text,encoding='utf-8')
        passed=result.returncode==wanted and (marker is None or marker in text)
        results.append(dict(name=name,command=command,exit_code=result.returncode,expected_exit_code=wanted,passed=passed))
        print(name, 'PASS' if passed else 'FAIL',flush=True)
        if not passed:
            print(text[-4000:])
    for path in (ROOT/'experiments/communication_bert').rglob('*.py'):
        ast.parse(path.read_text(encoding='utf-8'),filename=str(path))
    report=dict(status='PASS' if all(r['passed'] for r in results) else 'FAIL',checks=results,
                syntax='PASS',training_executed=False,final_evaluation_executed=False)
    write_json(evidence/'verification-summary.json',report)
    if report['status']!='PASS':
        raise SystemExit(1)


if __name__=='__main__':
    main()
