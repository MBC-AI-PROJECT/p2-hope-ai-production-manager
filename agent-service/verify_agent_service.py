"""Full offline regression and ASGI demos, without inheriting credential variables."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parent


def main():
    # Read only these OS launch variables; no credential value or .env is accessed.
    environment = {name: os.environ[name] for name in (
        'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'PATH', 'PATHEXT', 'COMSPEC',
        'USERPROFILE', 'LOCALAPPDATA', 'APPDATA') if name in os.environ}
    environment.update(PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
    stamp = datetime.now(timezone(timedelta(hours=9))).strftime('%Y%m%dT%H%M%S%f%z')
    destination = ROOT / 'evidence' / ('agent-service-offline-' + stamp)
    destination.mkdir(parents=True, exist_ok=False)
    commands = [
        ('full-regression', ['-B', 'verify_openai.py']),
        ('normal-service', ['-B', 'agent_service_demo.py', '--scenario', 'normal_inquiry']),
        ('missing-service', ['-B', 'agent_service_demo.py', '--scenario', 'missing_shoot_date']),
    ]
    records = []
    for name, args in commands:
        result = subprocess.run([sys.executable, *args], cwd=ROOT, env=environment,
                                capture_output=True, encoding='utf-8', errors='replace', timeout=180)
        (destination / (name + '.txt')).write_text(result.stdout + result.stderr, encoding='utf-8')
        parsed, passed = None, result.returncode == 0 and not result.stderr
        try:
            parsed = json.loads(result.stdout)
            if name == 'full-regression':
                passed = passed and all(record['status'] == 'PASS' for record in parsed['records'])
            else:
                passed = passed and parsed['status'] == 'PASS' and not any(
                    parsed[field] for field in ('llm_called', 'backend_called', 'writes_performed'))
        except (ValueError, KeyError, TypeError):
            passed = False
        records.append({'case': name, 'command': ['.venv/Scripts/python.exe', *args],
                        'exit_code': result.returncode, 'status': 'PASS' if passed else 'FAIL',
                        'nested_evidence': parsed.get('evidence') if isinstance(parsed, dict) else None})
    count, unit_log = None, None
    if records[0]['nested_evidence']:
        report = json.loads((ROOT / records[0]['nested_evidence'] / 'report.json').read_text(encoding='utf-8'))
        original = next(record for record in report['records'] if record['case'] == 'regression')
        if original['nested_evidence']:
            unit_path = ROOT / original['nested_evidence'] / 'unittest.txt'
            text = unit_path.read_text(encoding='utf-8')
            match = re.search(r'Ran (\d+) tests in ([\d.]+)s', text)
            if match:
                count = int(match[1])
            unit_log = str(unit_path.relative_to(ROOT))
    report = {'scope': 'OFFLINE FULL REGRESSION / MOCK HTTP / FAKE MODEL / ASGI',
              'command': '.venv/Scripts/python.exe -B verify_agent_service.py',
              'records': records, 'unit_tests_run': count, 'unit_test_log': unit_log,
              'llm_called': False, 'backend_called': False, 'writes_performed': False,
              'credential_environment_inherited': False, 'contract_status': 'REVIEW_REQUIRED'}
    (destination / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({**report, 'evidence': str(destination.relative_to(ROOT))}, ensure_ascii=True, indent=2))
    return 0 if all(record['status'] == 'PASS' for record in records) and count else 1


if __name__ == '__main__':
    raise SystemExit(main())
