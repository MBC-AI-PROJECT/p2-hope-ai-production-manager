"""SPRINT02 new/changed boundaries only; no socket or Backend process."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import unittest
from .run_sprint_qa import Result as PriorResult

class Result(PriorResult):
    def record(self, test, verdict, observed):
        super().record(test, verdict, observed)
        record = self.records[-1]
        record['category'] = 'SPRINT02_new'
        record['test_id'] = 'S02-T%02d' % len(self.records)
        record['mapping'] = ['AUD-T02','AUD-T05','AUD-T10'] if 'handoff' in test.id() else (
            ['AUD-T06'] if 'recovery' in test.id() else ['AUD-T01','AUD-T08','AUD-T10'])

def main():
    root=Path(__file__).resolve().parents[2]
    out=root/'docs/multi-agent-integration/evidence'/datetime.now(timezone.utc).strftime('sprint02-qa-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True,exist_ok=False)
    names=['integration.tests.'+name for name in ('test_backend_sprint02','test_business_handoff',
        'test_service_sprint02','test_business_workflow','test_recovery_sprint02')]
    suite=unittest.defaultTestLoader.loadTestsFromNames(names)
    with (out/'test-run.txt').open('w',encoding='utf-8') as stream:
        result=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=Result).run(suite)
    data={'scope':'SPRINT02 synthetic HTTP/ASGI/mapping/recovery only', 'python':sys.version.split()[0],
        'total':result.testsRun,'passed':sum(t['verdict']=='PASS' for t in result.records),
        'failed':len(result.failures)+len(result.errors),'tests':result.records,
        'actual_backend_connection':'NOT_TESTED','actual_business_writes':0,'actual_server_starts':0,
        'actual_llm_calls':0,'previous_step03':28,'previous_step04':22,'previous_tests_rerun_here':False}
    (out/'results.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    if result.chain:
        (out/'business-boundary.json').write_text(json.dumps(result.chain,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'SHA256.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()},indent=2),encoding='utf-8')
    print(json.dumps({k:data[k] for k in ('total','passed','failed')}));print(out)
    return 0 if result.wasSuccessful() else 1

if __name__=='__main__':raise SystemExit(main())
