"""Offline ASGI request-boundary tests; no sockets, model calls or credentials."""
from dataclasses import dataclass
import importlib
import importlib.util
import json
import unittest

import httpx2

from communication_agent import AgentError


@dataclass(frozen=True)
class HTTPPrincipal:
    principal_id: str
    project_ids: frozenset
    permissions: frozenset


class BoundaryError(AgentError):
    def __init__(self, code, http_status):
        super().__init__(code, 'secret detail must not be returned')
        self.http_status = http_status


class RecordingService:
    """Only the external application dependency is replaced; HTTP logic is real."""
    def __init__(self):
        self.calls = []
        self.error = None
        self.executed = False

    async def start(self, request, principal, idempotency_key):
        self.calls.append(('start', request, principal.principal_id, idempotency_key))
        if self.error:
            raise self.error
        return {'data': {'run_id': 'RUN-001', 'status': 'queued', 'poll_path': '/agent/v1/runs/RUN-001'},
                'meta': {'request_id': 'req_start', 'schema_version': '1.1'}}

    async def get(self, run_id, principal):
        self.calls.append(('get', run_id, principal.principal_id))
        if self.error:
            raise self.error
        return {'data': {'run_id': run_id, 'status': 'failed', 'errors': [{'code': 'WORKFLOW_REVIEW_REQUIRED'}]},
                'meta': {'request_id': 'req_get', 'schema_version': '1.1'}}

    async def retry(self, run_id, request, principal, idempotency_key):
        self.calls.append(('retry', run_id, request, principal.principal_id, idempotency_key))
        if self.error:
            raise self.error
        return {'data': {'run_id': 'RUN-002', 'parent_run_id': run_id, 'status': 'queued',
                         'poll_path': '/agent/v1/runs/RUN-002'},
                'meta': {'request_id': 'req_retry', 'schema_version': '1.1'}}

    async def execute(self, run_id):
        self.executed = True
        raise AssertionError('HTTP acceptance must not start execution implicitly')


class AgentHTTPTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.assertIsNotNone(importlib.util.find_spec('agent_http'), 'ASGI boundary implementation is required')
        self.module = importlib.import_module('agent_http')
        self.principal = HTTPPrincipal('operator-1', frozenset({'PRJ-001'}), frozenset({'read', 'run', 'write'}))
        self.token = 'offline-http-placeholder'
        self.service = RecordingService()
        self.auth = self.module.TokenAuthenticator({self.token: self.principal})
        self.app = self.module.AgentASGIApp(self.service, self.auth, allowed_origins=('http://localhost:5173',))
        self.client = httpx2.AsyncClient(transport=httpx2.ASGITransport(app=self.app), base_url='http://agent.invalid')
        self.addAsyncCleanup(self.client.aclose)
        self.headers = {'Authorization': 'Bearer ' + self.token, 'Idempotency-Key': 'start-001'}
        self.payload = {'project_id': 'PRJ-001', 'workflow': 'intake', 'mode': 'demo', 'expected_project_revision': 1}

    async def test_g01_accepts_queued_without_model_or_worker_execution(self):
        response = await self.client.post('/agent/v1/runs', json=self.payload, headers=self.headers)
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json()['data']['poll_path'], '/agent/v1/runs/RUN-001')
        self.assertEqual(self.service.calls, [('start', self.payload, 'operator-1', 'start-001')])
        self.assertFalse(self.service.executed)
        self.assertEqual(response.headers['x-contract-status'], 'REVIEW_REQUIRED')
        self.assertEqual(response.headers['cache-control'], 'no-store')

    async def test_g02_returns_http_200_for_agent_failed_snapshot(self):
        response = await self.client.get('/agent/v1/runs/RUN-001', headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['status'], 'failed')
        self.assertEqual(self.service.calls, [('get', 'RUN-001', 'operator-1')])

    async def test_g03_preserves_parent_and_run_revision(self):
        payload = {'failed_stage': 'draft_store', 'expected_revision': 7}
        response = await self.client.post('/agent/v1/runs/RUN-001/retry', json=payload, headers=self.headers)
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json()['data']['parent_run_id'], 'RUN-001')
        self.assertEqual(self.service.calls, [('retry', 'RUN-001', payload, 'operator-1', 'start-001')])

    async def test_missing_wrong_and_duplicate_authorization_do_not_reach_service(self):
        for headers, status in [({}, 401), ({'Authorization': 'Bearer wrong'}, 401),
                                ({'Authorization': 'Basic ' + self.token}, 401),
                                ([('authorization', 'Bearer ' + self.token), ('authorization', 'Bearer wrong')], 400)]:
            with self.subTest(headers_kind=type(headers).__name__, status=status):
                response = await self.client.get('/agent/v1/runs/RUN-001', headers=headers)
                self.assertEqual(response.status_code, status)
                self.assertNotIn(self.token, response.text)
        self.assertEqual(self.service.calls, [])

    async def test_idempotency_header_required_unique_and_bounded(self):
        auth = [('authorization', 'Bearer ' + self.token)]
        for extra in [[], [('idempotency-key', 'invalid/key')], [('idempotency-key', 'x' * 129)],
                      [('idempotency-key', 'one'), ('idempotency-key', 'two')]]:
            with self.subTest(header_count=len(extra)):
                response = await self.client.post('/agent/v1/runs', json=self.payload, headers=auth + extra)
                self.assertEqual(response.status_code, 400)
        self.assertEqual(self.service.calls, [])

    async def test_duplicate_keys_nan_invalid_utf8_and_non_object_json_rejected(self):
        headers = dict(self.headers, **{'Content-Type': 'application/json'})
        for body in [b'{"project_id":"PRJ-001","project_id":"PRJ-002"}', b'{"x":NaN}', b'\xff', b'[]', b'null', b'{']:
            with self.subTest(body_size=len(body)):
                response = await self.client.post('/agent/v1/runs', content=body, headers=headers)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()['error']['code'], 'INVALID_INPUT')
        self.assertEqual(self.service.calls, [])

    async def test_missing_or_non_json_content_type_rejected(self):
        for content_type in [None, 'text/plain', 'application/json; charset=iso-8859-1']:
            headers = dict(self.headers)
            if content_type:
                headers['Content-Type'] = content_type
            response = await self.client.post('/agent/v1/runs', content=b'{}', headers=headers)
            self.assertEqual(response.status_code, 415)
        self.assertEqual(self.service.calls, [])

    async def test_oversized_body_is_rejected_before_service(self):
        app = self.module.AgentASGIApp(self.service, self.auth, max_body_bytes=32)
        async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), base_url='http://agent.invalid') as client:
            response = await client.post('/agent/v1/runs', content=b' ' * 33,
                                         headers=dict(self.headers, **{'Content-Type': 'application/json'}))
        self.assertEqual(response.status_code, 413)
        self.assertEqual(self.service.calls, [])

    async def test_path_method_and_query_are_allowlisted(self):
        for method, path, expected in [('DELETE', '/agent/v1/runs/RUN-001', 405),
                                      ('POST', '/agent/v1/runs/RUN-001/approve', 404),
                                      ('GET', '/agent/v1/runs/RUN-001?project_id=PRJ-002', 400),
                                      ('GET', '/agent/v1/runs/' + 'R' * 201, 404)]:
            with self.subTest(path_kind=expected, method=method):
                response = await self.client.request(method, path, headers=self.headers)
                self.assertEqual(response.status_code, expected)
        self.assertEqual(self.service.calls, [])

    async def test_safe_service_error_keeps_status_without_private_details(self):
        self.service.error = BoundaryError('FORBIDDEN', 403)
        response = await self.client.get('/agent/v1/runs/RUN-001', headers=self.headers)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()['error']['code'], 'FORBIDDEN')
        self.assertEqual(response.json()['error']['details'], {})
        self.assertNotIn('secret', response.text)
        self.assertNotIn(self.token, response.text)

    async def test_unexpected_exception_is_static_internal_error(self):
        self.service.error = RuntimeError('Authorization: Bearer sensitive-placeholder')
        response = await self.client.get('/agent/v1/runs/RUN-001', headers=self.headers)
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()['error']['code'], 'INTERNAL_ERROR')
        self.assertNotIn('sensitive', response.text)

    async def test_runtime_capacity_conflict_and_authentication_status_remain_actionable(self):
        for code, status in [('RUN_ALREADY_EXISTS', 409), ('RUN_CAPACITY_EXCEEDED', 503),
                             ('MODE_NOT_SUPPORTED', 422), ('PRINCIPAL_CHANGED', 403),
                             ('RETRY_STAGE_MISMATCH', 409), ('RETRY_ALREADY_CREATED', 409),
                             ('RUN_NOT_QUEUED', 409), ('BACKEND_TRANSPORT_ERROR', 503),
                             ('BACKEND_RESPONSE_INVALID', 503), ('BACKEND_HTTP_ERROR', 503)]:
            self.service.error = BoundaryError(code, status)
            response = await self.client.get('/agent/v1/runs/RUN-001', headers=self.headers)
            self.assertEqual(response.status_code, status)
            self.assertEqual(response.json()['error']['code'], code)
        self.service.error = None
        response = await self.client.get('/agent/v1/runs/RUN-001')
        self.assertEqual(response.headers['www-authenticate'], 'Bearer')

    async def test_cors_requires_exact_allowlisted_origin_and_headers(self):
        headers = {'Origin': 'http://localhost:5173', 'Access-Control-Request-Method': 'POST',
                   'Access-Control-Request-Headers': 'authorization, content-type, idempotency-key'}
        allowed = await self.client.options('/agent/v1/runs', headers=headers)
        self.assertEqual(allowed.status_code, 204)
        self.assertEqual(allowed.headers['access-control-allow-origin'], 'http://localhost:5173')
        for changes in [{'Origin': 'https://untrusted.invalid'}, {'Access-Control-Request-Headers': 'x-admin-role'},
                        {'Access-Control-Request-Method': 'DELETE'}]:
            response = await self.client.options('/agent/v1/runs', headers=dict(headers, **changes))
            self.assertEqual(response.status_code, 403)
        denied = await self.client.get('/agent/v1/runs/RUN-001', headers=dict(self.headers, Origin='https://untrusted.invalid'))
        self.assertEqual(denied.status_code, 403)
        self.assertNotIn('access-control-allow-origin', denied.headers)
        self.assertEqual(self.service.calls, [])

    async def test_authenticator_does_not_retain_plain_tokens_or_accept_role_headers(self):
        self.assertNotIn(self.token, repr(self.auth))
        self.assertNotIn(self.token, repr(vars(self.auth)))
        response = await self.client.get('/agent/v1/runs/RUN-001', headers={'X-Role': 'admin', 'X-Principal-ID': 'operator-1'})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.service.calls, [])

    async def test_chunked_size_limit_and_disconnect_are_handled_without_execution(self):
        app = self.module.AgentASGIApp(self.service, self.auth, max_body_bytes=8)
        base_scope = {'type': 'http', 'method': 'POST', 'path': '/agent/v1/runs', 'query_string': b'',
                      'headers': [(b'authorization', ('Bearer ' + self.token).encode()),
                                  (b'idempotency-key', b'chunk-1'), (b'content-type', b'application/json')]}
        events = iter([{'type': 'http.request', 'body': b'12345', 'more_body': True},
                       {'type': 'http.request', 'body': b'67890', 'more_body': False}])
        sent = []
        async def receive():
            return next(events)
        async def send(event):
            sent.append(event)
        await app(base_scope, receive, send)
        self.assertEqual(sent[0]['status'], 413)
        sent.clear()
        events = iter([{'type': 'http.disconnect'}])
        await app(base_scope, receive, send)
        self.assertEqual(sent, [])
        self.assertEqual(self.service.calls, [])


if __name__ == '__main__':
    unittest.main()
