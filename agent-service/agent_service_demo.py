"""Offline G01/G02/G03 + Fake Model + Mock HTTP demo. No sockets or real writes."""
import argparse
import asyncio
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import httpx2

from agent_http import AgentASGIApp, TokenAuthenticator
from agent_runtime import Principal
from agent_service import AgentService
from backend_adapter import BackendAdapter
from communication_agent import load_package, validate
from mock_backend import MockBackend


ROOT = Path(__file__).resolve().parent


async def run_demo(scenario):
    mock = MockBackend(scenario=scenario)
    backend = BackendAdapter(base_url='https://backend.example.invalid',
        read_token='offline-read-placeholder', write_token='offline-write-placeholder',
        project_ids={mock.project_id}, transport=mock.transport, allow_writes=True)
    principal = Principal('demo-operator', frozenset({mock.project_id}), frozenset({'read', 'run', 'write'}))
    service = AgentService(backend, enable_mock_writes=True)
    app = AgentASGIApp(service, TokenAuthenticator({'offline-user-placeholder': principal}))
    request = {'project_id': mock.project_id, 'workflow': 'intake', 'mode': 'demo',
               'expected_project_revision': mock.project['revision']}
    headers = {'Authorization': 'Bearer offline-user-placeholder', 'Idempotency-Key': 'offline-demo-start'}
    try:
        async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), base_url='http://agent.invalid') as client:
            accepted = await client.post('/agent/v1/runs', json=request, headers=headers)
            if accepted.status_code != 202:
                raise RuntimeError('Offline G01 failed')
            g01 = accepted.json()
            replay = await client.post('/agent/v1/runs', json=request, headers=headers)
            run_id = g01['data']['run_id']
            queued = await client.get(g01['data']['poll_path'], headers=headers)
            await service.execute(run_id)
            completed = await client.get(g01['data']['poll_path'], headers=headers)
            g02 = completed.json()
            retry = await client.post(g01['data']['poll_path'] + '/retry',
                json={'failed_stage': g02['data']['stage'], 'expected_revision': g02['data']['revision']},
                headers={**headers, 'Idempotency-Key': 'offline-demo-review-retry'})
        schemas = load_package()['schemas']['agent_proposal']
        validate(g01, schemas, '#/$defs/RunAcceptedEnvelope')
        validate(g02, schemas, '#/$defs/RunSnapshotEnvelope')
        analysis = g02['data']['communication_result']['analysis_result']
        expected_missing = ['shoot_date'] if scenario == 'missing_shoot_date' else []
        checks = {
            'g01_queued': g01['data']['status'] == queued.json()['data']['status'] == 'queued',
            'g01_idempotent': replay.status_code == 202 and replay.json() == g01,
            'g02_schema_and_http': completed.status_code == 200,
            'review_stop_explicit': g02['data']['status'] == 'failed' and any(
                error['code'] == 'WORKFLOW_REVIEW_REQUIRED' for error in g02['data']['errors']),
            'missing_information_preserved': analysis['missing_fields'] == expected_missing,
            'draft_receipt_preserved': bool(g02['data']['communication_result'].get('draft_save_receipt')),
            'no_fake_approval': 'human_wait' not in g02['data'] and all(
                'approval_id' not in reference for reference in g02['data']['output_refs']),
            'review_is_not_retry_resume': retry.status_code == 409,
        }
        return {'scope': 'OFFLINE FAKE MODEL + MOCK HTTP BACKEND + ASGI TRANSPORT',
                'scenario': scenario, 'status': 'PASS' if all(checks.values()) else 'FAIL',
                'contract_status': 'REVIEW_REQUIRED', 'checks': checks,
                'llm_called': False, 'backend_called': False, 'writes_performed': False,
                'mock_storage_only': True, 'request': request, 'g01': g01,
                'g02_queued': queued.json(), 'g02': g02,
                'g03_review_rejected': {'http_status': retry.status_code, 'response': retry.json()},
                'diagnostics': await service.diagnostics(run_id, principal),
                'mock_http_calls': mock.calls}
    finally:
        await backend.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenario', choices=('normal_inquiry', 'missing_shoot_date'), default='normal_inquiry')
    args = parser.parse_args()
    result = asyncio.run(run_demo(args.scenario))
    stamp = datetime.now(timezone(timedelta(hours=9))).strftime('%Y%m%dT%H%M%S%f%z')
    destination = ROOT / 'evidence' / ('agent-service-demo-' + stamp)
    destination.mkdir(parents=True, exist_ok=False)
    (destination / 'report.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'scope': result['scope'], 'status': result['status'], 'checks': result['checks'],
                      'evidence': str(destination.relative_to(ROOT)), 'llm_called': False,
                      'backend_called': False, 'writes_performed': False}, ensure_ascii=True, indent=2))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
