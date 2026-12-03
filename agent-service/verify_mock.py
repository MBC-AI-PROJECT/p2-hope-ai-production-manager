"""Run unit tests and actual CLI cases, saving local evidence (no external calls)."""
from datetime import datetime, timezone, timedelta
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main():
    stamp = datetime.now(timezone(timedelta(hours=9))).strftime('%Y%m%dT%H%M%S%z')
    destination = ROOT / 'evidence' / stamp
    destination.mkdir(parents=True, exist_ok=False)
    records = []
    cases = [
        ('normal', 'normal_inquiry', 'normal.json', 0, None),
        ('missing', 'missing_shoot_date', 'missing-shoot-date.json', 0, None),
        ('invalid', 'normal_inquiry', 'invalid.json', 1, 'INVALID_INPUT'),
        ('not-found', 'normal_inquiry', 'not-found.json', 1, 'NOT_FOUND'),
        ('missing-input', 'normal_inquiry', 'does-not-exist.json', 1, 'INVALID_INPUT'),
        ('future-rejected', 'approval_waiting_future', 'normal.json', 1, 'INVALID_INPUT'),
    ]
    for name, scenario, request, expected_exit, error in cases:
        args = ['-B', 'communication_agent.py', '--mode', 'mock', '--scenario', scenario,
                '--request', 'examples/' + request]
        proc = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True,
                              encoding='utf-8', timeout=30)
        (destination / (name + '.json')).write_text(proc.stdout, encoding='utf-8')
        result = json.loads(proc.stdout)
        passed = proc.returncode == expected_exit and not proc.stderr
        if error:
            passed = passed and result.get('error', {}).get('code') == error and 'data' not in result
        else:
            analysis = result['data']['analysis_result']
            passed = passed and analysis['missing_fields'] == ([] if name == 'normal' else ['shoot_date'])
            passed = passed and result['data']['run'] is None
        passed = passed and result['execution']['llm_called'] is False
        passed = passed and result['execution']['backend_called'] is False
        records.append({'case': name, 'command': ['.venv/Scripts/python.exe', *args],
                        'exit_code': proc.returncode, 'expected_exit_code': expected_exit,
                        'status': 'PASS' if passed else 'FAIL'})
    args = ['-B', '-m', 'unittest', 'discover', '-s', 'tests', '-v']
    proc = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True,
                          encoding='utf-8', errors='replace', timeout=60)
    (destination / 'unittest.txt').write_text(proc.stdout + proc.stderr, encoding='utf-8')
    records.append({'case': 'unit-tests', 'command': ['.venv/Scripts/python.exe', *args],
                    'exit_code': proc.returncode, 'status': 'PASS' if proc.returncode == 0 else 'FAIL'})
    inputs = list((ROOT.parent / 'docs' / 'communication-agent').glob('*v0.2.*'))
    report = {'scope': 'local fixture playback; no Backend/LLM/DB calls',
              'python': sys.version, 'virtual_environment': sys.prefix != sys.base_prefix,
              'jsonschema': version('jsonschema'), 'records': records,
              'source_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}}
    (destination / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'evidence': str(destination.relative_to(ROOT)), 'records': records}, ensure_ascii=True, indent=2))
    return 0 if all(r['status'] == 'PASS' for r in records) else 1


if __name__ == '__main__':
    raise SystemExit(main())
