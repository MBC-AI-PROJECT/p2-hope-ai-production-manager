"""Run only STEP03 focused tests once, with unique evidence and no QA inflation."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent
CATALOG = json.loads((ROOT / 'qa_catalog.json').read_text(encoding='utf-8'))


class EvidenceResult(unittest.TextTestResult):
    def __init__(self, *args):
        super().__init__(*args)
        self.records = []
        self.chain = None

    def record(self, test, verdict, observed):
        metadata = CATALOG.get(test._testMethodName, {'test_id': test.id()})
        self.records.append({**metadata, 'procedure': test.id(), 'verdict': verdict,
                             'observed': observed, 'evidence': 'test-run.txt#' + test.id()})
        if hasattr(test, 'evidence'):
            self.chain = test.evidence

    def addSuccess(self, test):
        super().addSuccess(test)
        self.record(test, 'PASS', 'All named assertions completed successfully: ' + CATALOG.get(test._testMethodName, {}).get('expected', test.id()))

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.record(test, 'FAIL', self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err)
        self.record(test, 'FAIL', self._exc_info_to_string(err, test))


def main():
    destination = ROOT.parents[1] / 'docs/multi-agent-integration/evidence' / datetime.now(timezone.utc).strftime('step03-qa-%Y%m%dT%H%M%S%fZ')
    destination.mkdir(parents=True, exist_ok=False)
    discovered = unittest.defaultTestLoader.discover(str(ROOT / 'tests'), pattern='test_*.py')
    def original_tests(items):
        for item in items:
            if isinstance(item, unittest.TestSuite):
                yield from original_tests(item)
            elif item._testMethodName in CATALOG:
                yield item
    suite = unittest.TestSuite(original_tests(discovered))
    with (destination / 'test-run.txt').open('w', encoding='utf-8') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=EvidenceResult).run(suite)
    if result.chain is not None:
        (destination / 'chain-a.json').write_text(json.dumps(result.chain, ensure_ascii=False, indent=2), encoding='utf-8')
    report = {'scope': 'STEP03 focused synthetic integration only; not full INT/AUD or product QA',
              'python': sys.version.split()[0], 'total_unique_tests': result.testsRun,
              'passed': sum(r['verdict'] == 'PASS' for r in result.records),
              'failed': len(result.failures) + len(result.errors), 'tests': result.records}
    (destination / 'results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in destination.iterdir() if p.is_file()}
    (destination / 'SHA256.json').write_text(json.dumps(hashes, indent=2), encoding='utf-8')
    print(json.dumps({'total': result.testsRun, 'passed': report['passed'], 'failed': report['failed'],
                      'evidence': destination.relative_to(ROOT.parents[1]).as_posix()}))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
