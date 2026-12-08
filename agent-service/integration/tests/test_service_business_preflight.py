"""Focused ASGI + MockTransport wiring QA; no actual Backend or DB calls."""
from copy import deepcopy
import unittest

import httpx2 as httpx

from integration.host import fixture_input
from integration.service_business_preflight import (
    APPROVAL_REFERENCE, EXECUTION_SCOPE, create_preflight_app,
)


class PreflightWiringTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.seen = []
        self.client_token = 'synthetic-test-client-' + 'x' * 32
        self.project = deepcopy(fixture_input()['project'])
        self.project.update(project_id='PRJ-001', revision=1, status='inquiry')
        self.backend_error = False

        def handler(request):
            self.seen.append((request.method, request.url.path, request.headers.get('authorization')))
            if self.backend_error:
                return httpx.Response(503, json={'error': {'code': 'SERVICE_UNAVAILABLE',
                    'message': 'SECRET BACKEND DETAILS', 'details': {}},
                    'meta': {'request_id': 'req-test', 'schema_version': '1.1'}})
            return httpx.Response(200, json={'data': self.project,
                'meta': {'request_id': 'req-test', 'schema_version': '1.1'}})
        self.app = create_preflight_app(read_token='synthetic-reader',
            client_token=self.client_token, approval_reference=APPROVAL_REFERENCE,
            transport=httpx.MockTransport(handler))
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app),
                                        base_url='http://in-process')
        self.body = {'project_id': 'PRJ-001', 'workflow': 'intake', 'mode': 'live',
                     'expected_project_revision': 1}
        self.auth = {'Authorization': 'Bearer ' + self.client_token}

    async def asyncTearDown(self):
        await self.client.aclose()

    async def start(self, key='first', body=None, headers=None):
        return await self.client.post('/agent/v1/runs', json=body or self.body,
            headers={**(self.auth if headers is None else headers), 'Idempotency-Key': key})

    async def result(self, started):
        self.assertEqual(started.status_code, 202)
        path = started.json()['data']['poll_path']
        response = await self.client.get(path + '/result', headers=self.auth)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(self.client_token, response.text)
        self.assertNotIn('synthetic-reader', response.text)
        self.assertNotIn('SECRET', response.text)
        return response.json()['data']

    async def test_fresh_project_read_and_original_g01_g02_result_contract(self):
        started = await self.start()
        data = await self.result(started)
        self.assertEqual(data['state'], 'BLOCKED')
        self.assertEqual(data['blocking_reasons'], ['BACKEND_PLANNING_REQUIRED'])
        self.assertEqual(data['workspace']['project_revision'], 1)
        self.assertEqual(data['workspace']['backend_transport'], 'in_process_http')
        self.assertFalse(data['workspace']['human_approval']['approved'])
        self.assertIsNone(data['workspace']['document']['document_version_id'])
        path = started.json()['data']['poll_path']
        poll = await self.client.get(path, headers=self.auth)
        self.assertEqual(poll.json()['data']['status'], 'failed')
        self.assertEqual(poll.headers['x-p2-execution-scope'], EXECUTION_SCOPE.decode())
        self.assertEqual((await self.client.post(path + '/retry', headers=self.auth)).status_code, 409)
        self.assertEqual(self.seen, [('GET', '/api/v1/projects/PRJ-001', 'Bearer synthetic-reader')])

    async def test_missing_wrong_duplicate_auth_never_reaches_backend(self):
        self.assertEqual((await self.start(headers={})).status_code, 401)
        self.assertEqual((await self.start(headers={'Authorization': 'Bearer invalid'})).status_code, 401)
        duplicated = await self.client.post('/agent/v1/runs', json=self.body,
            headers=[('Authorization', self.auth['Authorization']),
                     ('Authorization', self.auth['Authorization']), ('Idempotency-Key', 'duplicate')])
        self.assertEqual(duplicated.status_code, 401)
        self.assertEqual(self.seen, [])

    async def test_other_project_and_demo_mode_never_reach_backend(self):
        self.assertEqual((await self.start(body={**self.body, 'project_id': 'PRJ-002'})).status_code, 403)
        self.assertEqual((await self.start(body={**self.body, 'mode': 'demo'})).status_code, 422)
        self.assertEqual(self.seen, [])

    async def test_new_key_refreshes_revision_and_replay_does_not_repeat(self):
        first = await self.start()
        self.project['revision'] = 2
        self.assertEqual((await self.start()).json(), first.json())
        self.assertEqual(len(self.seen), 1)
        data = await self.result(await self.start(key='fresh'))
        self.assertEqual(data['blocking_reasons'], ['STALE_REVISION'])
        self.assertEqual(data['workspace']['project_revision'], 2)
        self.assertEqual(len(self.seen), 2)

    async def test_planning_state_still_never_estimates_or_approves(self):
        self.project['status'] = 'planning'
        data = await self.result(await self.start())
        self.assertEqual(data['state'], 'REVIEW_REQUIRED')
        self.assertEqual(data['blocking_reasons'], ['HUMAN_REVIEW_REQUIRED'])
        self.assertFalse(data['workspace']['human_approval']['approved'])
        self.assertEqual(len(self.seen), 1)
        self.assertTrue(all(method == 'GET' for method, _, _ in self.seen))

    async def test_non_synthetic_or_unavailable_backend_cannot_fallback(self):
        self.project['synthetic'] = False
        data = await self.result(await self.start())
        self.assertEqual(data['state'], 'BLOCKED')
        self.backend_error = True
        data = await self.result(await self.start(key='backend-error'))
        self.assertEqual(data['state'], 'BLOCKED')
        self.assertTrue(all(method == 'GET' for method, _, _ in self.seen))

    async def test_factory_rejects_missing_approval_and_shared_credentials(self):
        for kwargs in ({'approval_reference': None}, {'client_token': None},
                       {'read_token': None}, {'read_token': self.client_token}):
            with self.subTest(fields=list(kwargs)):
                settings = dict(read_token='synthetic-reader', client_token=self.client_token,
                                approval_reference=APPROVAL_REFERENCE)
                settings.update(kwargs)
                with self.assertRaises(ValueError):
                    create_preflight_app(**settings)
