"""Method/Subtest 분리 집계, socket 계측 및 거부."""
import json
from pathlib import Path
import sys
import time
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
events=[]
def audit(event,args):
    if event in ('socket.connect','socket.getaddrinfo','socket.bind'):
        events.append(event)
        raise RuntimeError('NETWORK_DENIED')
sys.addaudithook(audit)
class Result(unittest.TextTestResult):
    subtests=0
    subtest_failures=0
    passed_methods=[]
    def addSuccess(self,test):
        self.passed_methods.append(test.id())
        super().addSuccess(test)
    def addSubTest(self,test,subtest,err):
        self.subtests+=1;self.subtest_failures+=int(err is not None)
        super().addSubTest(test,subtest,err)
start=time.perf_counter()
suite=unittest.defaultTestLoader.discover(str(Path(__file__).parent),pattern='test_*.py')
result=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)
summary=dict(methods=result.testsRun,subtests=result.subtests,subtest_failures=result.subtest_failures,
    failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),monitored_socket_events=len(events),
    seconds=round(time.perf_counter()-start,3),scope='DEVELOPMENT_REGRESSION_NOT_STEP05_CERTIFICATION')
if len(sys.argv)==3 and sys.argv[1]=='--report':
    with Path(sys.argv[2]).open('x',encoding='utf-8') as handle:
        json.dump(dict(summary,passed_methods=result.passed_methods),handle,ensure_ascii=True,indent=2)
print(json.dumps(summary))
raise SystemExit(0 if result.wasSuccessful() and not events else 1)
