"""Offline OpenAI evidence. Does not pass live approval or invoke any model API."""
from datetime import datetime, timezone, timedelta
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main():
    stamp = datetime.now(timezone(timedelta(hours=9))).strftime('%Y%m%dT%H%M%S%f%z')
    destination = ROOT / 'evidence' / ('phase03-openai-offline-' + stamp)
    destination.mkdir(parents=True, exist_ok=False)
    cases = [
        ('regression', ['-B', 'verify_mock.py'], 0),
        ('fake-harness', ['-B', 'verify_harness.py'], 0),
        ('prepare', ['-B', 'openai_experiment.py', '--mode', 'prepare'], 0),
        ('live-unapproved', ['-B', 'openai_experiment.py', '--mode', 'live'], 1),
        ('dependencies', ['-m', 'pip', 'check'], 0),
    ]
    records = []
    for name, args, expected_exit in cases:
        result = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True,
                                encoding='utf-8', errors='replace', timeout=90,
                                env=dict(os.environ, PYTHONUTF8='1'))
        (destination / (name + '.txt')).write_text(result.stdout + result.stderr, encoding='utf-8')
        passed = result.returncode == expected_exit and not result.stderr
        parsed = None
        if name != 'dependencies':
            try:
                parsed = json.loads(result.stdout)
                if name == 'live-unapproved':
                    passed = passed and parsed['error']['code'] == 'LIVE_NOT_APPROVED' and not parsed['execution']['llm_called']
                elif name == 'prepare':
                    passed = passed and not parsed['llm_called'] and parsed['live_status'] == 'NOT_TESTED'
            except (ValueError, KeyError, TypeError):
                passed = False
        records.append({'case': name, 'command': ['.venv/Scripts/python.exe', *args],
                        'exit_code': result.returncode, 'status': 'PASS' if passed else 'FAIL',
                        'nested_evidence': parsed.get('evidence') if isinstance(parsed, dict) else None})
    sources = list(ROOT.glob('*.py')) + list((ROOT / 'tests').glob('*.py')) + [
        ROOT / 'requirements.txt', ROOT / 'requirements-lock.txt', ROOT / 'prompts/communication_v0.1.md']
    originals = list((ROOT.parent / 'docs/communication-agent').glob('*v0.2.*'))
    report = {'scope': 'OFFLINE OPENAI SDK MOCK / FAKE HARNESS / FIXTURE REGRESSION; no live LLM requests',
              'command': '.venv/Scripts/python.exe -B verify_openai.py',
              'python': sys.version, 'openai': version('openai'), 'service_tier': 'default',
              'model_id': 'gpt-6.1-terra', 'local_budget_usd': .5,
              'records': records, 'llm_called': False, 'backend_called': False, 'writes_performed': False,
              'source_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
              'handover_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in originals}}
    (destination / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'evidence': str(destination.relative_to(ROOT)), 'records': records}, ensure_ascii=True, indent=2))
    return 0 if all(r['status'] == 'PASS' for r in records) else 1


if __name__ == '__main__':
    raise SystemExit(main())
