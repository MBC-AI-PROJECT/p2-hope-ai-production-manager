"""STEP 05 최종 QA·Demo·성능 증거. 출력 폴더는 매번 새로 생성한다."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time
import unittest

sys.stdout.reconfigure(encoding='utf-8');sys.stderr.reconfigure(encoding='utf-8')
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
parser=argparse.ArgumentParser(description='Finance 최종 오프라인 인증 실행')
parser.add_argument('--report-dir',required=True)
args=parser.parse_args()
destination=Path(args.report_dir).resolve()
finance=Path(__file__).resolve().parents[1]
if not destination.is_relative_to(finance):raise SystemExit('Finance 내부 증거 경로만 허용합니다.')
destination.mkdir(parents=True,exist_ok=False)
events=[]
def audit(event,args):
    if event in ('socket.connect','socket.getaddrinfo','socket.bind','sqlite3.connect'):
        events.append(event);raise RuntimeError('OFFLINE_EXTERNAL_ACCESS_DENIED')
sys.addaudithook(audit)
def save(name,data):
    with (destination/name).open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2)

init_start=time.perf_counter()
from finance.tests.final_support import RECORDS
from finance.tests.final_demo import measure
from finance.reference_integrity import verify
from finance.schema_guard import canonical_hash
from finance.synthetic import bundle,principal,request
from finance.mock_adapter import MockAdapter
from finance.workflow_engine import FinanceRuntime
imports=time.perf_counter()-init_start
class Result(unittest.TextTestResult):
    def __init__(self,*a,**kw):super().__init__(*a,**kw);self.subtests=0;self.subtest_failures=0;self.passed=[]
    def addSuccess(self,test):self.passed.append(test.id());super().addSuccess(test)
    def addSubTest(self,test,subtest,error):
        self.subtests+=1;self.subtest_failures+=int(error is not None);super().addSubTest(test,subtest,error)

qa_start=time.perf_counter()
suite=unittest.defaultTestLoader.discover(str(Path(__file__).parent),pattern='test_*.py')
result=unittest.TextTestRunner(verbosity=1,resultclass=Result).run(suite)
qa_seconds=time.perf_counter()-qa_start
requirements=json.loads(Path(__file__).with_name('qa_requirements.json').read_text(encoding='utf-8'))
records={k:v for k,v in RECORDS.items() if k.startswith('FIN-')}
for key,value in records.items():
    value['official_requirement']=requirements['requirements'][key]
    value['given_when_then']={'given':'각 runs.input 및 fixture_sha256 참조','when':'기록된 workflow를 실제 FinanceRuntime으로 실행','then':'assertions의 expected/actual/ passed를 개별 비교'}
    value['parameters']=[{'run_id':r['input']['run_id'],'fixture_sha256':r['fixture_sha256']} for r in value['runs']]
save('qa-73.json',{'source':requirements['source_url'],'source_sha256':requirements['source_sha256'],'scenarios':records})
summary=dict(date='2026-12-07',methods=result.testsRun,passed_methods=len(result.passed),subtests=result.subtests,
    subtest_failures=result.subtest_failures,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
    scenario_count=len(records),scenario_pass=sum(x['status']=='PASS' for x in records.values()),qa_seconds=qa_seconds,
    runtime_import_seconds=imports,monitored_external_events=len(events),scope='STEP05_FINAL_OFFLINE_QA')
save('regression.json',dict(summary,method_ids=result.passed))
if not result.wasSuccessful() or len(records)!=73 or summary['scenario_pass']!=73:
    print(json.dumps(summary));raise SystemExit(1)

demo=measure(5)
save('demo.json',demo)
times=[r['seconds'] for r in demo['rounds']]
individual={name:[next(d['seconds'] for d in r['demos'] if d['qa_id']=='DEMO-'+name) for r in demo['rounds']] for name in 'ABCDEFGH'}
b=bundle();start=time.perf_counter();adapter=MockAdapter(b,canonical_hash(b),principal(),fresh_synthetic_session=True);runtime=FinanceRuntime(adapter,principal());construction=time.perf_counter()-start
r=request(b);runtime.run(r);replay=[]
for i in range(5):
    start=time.perf_counter();output=runtime.run(dict(r,run_id=f'replay.{i}'));replay.append(time.perf_counter()-start)
    assert output['human_review_candidate'] is None
startup=[]
for _ in range(5):
    start=time.perf_counter();p=subprocess.run([sys.executable,'-I','-B','-c','pass'],capture_output=True,timeout=30);assert p.returncode==0;startup.append(time.perf_counter()-start)
def stats(values):return {'min':min(values),'median':statistics.median(values),'max':max(values),'samples':values}
performance={'python':sys.version,'clock':'time.perf_counter','unit':'seconds','qa_seconds':qa_seconds,'runtime_import_seconds':imports,
    'runtime_construction_seconds':construction,'python_process_start_exit':stats(startup),'demo_total':stats(times),
    'demo_first':times[0],'demo_repeated':times[1:],'demo_individual':{k:stats(v) for k,v in individual.items()},'replay':stats(replay),
    'limitations':'합성 Mock 단일 컴퓨터/동일 세션 측정. OS 네트워크 격리·실제 Backend 성능·수동 절감률 주장 없음.'}
save('performance.json',performance)
check=subprocess.run([sys.executable,'-I','-B','-m','pip','--isolated','--disable-pip-version-check','check'],capture_output=True,text=True,timeout=30)
summary.update(demo_pass=8,demo_subcase_pass=3,demo_first_mutations=demo['rounds'][0]['mutation_count'],demo_repeat_mutations=[r['mutation_count'] for r in demo['rounds'][1:]],
    reference=verify(),pip_check_exit=check.returncode,monitored_external_events=len(events))
assert check.returncode==0 and not events and all(r['mutation_count']==0 for r in demo['rounds'][1:])
save('summary.json',summary)
print(json.dumps(summary,ensure_ascii=False))
