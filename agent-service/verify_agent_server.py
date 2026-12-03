"""Actual loopback HTTP smoke; no external network, model API, DB or .env reads.

Starts each Uvicorn instance on a pre-bound ephemeral 127.0.0.1 socket and
terminates it in finally. No persistent server, child process or thread remains.
"""
import asyncio
import contextlib
from datetime import datetime, timedelta, timezone
from importlib.metadata import version
import json
from pathlib import Path
import platform
import socket
import time

import httpx2
import uvicorn

from agent_server import create_app
from communication_agent import load_package, validate


ROOT = Path(__file__).resolve().parent
ORIGIN = 'http://localhost:5173'


def response_record(response):
    return {'http_status': response.status_code,
            'headers': {name: response.headers[name] for name in (
                'x-contract-status', 'access-control-allow-origin', 'access-control-allow-methods',
                'access-control-allow-headers', 'content-type') if name in response.headers},
            'response': response.json() if response.content else None}


async def _closed_port(port):
    try:
        reader, writer = await asyncio.wait_for(asyncio.open_connection('127.0.0.1', port), 0.5)
    except (OSError, asyncio.TimeoutError):
        return True
    writer.close()
    await writer.wait_closed()
    return False


async def smoke_case(scenario):
    start = time.perf_counter()
    app = create_app(scenario=scenario, allowed_origins=(ORIGIN,))
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(('127.0.0.1', 0))
    sock.setblocking(False)
    port = sock.getsockname()[1]
    base_url = f'http://127.0.0.1:{port}'
    config = uvicorn.Config(app, host='127.0.0.1', port=port, loop='asyncio', http='h11', ws='none',
                            lifespan='on', access_log=False, proxy_headers=False,
                            log_level='warning', timeout_graceful_shutdown=2)
    server = uvicorn.Server(config)
    task = asyncio.create_task(server.serve(sockets=[sock]), name='offline-agent-http-smoke')
    result = {'scenario': scenario, 'base_url': base_url, 'transport': 'actual loopback HTTP',
              'request': app.request, 'checks': {}, 'status': 'FAIL'}
    try:
        deadline = time.monotonic() + 5
        while not server.started:
            if task.done() or time.monotonic() > deadline:
                raise RuntimeError('Offline startup failed')
            await asyncio.sleep(0.01)
        headers = {'Authorization': 'Bearer offline-user-placeholder', 'Origin': ORIGIN}
        async with httpx2.AsyncClient(base_url=base_url, timeout=5, trust_env=False) as client:
            preflight = await client.options('/agent/v1/runs', headers={'Origin': ORIGIN,
                'Access-Control-Request-Method': 'POST',
                'Access-Control-Request-Headers': 'Authorization,Content-Type,Idempotency-Key'})
            unauth = await client.post('/agent/v1/runs', json=app.request)
            invalid = await client.post('/agent/v1/runs', json={'project_id': app.mock.project_id},
                headers={**headers, 'Idempotency-Key': 'smoke-invalid'})
            forbidden = await client.post('/agent/v1/runs', json={**app.request, 'project_id': 'OTHER-PROJECT'},
                headers={**headers, 'Idempotency-Key': 'smoke-cross-project'})
            origin_denied = await client.post('/agent/v1/runs', json=app.request,
                headers={**headers, 'Origin': 'http://untrusted.invalid', 'Idempotency-Key': 'smoke-origin'})
            request_headers = {**headers, 'Idempotency-Key': 'smoke-start'}
            accepted = await client.post('/agent/v1/runs', json=app.request, headers=request_headers)
            if accepted.status_code != 202:
                raise RuntimeError('Offline G01 failed')
            poll_path = accepted.json()['data']['poll_path']
            poll_count = 0
            deadline = time.monotonic() + 10
            while True:
                polled = await client.get(poll_path, headers=headers)
                poll_count += 1
                if polled.status_code != 200:
                    raise RuntimeError('Offline G02 failed')
                snapshot = polled.json()['data']
                if snapshot['status'] not in ('queued', 'running'):
                    break
                if time.monotonic() > deadline:
                    raise RuntimeError('Offline polling timeout')
                await asyncio.sleep(0.02)
            calls_before = len(app.mock.calls)
            replay = await client.post('/agent/v1/runs', json=app.request, headers=request_headers)
            await asyncio.wait_for(app.service.wait_idle(), 5)
            retry = await client.post(poll_path + '/retry', json={
                'failed_stage': snapshot['stage'], 'expected_revision': snapshot['revision']},
                headers={**headers, 'Idempotency-Key': 'smoke-review-retry'})
            result.update(g01=response_record(accepted), g02=response_record(polled),
                          g01_replay=response_record(replay), poll_count=poll_count,
                          errors={'unauthenticated': response_record(unauth), 'invalid_input': response_record(invalid),
                                  'project_forbidden': response_record(forbidden),
                                  'origin_forbidden': response_record(origin_denied),
                                  'review_retry': response_record(retry)}, cors_preflight=response_record(preflight))
        schema = load_package()['schemas']['agent_proposal']
        validate(accepted.json(), schema, '#/$defs/RunAcceptedEnvelope')
        validate(polled.json(), schema, '#/$defs/RunSnapshotEnvelope')
        analysis = snapshot['communication_result']['analysis_result']
        expected_missing = ['shoot_date'] if scenario == 'missing_shoot_date' else []
        diagnostics = await app.service.diagnostics(snapshot['run_id'], app.principal)
        result.update(diagnostics=diagnostics, mock_http_calls=app.mock.calls,
                      executed_runs=app.service.executed_count)
        result['checks'] = {
            'lifespan_started': server.started,
            'g01_http_202_and_schema': accepted.status_code == 202,
            'g02_http_200_and_schema': polled.status_code == 200,
            'g01_replay_exact': replay.status_code == 202 and replay.json() == accepted.json(),
            'single_execution': app.service.executed_count == 1 and len(app.mock.calls) == calls_before,
            'cors_exact_origin': preflight.status_code == 204 and
                preflight.headers.get('access-control-allow-origin') == ORIGIN and
                polled.headers.get('access-control-allow-origin') == ORIGIN,
            'cors_other_origin_denied': origin_denied.status_code == 403,
            'authentication_401': unauth.status_code == 401 and unauth.json()['error']['code'] == 'UNAUTHENTICATED',
            'invalid_input_422': invalid.status_code == 422 and invalid.json()['error']['code'] == 'INVALID_INPUT',
            'other_project_403': forbidden.status_code == 403 and forbidden.json()['error']['code'] == 'FORBIDDEN',
            'missing_information_preserved': analysis['missing_fields'] == expected_missing and
                (scenario != 'missing_shoot_date' or analysis['extracted_requirements']['shoot_date'] is None),
            'review_stop_not_full_workflow_success': snapshot['status'] == 'failed' and
                snapshot['errors'][0]['code'] == 'WORKFLOW_REVIEW_REQUIRED',
            'saved_draft_not_reposted_by_fe': bool(snapshot['communication_result']['draft_save_receipt']) and
                sum(call['method'] == 'POST' for call in app.mock.calls) == 1,
            'no_fake_approval': 'human_wait' not in snapshot and
                all('approval_id' not in reference for reference in snapshot['output_refs']),
            'g03_not_human_resume': retry.status_code == 409 and retry.json()['error']['code'] == 'RETRY_NOT_ALLOWED',
            'no_live_llm_backend_or_write': not any(diagnostics[name] for name in
                ('llm_called', 'backend_called', 'writes_performed')),
        }
    except Exception as error:
        result['failure_type'] = type(error).__name__
        # Exception strings/headers/environment are deliberately not captured.
    finally:
        server.should_exit = True
        try:
            await asyncio.wait_for(asyncio.shield(task), 5)
        except (Exception, asyncio.CancelledError):
            task.cancel()
            with contextlib.suppress(Exception, asyncio.CancelledError):
                await task
        await app.shutdown()
        sock.close()
        result['checks']['server_task_finished'] = task.done()
        result['checks']['worker_finished'] = app.service.worker is None or app.service.worker.done()
        result['checks']['port_closed'] = await _closed_port(port)
        result['checks']['lifespan_shutdown_closed_resources'] = app.service.closed
    result['elapsed_ms'] = round((time.perf_counter() - start) * 1000)
    result['status'] = 'PASS' if 'failure_type' not in result and all(result['checks'].values()) else 'FAIL'
    return result


