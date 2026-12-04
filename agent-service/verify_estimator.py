"""Run the complete local offline suite and six demos, preserving fresh evidence."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import time
import unittest
import argparse

from estimator.demo import run_demo

ROOT = Path(__file__).resolve().parent


class RecordedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.records.append({'test': test.id(), 'verdict': 'PASS'})

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.records.append({'test': test.id(), 'verdict': 'FAIL'})

    def addError(self, test, err):
        super().addError(test, err)
        self.records.append({'test': test.id(), 'verdict': 'FAIL', 'kind': 'error'})

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.records.append({'test': test.id(), 'verdict': 'NOT_TESTED', 'reason': reason})

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.records.append({'test': subtest.id(), 'verdict': 'FAIL', 'kind': 'subtest'})


REFERENCE_TEST = 'test_estimator.EstimatorTests.test_reference_manifest_integrity'


def select_suite(suite, scope):
    selected = unittest.TestSuite()
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            selected.addTests(select_suite(test, scope))
        elif scope == 'full' or ((test.id() == REFERENCE_TEST) == (scope == 'references')):
            selected.addTest(test)
    return selected


def main():
    parser = argparse.ArgumentParser(description='Explicit product / reference / full offline verification')
    parser.add_argument('--scope', choices=['product', 'references', 'full'], default='full')
    args = parser.parse_args()
    started = datetime.now(timezone(timedelta(hours=9)))
    output = ROOT / 'evidence' / ('estimator-' + started.strftime('%Y%m%dT%H%M%S%f+0900'))
    output.mkdir(parents=True, exist_ok=False)
    stream = io.StringIO()
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'))
    suite = select_suite(suite, args.scope)
    clock = time.perf_counter()
    result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=RecordedResult).run(suite)
    elapsed = time.perf_counter() - clock
    (output/'unittest.txt').write_text(stream.getvalue(),encoding='utf-8')
    demo = run_demo() if args.scope != 'references' else {'verdict': 'NOT_TESTED', 'scenarios': []}
    (output/'demo.json').write_text(json.dumps(demo, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    # Include all consumed inputs and the tests/runner, not just product Python/JSON.
    inputs = sorted(p for p in (ROOT/'estimator').rglob('*')
                    if p.is_file() and '__pycache__' not in p.parts)
    inputs += sorted((ROOT/'tests').glob('test_estimator*.py'))
    inputs += [Path(__file__).resolve(), ROOT/'requirements-estimator.txt', ROOT/'supply_estimator_references.py']
    report = dict(started_at_kst=started.isoformat(), mode='MOCK / SYNTHETIC',
                  command='python agent-service/verify_estimator.py --scope ' + args.scope, python=sys.version,
                  scope=args.scope,
                  reference_integrity='NOT_TESTED' if args.scope == 'product' else ('PASS' if result.wasSuccessful() else 'FAIL'),
                  head=subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT).decode().strip(),
                  collected=result.testsRun, passed=sum(r['verdict']=='PASS' for r in result.records),
                  failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped),
                  elapsed_seconds=round(elapsed,6), tests=result.records, demo_verdict=demo['verdict'],
                  not_tested=['live LLM','live Backend HTTP/DB/calculations','RAG ingestion',
                              'Producer runtime integration','Frontend integration','team reproduction'],
                  input_sha256={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in inputs})
    report['verdict'] = 'PASS' if result.wasSuccessful() and (demo['verdict']=='PASS' or args.scope == 'references') else 'FAIL'
    (output/'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k:report[k] for k in ['verdict','collected','passed','failures','errors','skipped','elapsed_seconds','demo_verdict']},ensure_ascii=False))
    print(str(output))
    return 0 if report['verdict']=='PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
