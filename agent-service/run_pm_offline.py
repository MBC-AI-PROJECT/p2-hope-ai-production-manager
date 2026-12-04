"""Run actual offline tests and record measured evidence in a new directory."""
import argparse
from contextlib import ExitStack
from datetime import datetime, timezone, timedelta
import hashlib
import io
import json
from pathlib import Path
import platform
import subprocess
import sys
import time
import unittest
from unittest.mock import patch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--communication-service', required=True, type=Path)
    parser.add_argument('--output', type=Path, default=Path('agent-service/pm_orchestrator/evidence'))
    args = parser.parse_args()
    sys.path.insert(0, str(args.communication_service.resolve()))
    from pm_orchestrator.scenarios import run_scenarios
    repo = Path(__file__).resolve().parents[1]
    head = subprocess.check_output(['git', '-c', 'safe.directory=' + str(repo), '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
    now = datetime.now(timezone(timedelta(hours=9), 'Asia/Seoul'))
    target = args.output / now.strftime('%Y%m%dT%H%M%S%f%z')
    target.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    stream = io.StringIO()
    io_attempts = []
    def forbidden(*unused_args, **unused_kwargs):
        io_attempts.append('EXTERNAL_IO_ATTEMPT')
        raise AssertionError('OFFLINE_IO_FORBIDDEN')
    with ExitStack() as stack:
        for name in ('socket.socket.connect', 'socket.socket.connect_ex', 'socket.create_connection',
                     'socket.getaddrinfo', 'subprocess.Popen', 'sqlite3.connect'):
            stack.enter_context(patch(name, side_effect=forbidden))
        groups = {}
        results = []
        for label, pattern in (('existing', 'test_pm_orchestrator.py'), ('regression', 'test_pm_regressions.py'),
                               ('final_state', 'test_pm_final_state.py')):
            suite = unittest.TestLoader().discover(str(Path(__file__).parent / 'tests'), pattern=pattern)
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
            results.append(result)
            groups[label] = {'tests': result.testsRun, 'failures': len(result.failures),
                             'errors': len(result.errors), 'success': result.wasSuccessful()}
        rows, logs = run_scenarios()
    report = {'evidence': 'ACTUAL_OFFLINE_EXECUTION', 'timestamp': now.isoformat(), 'git_head': head,
              'python': platform.python_version(), 'executable': sys.executable,
              'command': [sys.executable, '-B', *sys.argv], 'elapsed_seconds': time.perf_counter() - started,
              'tests': sum(r.testsRun for r in results), 'failures': sum(len(r.failures) for r in results),
              'errors': sum(len(r.errors) for r in results), 'test_groups': groups,
              'passed': sum(r.testsRun - len(r.failures) - len(r.errors) for r in results),
              'scenario_rows': rows, 'runs': logs,
              'network_guard': True, 'unexpected_io_attempts': len(io_attempts),
              'integration': 'NOT_TESTED', 'persistence': 'memory-only',
              'runtime_sha256': hashlib.sha256((args.communication_service / 'agent_runtime.py').read_bytes()).hexdigest()}
    (target / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    (target / 'tests.txt').write_text(stream.getvalue(), encoding='utf-8')
    print(stream.getvalue())
    print(json.dumps({'evidence_directory': str(target), 'tests': report['tests'], 'passed': report['passed'],
                      'failed': report['failures'] + report['errors'], 'scenario_rows': len(rows),
                      'all_scenarios_pass': all(r['pass'] for r in rows)}, ensure_ascii=True))
    return 0 if all(r.wasSuccessful() for r in results) and not io_attempts and all(r['pass'] for r in rows) else 1


if __name__ == '__main__':
    raise SystemExit(main())
