"""Day 04 evidence recorder; invokes the unchanged offline Producer verifier once."""
import hashlib, importlib.metadata, importlib, json, os, pathlib, subprocess, sys, time
from datetime import datetime, timezone, timedelta

here=pathlib.Path(__file__).resolve().parent
service=here.parents[1]
root=service.parent
def write(name, obj):
    (here/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
before=json.loads((here/'before-hashes.json').read_text(encoding='utf-8'))
env={k:v for k,v in os.environ.items() if k in ('SYSTEMROOT','WINDIR','COMSPEC','PATH','TEMP','TMP','LOCALAPPDATA','USERPROFILE','PATHEXT')}
env.update(PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
packages={d.metadata['Name']:d.version for d in importlib.metadata.distributions()}
modules={n:str(importlib.import_module(n).__file__) for n in ('jsonschema','referencing','httpx2')}
environment=dict(executable=sys.executable,version=sys.version,prefix=sys.prefix,base_prefix=sys.base_prefix,
                 sys_path=sys.path,packages=packages,module_paths=modules,
                 pyvenv_cfg=(service/'.venv/pyvenv.cfg').read_text(),external_downloads=False)
assert pathlib.Path(sys.prefix).resolve()==(service/'.venv').resolve()
assert all(pathlib.Path(p).is_relative_to(pathlib.Path(sys.prefix)) for p in modules.values())
assert not any('p2-hope-ai-production-manager' in p for p in sys.path)
write('environment.json',environment)
check=subprocess.run([sys.executable,'-B','-m','pip','--isolated','check'],cwd=service,env=env,capture_output=True,text=True,encoding='utf-8')
(here/'pip-check.txt').write_text(check.stdout+check.stderr,encoding='utf-8')
assert check.returncode==0
old=set((service/'evidence').glob('producer-plan-*/report.json'))
command=[sys.executable,'-B','verify_producer_plan.py']
started=datetime.now(timezone(timedelta(hours=9))).isoformat()
t=time.perf_counter()
p=subprocess.run(command,cwd=service,env=env,capture_output=True,text=True,encoding='utf-8')
elapsed=time.perf_counter()-t
(here/'execution.txt').write_text(p.stdout+p.stderr,encoding='utf-8')
new=set((service/'evidence').glob('producer-plan-*/report.json'))-old
changed=[name for name,h in before.items() if hashlib.sha256((root/name).read_bytes()).hexdigest()!=h]
result=dict(started_at=started,command=command,cwd=str(service),elapsed_seconds=elapsed,exit_code=p.returncode,
            report_paths=[str(x) for x in new],preserved_files=len(before),changed_files=changed,
            independent_environment=True,pip_check_exit_code=check.returncode,
            historical_communication_211='NOT_RERUN',live_services='NOT_TESTED',git_writes=False)
if len(new)==1:
    report=json.loads(next(iter(new)).read_text(encoding='utf-8'))
    result['verifier_status']=report['status']
    result['tests']=report.get('tests')
    result['verifier_elapsed_seconds']=report.get('elapsed_seconds')
result['status']='PASS' if p.returncode==0 and not changed and len(new)==1 else 'FAIL'
write('report.json',result)
print(json.dumps({k:v for k,v in result.items() if k!='tests'},indent=2))
sys.exit(0 if result['status']=='PASS' else 1)
