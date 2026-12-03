"""Run only the new Producer offline suite and persist observable evidence."""
from copy import deepcopy
from datetime import datetime, timezone, timedelta
import hashlib
import io
import json
from pathlib import Path
import socket
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

from communication_agent import read_json
from producer_plan_mapper import PlanMapper
from producer_plan_offline import OfflinePlanSession, native_exchange

ROOT = Path(__file__).resolve().parent
KST = timezone(timedelta(hours=9))
BACKEND = '1eb00177a11a8fde22b75410d0d1b9bd20926a42'
COMMON = '1b6b6a7a78b708c55d0826d1711cca659c908c93'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT.parent)


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


class RecordedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.records.append(dict(test=test.id(), status='PASS'))

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.records.append(dict(test=test.id(), status='FAIL'))

    def addError(self, test, err):
        super().addError(test, err)
        self.records.append(dict(test=test.id(), status='FAIL', kind='error'))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.records.append(dict(test=test.id(), status='SKIP', reason=reason))


def main():
    started = datetime.now(KST)
    timer = time.perf_counter()
    destination = ROOT / 'evidence' / ('producer-plan-' + started.strftime('%Y%m%dT%H%M%S%f%z'))
    destination.mkdir(parents=True, exist_ok=False)
    report = dict(started_at=started.isoformat(), command=[sys.executable, '-B', 'verify_producer_plan.py'],
                  mode='OFFLINE_ONLY', root=str(ROOT.parent), branch=git('branch', '--show-current').decode().strip(),
                  head=git('rev-parse', 'HEAD').decode().strip(), common_commit=COMMON, backend_commit=BACKEND,
                  group_a=[], group_b=None, references={}, status='FAIL', exit_code=1,
                  drive_status='NOT_SAVED', live_backend='NOT_TESTED', live_llm='NOT_TESTED',
                  db='NOT_TESTED', rag_b12='NOT_TESTED', live_producer_generation='NOT_TESTED',
                  human_review_integration='NOT_TESTED', live_b29_b14='NOT_TESTED')
    try:
        refs = ROOT / 'producer_references'
        for filename, original in (
            ('preview-expected.json', 'tests/producer-v0.1-preview-expected.json'),
            ('plan-expected.json', 'docs/production-plan-expected.json'),
            ('openapi-v0.8-candidate.json', 'docs/openapi-v0.8-candidate.json')):
            raw = (refs / filename).read_bytes()
            pinned = git('show', BACKEND + ':' + original)
            equal = json.loads(raw) == json.loads(pinned)
            report['references'][filename] = dict(sha256=hashlib.sha256(raw).hexdigest(),
                pinned_sha256=hashlib.sha256(pinned).hexdigest(), structural_match=equal,
                byte_match=raw == pinned, pinned_path=original)
            assert equal, 'Official Drive and pinned Backend contract differ: ' + filename
        original_bytes = (refs / 'producer-original.json').read_bytes()
        original = json.loads(original_bytes)
        preview = read_json(refs / 'preview-expected.json')
        digest = hashlib.sha256(original_bytes).hexdigest()
        assert digest == preview['upstream_sha256']
        report['references']['producer-original.json'] = dict(sha256=digest, upstream_match=True)
        report['reused_modules'] = {}
        for name in ('communication_agent.py', 'agent_runtime.py', 'model_adapter.py'):
            data = (ROOT / name).read_bytes()
            assert data == git('show', COMMON + ':agent-service/' + name)
            report['reused_modules'][name] = dict(sha256=hashlib.sha256(data).hexdigest(), byte_match=True)
        mapper = PlanMapper()
        report['openapi_info_version'] = mapper.api['info']['version']
        # No network is needed. A future accidental socket call fails the run.
        with patch.object(socket.socket, 'connect', side_effect=AssertionError('NETWORK_FORBIDDEN')) as network:
            suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'), pattern='test_producer_plan_mapping.py')
            stream = io.StringIO()
            result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=RecordedResult).run(suite)
            (destination / 'unittest.txt').write_text(stream.getvalue(), encoding='utf-8')
            report['tests'] = dict(total=result.testsRun, passed=sum(r['status'] == 'PASS' for r in result.records),
                failed=len(result.failures), errors=len(result.errors), skipped=len(result.skipped), records=result.records)
            assert result.wasSuccessful(), 'New Producer tests failed; see unittest.txt'
            for scenario in original['scenarios']:
                input_data = scenario['input']
                request = mapper.map_native(producer_input=input_data, producer_output=scenario['expected_output'],
                    project_id=input_data['project']['project_id'], project_revision=input_data['project']['revision'],
                    expected_plan_version=0, source_registry=input_data['source_registry'],
                    snapshot_id=input_data['context']['snapshot_id'])
                expected = next(c for c in preview['cases'] if c['case_id'] == scenario['case_id'])
                assert request == expected['request']
                observation = native_exchange(mapper, input_data['project']['project_id'], request)
                assert observation['disposition'] == expected['expected_disposition']
                assert observation['forbidden_calls'] == dict(B29=0, B14=0, human_review=0)
                case = dict(case_id=scenario['case_id'], producer_decision=scenario['expected_output']['decision'],
                            schema='PASS', expected_request_match=True, status='PASS', **observation)
                write(destination / (scenario['case_id'] + '.json'), dict(request=request, **case))
                report['group_a'].append({k: case[k] for k in ('case_id', 'producer_decision', 'schema',
                    'expected_request_match', 'status', 'disposition', 'forbidden_calls')})
            f = read_json(refs / 'plan-expected.json')
            pid = f['detail']['data']['project_id']
            with OfflinePlanSession(mapper, pid, f['save']['response'], f['detail']) as session:
                saved = session.save(f['save']['request'])
                detail = session.detail(saved['data']['plan_version_id'])
                candidate = mapper.transition_candidate(project_id=pid, project_revision=1,
                    latest_plan_version_id=saved['data']['plan_version_id'], save_request=f['save']['request'],
                    save_response=saved, detail_response=detail, review_response=f['review']['response'],
                    reason='Synthetic review verified')
                assert candidate == f['transition_request']
                report['group_b'] = dict(status='PASS', candidate=candidate, expected_request_match=True,
                    saved=saved, external_review=f['review']['response'], detail=detail,
                    selected_option=detail['data']['review']['selected_option_id'], calls=deepcopy(session.calls),
                    forbidden_calls=session.forbidden_counts(),
                    latest_state_origin='explicit synthetic host observation; live latest-plan lookup NOT_TESTED')
            report['socket_connect_attempts'] = network.call_count
            assert network.call_count == 0
        report.update(status='PASS', exit_code=0)
    except Exception as exc:
        # No raw service errors or credentials are emitted.
        report['failure'] = dict(type=type(exc).__name__, message=str(exc) if isinstance(exc, AssertionError) else 'Verification stopped')
    report['elapsed_seconds'] = round(time.perf_counter() - timer, 6)
    report['finished_at'] = datetime.now(KST).isoformat()
    report['source_hashes'] = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in [ROOT / 'producer_plan_mapper.py', ROOT / 'producer_plan_offline.py',
                                       ROOT / 'verify_producer_plan.py', ROOT / 'tests/test_producer_plan_mapping.py']}
    write(destination / 'report.json', report)
    print(json.dumps(dict(status=report['status'], tests=report.get('tests', {}).get('total'),
        elapsed_seconds=report['elapsed_seconds'], exit_code=report['exit_code'], report=str(destination / 'report.json')), ensure_ascii=True))
    return report['exit_code']


if __name__ == '__main__':
    sys.exit(main())
