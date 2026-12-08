import asyncio
import unittest
import httpx2 as httpx
from integration.service import create_app
from agent_runtime import Principal, ServiceError
from communication_agent import load_package, validate


class ServiceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.calls = 0
        async def execute(request, *, key):
            self.calls += 1
            await asyncio.sleep(0)
            return {'state': 'REVIEW_REQUIRED', 'counts': {}, 'api_key': 'SECRET'}
        self.app = create_app(executor=execute)
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url='http://in-process')
        self.request = dict(project_id='p1', workflow='intake', mode='demo', expected_project_revision=1)

    async def asyncTearDown(self):
        await self.client.aclose()

    async def start(self, body=None, key='one'):
        return await self.client.post('/agent/v1/runs', json=self.request if body is None else body,
                                      headers={'Idempotency-Key': key})

    async def test_run_poll_result_and_retry_gate(self):
        response = await self.start()
        self.assertEqual(response.status_code, 202)
        path = response.json()['data']['poll_path']
        snapshot = await self.client.get(path)
        self.assertEqual(snapshot.json()['data']['status'], 'failed')
        validate(snapshot.json(), load_package()['schemas']['agent_proposal'], '#/$defs/RunSnapshotEnvelope')
        result = await self.client.get(path + '/result')
        self.assertFalse(result.json()['data']['workspace']['human_approval']['approved'])
        self.assertNotIn('SECRET', result.text)
        self.assertEqual((await self.client.post(path + '/retry', json={})).status_code, 409)

    async def test_concurrent_replay_and_conflict(self):
        a, b = await asyncio.gather(self.start(), self.start())
        self.assertEqual(a.json(), b.json())
        self.assertEqual(self.calls, 1)
        conflict = await self.start({**self.request, 'expected_project_revision': 2})
        self.assertEqual(conflict.status_code, 409)

    async def test_validation_and_body_limit(self):
        for field in ('human_approval', 'selected_option_id', 'OperatorToken'):
            self.assertEqual((await self.start({**self.request, field: True})).status_code, 422)
        self.assertEqual((await self.start({**self.request, 'expected_project_revision': True})).status_code, 422)
        response = await self.client.post('/agent/v1/runs', content=b'x' * 65537)
        self.assertEqual(response.status_code, 413)
        self.assertEqual(self.calls, 0)

    async def test_business_requires_external_authorization(self):
        with self.assertRaises(ValueError):
            create_app(mode='business')
        self.assertEqual((await self.start({**self.request, 'mode': 'live'})).status_code, 422)
        self.assertEqual((await self.client.get('/health')).json()['data']['mode'], 'offline')

    async def test_duplicate_json_missing_key_and_unknown_route(self):
        duplicate = await self.client.post('/agent/v1/runs', content=b'{"mode":"demo","mode":"live"}')
        self.assertEqual(duplicate.status_code, 422)
        missing_key = await self.client.post('/agent/v1/runs', json=self.request)
        self.assertEqual(missing_key.status_code, 422)
        self.assertEqual((await self.client.post('/agent/v1/approve', json={})).status_code, 404)
        self.assertEqual(self.calls, 0)

    async def test_explicit_business_executor_has_no_fallback(self):
        calls = []
        async def executor(request, *, key):
            calls.append((request, key))
            return {'state': 'BLOCKED'}
        async def authorize(scope):
            return Principal('owner', {'p1'}, {'read', 'run'})
        app = create_app(mode='business', executor=executor, authorized=True, authorize=authorize)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://in-process') as client:
            response = await client.post('/agent/v1/runs', json={**self.request, 'mode': 'live'}, headers={'Idempotency-Key': 'business'})
            self.assertEqual(response.status_code, 202)
            self.assertEqual(len(calls), 1)
            result = await client.get(response.json()['data']['poll_path'] + '/result')
            self.assertEqual(result.json()['data']['workspace']['mode'], 'business')

    async def test_business_auth_project_owner_and_idempotency_scope(self):
        async def authorize(scope):
            who = dict(scope['headers']).get(b'authorization')
            if who not in (b'one', b'two', b'other-project'):
                raise ServiceError('UNAUTHENTICATED', 401)
            return Principal(who.decode(), {'p2' if who == b'other-project' else 'p1'}, {'read', 'run'})
        async def executor(request, *, key):
            return {'state': 'REVIEW_REQUIRED'}
        with self.assertRaises(ValueError):
            create_app(mode='business', executor=executor, authorized=True)
        app = create_app(mode='business', executor=executor, authorized=True, authorize=authorize)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://in-process') as client:
            body = {**self.request, 'mode': 'live'}
            async def start(who):
                return await client.post('/agent/v1/runs', json=body, headers={'Authorization': who, 'Idempotency-Key': 'shared'})
            self.assertEqual((await start('bad')).status_code, 401)
            self.assertEqual((await start('other-project')).status_code, 403)
            one, two = await start('one'), await start('two')
            self.assertNotEqual(one.json()['data']['run_id'], two.json()['data']['run_id'])
            path = one.json()['data']['poll_path']
            for suffix in ('', '/result'):
                self.assertEqual((await client.get(path + suffix, headers={'Authorization': 'two'})).status_code, 403)
            self.assertEqual((await client.post(path + '/retry', json={}, headers={'Authorization': 'two'})).status_code, 403)

    async def test_executor_errors_are_redacted_and_not_retried(self):
        async def broken(request, *, key):
            raise RuntimeError('SECRET')
        app = create_app(executor=broken)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://in-process') as client:
            response = await client.post('/agent/v1/runs', json=self.request, headers={'Idempotency-Key': 'fail'})
            result = await client.get(response.json()['data']['poll_path'] + '/result')
            self.assertNotIn('SECRET', result.text)
            self.assertEqual(result.json()['data']['state'], 'OUTCOME_UNKNOWN')

    async def test_business_document_projection_and_project_binding(self):
        async def authorize(scope):
            return Principal('owner', {'p1'}, {'read', 'run'})
        for project, expected_state in (('p1', 'HUMAN_APPROVAL_REQUIRED'), ('p2', 'BLOCKED')):
            document = {'project_id': project, 'document_version_id': 'doc_42',
                        'target_id': 'estimate_42', 'target_version': 3, 'content_hash': 'a' * 64,
                        'api_key': 'SECRET', 'total_krw': 100}
            async def executor(request, *, key):
                return {'state': 'HUMAN_APPROVAL_REQUIRED', 'document': document,
                        'project_revision': 2, 'selected_option_id': 'B', 'mode': 'http'}
            app = create_app(mode='business', executor=executor, authorized=True, authorize=authorize)
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://in-process') as client:
                response = await client.post('/agent/v1/runs', json={**self.request, 'mode': 'live'}, headers={'Idempotency-Key': 'doc'})
                result = await client.get(response.json()['data']['poll_path'] + '/result')
                data = result.json()['data']
                self.assertEqual(data['state'], expected_state)
                self.assertNotIn('SECRET', result.text)
                if project == 'p1':
                    self.assertEqual(data['workspace']['document']['document_version_id'], 'doc_42')
                    self.assertEqual(data['workspace']['document']['target_version'], 3)
                    self.assertEqual(data['workspace']['project_revision'], 2)
                    self.assertEqual(data['workspace']['backend_transport'], 'http')
                else:
                    self.assertNotIn('doc_42', result.text)
                    self.assertNotIn('p2', result.text)
                    self.assertEqual(data['blocking_reasons'], ['DOCUMENT_PROJECT_MISMATCH'])
