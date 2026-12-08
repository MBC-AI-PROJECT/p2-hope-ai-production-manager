"""Focused STEP04 evidence; original STEP03 results remain separate."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent

class Result(unittest.TextTestResult):
    records = None
    chain = None
    def startTestRun(self):
        self.records = []
    def record(self, test, verdict, observed):
        name = test.id()
        self.records.append({'test_id': name, 'input': 'Synthetic fixtures and explicit fault mutations in named test',
            'preconditions': 'Existing common Python; isolated workers; Mock transport; no live services',
            'procedure': name, 'expected': test._testMethodName.removeprefix('test_').replace('_', ' '),
            'observed': observed, 'verdict': verdict, 'evidence': 'test-run.txt#' + name,
            'category': 'affected_STEP03' if '.test_safety.' in name else 'new_STEP04'})
        if hasattr(test, 'evidence'): self.chain = test.evidence
    def addSuccess(self, test):
        super().addSuccess(test)
        self.record(test, 'PASS', 'All assertions completed')
    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.record(test, 'FAIL', self._exc_info_to_string(err, test))
    def addError(self, test, err):
        super().addError(test, err)
        self.record(test, 'FAIL', self._exc_info_to_string(err, test))

def main():
    names = ['integration.tests.' + n for n in ('test_sprint_host', 'test_extended_native', 'test_backend_step04')]
    names += ['integration.tests.test_safety.SafetyTests.' + n for n in (
        'test_worker_timeout_terminates_and_marks_unknown', 'test_cancel_terminates_worker', 'test_closed_registry_and_env')]
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    out = ROOT.parents[1] / 'docs/multi-agent-integration/evidence' / datetime.now(timezone.utc).strftime('step04-qa-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True, exist_ok=False)
    with (out / 'test-run.txt').open('w', encoding='utf-8') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(suite)
    report = {'scope': 'STEP04 focused synthetic QA; no live Backend or full independent QA',
        'python': sys.version.split()[0], 'total': result.testsRun,
        'passed': sum(t['verdict'] == 'PASS' for t in result.records),
        'failed': len(result.errors) + len(result.failures), 'tests': result.records}
    (out / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    if result.chain: (out / 'chain-a-b.json').write_text(json.dumps(result.chain, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'SHA256.json').write_text(json.dumps({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()}, indent=2), encoding='utf-8')
    print(json.dumps({k: report[k] for k in ('total','passed','failed')}))
    print(out)
    return 0 if result.wasSuccessful() else 1

if __name__ == '__main__': raise SystemExit(main())
