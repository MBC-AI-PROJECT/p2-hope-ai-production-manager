"""Foreground localhost host lifecycle; Fake Model and in-memory HTTP only."""
import asyncio
import unittest
from unittest.mock import patch

import httpx2

from agent_server import create_app, parser
from backend_adapter import BackendError


class ServerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.apps = []

    async def asyncTearDown(self):
        for app in self.apps:
            await app.shutdown()

    async def make_app(self, scenario='normal_inquiry', start=True):
        app = create_app(scenario=scenario, allowed_origins=('http://localhost:5173',))
        self.apps.append(app)
        if start:
            await app.startup()
        return app

    def client(self, app):
        return httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), base_url='http://agent.invalid',
            headers={'Authorization': 'Bearer offline-user-placeholder', 'Idempotency-Key': 'server-test'})

    async def test_requests_require_active_lifespan_and_shutdown_is_final(self):
        app = await self.make_app(start=False)
        async with self.client(app) as client:
            response = await client.post('/agent/v1/runs', json=app.request)
            self.assertEqual(response.status_code, 503)
            self.assertEqual(app.mock.calls, [])
            await app.startup()
            await app.shutdown()
            response = await client.post('/agent/v1/runs', json=app.request)
            self.assertEqual(response.status_code, 503)
        with self.assertRaises(RuntimeError):
            await app.startup()

    async def test_concurrent_start_replays_execute_once_and_poll_preserves_receipt(self):
        app = await self.make_app()
        async with self.client(app) as client:
            responses = await asyncio.gather(*(client.post('/agent/v1/runs', json=app.request) for _ in range(4)))
            self.assertTrue(all(response.status_code == 202 for response in responses))
            self.assertTrue(all(response.json() == responses[0].json() for response in responses))
            await asyncio.wait_for(app.service.wait_idle(), 10)
            replay = await client.post('/agent/v1/runs', json=app.request)
            self.assertEqual(replay.json(), responses[0].json())
            await asyncio.wait_for(app.service.wait_idle(), 10)
            result = (await client.get(responses[0].json()['data']['poll_path'])).json()['data']
        self.assertEqual(app.service.executed_count, 1)
        self.assertEqual(result['errors'][0]['code'], 'WORKFLOW_REVIEW_REQUIRED')
        self.assertEqual(result['communication_result']['analysis_result']['missing_fields'], [])
        self.assertIn('draft_save_receipt', result['communication_result'])
        self.assertEqual(sum(call['method'] == 'POST' for call in app.mock.calls), 1)

    async def test_missing_scenario_is_isolated_and_preserves_unknown_date(self):
        app = await self.make_app('missing_shoot_date')
        async with self.client(app) as client:
            accepted = (await client.post('/agent/v1/runs', json=app.request)).json()
            await asyncio.wait_for(app.service.wait_idle(), 10)
            result = (await client.get(accepted['data']['poll_path'])).json()['data']
        analysis = result['communication_result']['analysis_result']
        self.assertEqual(result['project_id'], 'MOCK-PRJ-MISSING-001')
        self.assertIsNone(analysis['extracted_requirements']['shoot_date'])
        self.assertEqual(analysis['missing_fields'], ['shoot_date'])
        self.assertNotIn('human_wait', result)
        self.assertFalse(any('approval_id' in item for item in result['output_refs']))

    async def test_transient_retry_schedules_one_child_without_reposting_draft(self):
        app = await self.make_app()
        async def broken(*args, **kwargs):
            raise BackendError('BACKEND_TRANSPORT_ERROR', http_status=503)
        async with self.client(app) as client:
            with patch.object(app.backend, 'get_draft', broken):
                accepted = (await client.post('/agent/v1/runs', json=app.request)).json()
                await asyncio.wait_for(app.service.wait_idle(), 10)
            parent = (await client.get(accepted['data']['poll_path'])).json()['data']
            self.assertEqual(parent['errors'][0]['code'], 'BACKEND_TRANSPORT_ERROR')
            payload = {'failed_stage': parent['stage'], 'expected_revision': parent['revision']}
            headers = {'Idempotency-Key': 'server-retry'}
            first = await client.post(accepted['data']['poll_path'] + '/retry', json=payload, headers=headers)
            replay = await client.post(accepted['data']['poll_path'] + '/retry', json=payload, headers=headers)
            self.assertEqual(first.status_code, 202)
            self.assertEqual(first.json(), replay.json())
            await asyncio.wait_for(app.service.wait_idle(), 10)
            child = (await client.get(first.json()['data']['poll_path'])).json()['data']
        self.assertEqual(app.service.executed_count, 2)
        self.assertEqual(child['errors'][0]['code'], 'WORKFLOW_REVIEW_REQUIRED')
        self.assertEqual(sum(call['method'] == 'POST' for call in app.mock.calls), 1)

    async def test_capacity_is_bounded_and_replay_survives_full_store(self):
        with patch('agent_server.MAX_RUNS', 2):
            app = await self.make_app()
        entered = asyncio.Event()
        async def blocked(run_id):
            entered.set()
            await asyncio.Event().wait()
        with patch.object(app.service, 'execute', blocked):
            async with self.client(app) as client:
                first = await client.post('/agent/v1/runs', json=app.request,
                                          headers={'Idempotency-Key': 'capacity-1'})
                await asyncio.wait_for(entered.wait(), 2)
                second = await client.post('/agent/v1/runs', json=app.request,
                                           headers={'Idempotency-Key': 'capacity-2'})
                rejected = await client.post('/agent/v1/runs', json=app.request,
                                             headers={'Idempotency-Key': 'capacity-3'})
                replay = await client.post('/agent/v1/runs', json=app.request,
                                           headers={'Idempotency-Key': 'capacity-1'})
            self.assertEqual((first.status_code, second.status_code), (202, 202))
            self.assertEqual(rejected.status_code, 503)
            self.assertEqual(rejected.json()['error']['code'], 'RUN_CAPACITY_EXCEEDED')
            self.assertEqual(replay.json(), first.json())
            self.assertEqual(len(app.service._scheduled), 2)
            self.assertEqual(app.service._queue.qsize(), 1)
            await app.shutdown()
        self.assertEqual(app.service._queue.qsize(), 0)

    async def test_shutdown_cancels_worker_and_closes_backend(self):
        app = await self.make_app()
        entered = asyncio.Event()
        cancelled = asyncio.Event()
        async def blocked(run_id):
            entered.set()
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()
        with patch.object(app.service, 'execute', blocked):
            await app.service.start(app.request, app.principal, 'cancel-test')
            await asyncio.wait_for(entered.wait(), 2)
            worker = app.service.worker
            await app.shutdown()
        self.assertTrue(cancelled.is_set())
        self.assertTrue(worker.done())
        self.assertFalse(app.service.accepting)

    async def test_worker_failure_closes_admission_without_logging_exception(self):
        app = await self.make_app()
        async def broken(run_id):
            raise RuntimeError('private exception contents must never be exposed')
        with patch.object(app.service, 'execute', broken):
            await app.service.start(app.request, app.principal, 'worker-error')
            await asyncio.wait_for(app.service.wait_idle(), 2)
            async with self.client(app) as client:
                response = await client.post('/agent/v1/runs', json=app.request)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(app.service.worker_error, 'WORKER_STOPPED')
        self.assertNotIn('private', response.text)

    async def test_worker_crash_during_retry_rejects_child_and_drains_pending_queue(self):
        app = await self.make_app()
        async def lookup_failure(*args, **kwargs):
            raise BackendError('BACKEND_TRANSPORT_ERROR', http_status=503)
        with patch.object(app.backend, 'get_draft', lookup_failure):
            accepted = await app.service.start(app.request, app.principal, 'race-parent')
            await asyncio.wait_for(app.service.wait_idle(), 10)
        parent = (await app.service.get(accepted['data']['run_id'], app.principal))['data']
        self.assertEqual(parent['errors'][0]['code'], 'BACKEND_TRANSPORT_ERROR')
        entered, fail = asyncio.Event(), asyncio.Event()
        async def crash_worker(run_id):
            async with app.service._execution_lock:
                entered.set()
                await fail.wait()
                raise RuntimeError('synthetic private worker failure')
        with patch.object(app.service, 'execute', crash_worker):
            await app.service.start(app.request, app.principal, 'race-active')
            await asyncio.wait_for(entered.wait(), 2)
            await app.service.start(app.request, app.principal, 'race-pending')
            async with self.client(app) as client:
                retry_task = asyncio.create_task(client.post(accepted['data']['poll_path'] + '/retry',
                    json={'failed_stage': parent['stage'], 'expected_revision': parent['revision']},
                    headers={'Idempotency-Key': 'race-retry'}))
                # The G03 preflight has passed admission and now waits for the
                # worker's execution lock. Fail it before that await resumes.
                for _ in range(100):
                    if app.service._admission.locked():
                        break
                    await asyncio.sleep(0)
                self.assertTrue(app.service._admission.locked())
                self.assertFalse(retry_task.done())
                fail.set()
                response = await asyncio.wait_for(retry_task, 2)
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.json()['error']['code'], 'SERVICE_UNAVAILABLE')
                self.assertNotIn('data', response.json())
                self.assertEqual((await client.get(accepted['data']['poll_path'])).status_code, 503)
            await asyncio.wait_for(app.service.wait_idle(), 2)
        self.assertEqual(app.service._queue.qsize(), 0)
        self.assertTrue(app.service.worker.done())
        self.assertFalse(app.service.accepting)

    async def test_origin_configuration_rejects_wildcard(self):
        with self.assertRaises(ValueError):
            create_app(allowed_origins=('*',))


class CLIArgumentTests(unittest.TestCase):
    def test_exact_defaults_and_supported_options(self):
        args = parser().parse_args([])
        self.assertEqual(args.port, 8010)
        self.assertEqual(args.scenario, 'normal_inquiry')
        args = parser().parse_args(['--port', '8011', '--scenario', 'missing_shoot_date',
                                   '--allow-origin', 'http://localhost:5173'])
        self.assertEqual(args.port, 8011)
        self.assertEqual(args.allow_origin, ['http://localhost:5173'])

    def test_invalid_ports_rejected(self):
        import contextlib
        import io
        for value in ('0', '65536', '-1', 'abc'):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                parser().parse_args(['--port', value])