async def run():
    cases = []
    for scenario in ('normal_inquiry', 'missing_shoot_date'):
        cases.append(await smoke_case(scenario))
    return {'scope': 'ACTUAL LOCALHOST AGENT HTTP + FAKE MODEL + MOCK HTTP BACKEND',
            'contract_status': 'REVIEW_REQUIRED', 'command': '.\\.venv\\Scripts\\python.exe -B verify_agent_server.py',
            'python': platform.python_version(), 'uvicorn': version('uvicorn'), 'httpx2': version('httpx2'),
            'status': 'PASS' if all(case['status'] == 'PASS' for case in cases) else 'FAIL',
            'cases': cases, 'llm_called': False, 'backend_called': False, 'writes_performed': False,
            'external_network_requests': 0, 'persistent_server_started': False,
            'real_frontend_browser': 'NOT_TESTED', 'actual_backend_integration': 'NOT_TESTED'}


def main():
    report = asyncio.run(run())
    stamp = datetime.now(timezone(timedelta(hours=9))).strftime('%Y%m%dT%H%M%S%f%z')
    destination = ROOT / 'evidence' / ('agent-server-' + stamp)
    destination.mkdir(parents=True, exist_ok=False)
    (destination / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    for case in report['cases']:
        folder = destination / case['scenario']
        folder.mkdir()
        for name in ('request', 'g01', 'g02', 'errors', 'cors_preflight'):
            if name in case:
                (folder / (name + '.json')).write_text(json.dumps(case[name], ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'status': report['status'], 'evidence': str(destination.relative_to(ROOT)),
        'cases': [{'scenario': case['scenario'], 'status': case['status'], 'checks': case['checks'],
                   'elapsed_ms': case['elapsed_ms']} for case in report['cases']],
        'llm_called': False, 'backend_called': False, 'writes_performed': False}, ensure_ascii=True, indent=2))
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
