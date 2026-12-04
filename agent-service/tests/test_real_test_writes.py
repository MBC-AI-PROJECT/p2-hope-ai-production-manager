"""Agent through a SYNTHETIC loopback HTTP server, NOT PostgreSQL verification."""
import asyncio
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import unittest

import httpx2

from agent_runtime import Principal, ServiceError
from agent_service import AgentService
from backend_adapter import BackendAdapter, BackendError
from mock_backend import MockBackend
from test_backend_policy import TestBackendPolicy
from test_test_backend_policy import identity


class RealTestWriteTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.mock = MockBackend('normal_inquiry')
        self.current = identity()
        self.policy = TestBackendPolicy(opt_in=True, verifier=lambda: dict(self.current), project_ids={'PRJ-001'})
        self.clients = []
        self.fail = None
        self.before = None
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def handle_request(self):
                content = self.rfile.read(int(self.headers.get('Content-Length', 0)))
                request = httpx2.Request(self.command, 'http://127.0.0.1:8000' + self.path,
                                        headers=dict(self.headers), content=content)
                response = owner.before(request) if owner.before else None
                if response is None:
                    response = owner.mock.handle(request)
                if owner.fail:
                    response = owner.fail(request, response)
                self.send_response(response.status_code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(response.content)))
                self.end_headers()
                self.wfile.write(response.content)
            do_GET = do_PATCH = do_POST = handle_request

        self.server = ThreadingHTTPServer(('127.0.0.1', 8000), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    async def asyncTearDown(self):
        for client in self.clients:
            await client.close()
        await asyncio.to_thread(self.server.shutdown)
        self.server.server_close()
        self.thread.join(3)

    def backend(self, **changes):
        config = dict(base_url='http://127.0.0.1:8000', read_token='offline-read-' + 'r'*32,
            write_token='offline-write-' + 'w'*32, principal_id='DEMO-AGENT', project_ids={'PRJ-001'},
            allow_network=True, allow_writes=True, test_write_policy=self.policy)
        config.update(changes)
        client = BackendAdapter(**config)
        self.clients.append(client)
        return client

    async def run_service(self, backend=None, policy=True):
        backend = backend or self.backend()
        service = AgentService(backend, test_write_policy=self.policy if policy else None)
        principal = Principal('local-test-user', {'PRJ-001'}, {'read', 'run', 'write'})
        request = dict(project_id='PRJ-001', workflow='intake', mode='demo', expected_project_revision=1)
        accepted = await service.start(request, principal, 'start')
        run_id = accepted['data']['run_id']
        await service.execute(run_id)
        result = (await service.get(run_id, principal))['data']
        return service, principal, run_id, result

    async def test_agent_b07_b08_b09_and_diagnostics(self):
        self.mock.project['requirements']['budget_krw'] = None
        self.mock.project['requirements']['missing_fields'] = ['budget_krw']
        service, principal, run_id, result = await self.run_service()
        self.assertEqual(result['errors'][0]['code'], 'WORKFLOW_REVIEW_REQUIRED')
        self.assertEqual(self.mock.project['revision'], 2)
        diagnostics = await service.diagnostics(run_id, principal)
        self.assertEqual(diagnostics['http_write_calls'], 2)
        self.assertEqual(diagnostics['http_write_successes'], 2)
        self.assertEqual(diagnostics['mock_write_calls'], 0)
        self.assertTrue(diagnostics['writes_performed'])
        self.assertEqual(len(self.mock.documents), 1)
        self.assertEqual(result['stage_results'][-2]['summary'], 'B09_MATCHED')

    async def test_default_adapter_and_service_still_block_real_writes(self):
        backend = self.backend(test_write_policy=None)
        self.assertFalse(backend.writes_enabled)
        with self.assertRaises(BackendError):
            await backend.update_requirements('PRJ-001', expected_revision=1, requirements={'budget_krw':1},
                source_email_id='EML-001', idempotency_key='blocked')
        _, _, _, result = await self.run_service(policy=False)
        self.assertEqual(result['errors'][0]['code'], 'WORKFLOW_REVIEW_REQUIRED')
        self.assertEqual(len(self.mock.documents), 0)

    async def test_bad_tokens_and_custom_transports_rejected(self):
        for changes in ({'write_token':None}, {'write_token':'short'},
                {'write_token':'offline-read-'+'r'*32}, {'allow_writes':False},
                {'transport':httpx2.MockTransport(self.mock.handle)}, {'principal_id':'OPERATOR'},
                {'project_ids':{'PRJ-002'}}, {'base_url':'http://localhost:8000'}):
            with self.subTest(changes=list(changes)), self.assertRaises(BackendError):
                self.backend(**changes)

    async def test_server_change_stops_before_http(self):
        backend = self.backend()
        self.current['server_pid'] += 1
        with self.assertRaises(BackendError) as failure:
            await backend.get_project('PRJ-001')
        self.assertEqual(failure.exception.code, 'TEST_BACKEND_NOT_VERIFIED')
        self.assertEqual(self.mock.calls, [])

    async def test_null_scope_and_external_write_paths_blocked(self):
        backend = self.backend()
        for project, values in [('PRJ-002',{'budget_krw':1}), ('PRJ-001',{'budget_krw':None})]:
            with self.assertRaises(BackendError):
                await backend.update_requirements(project, expected_revision=1, requirements=values,
                    source_email_id='EML-001', idempotency_key='blocked')
        for operation, path in [('B22','/api/v1/approvals'), ('B10','/api/v1/email-drafts/send')]:
            with self.assertRaises(BackendError):
                await backend._request(operation,'POST',path,schema='unused',payload={},idempotency_key='blocked')
        self.assertEqual(self.mock.calls, [])

    async def test_stale_backend_response_is_not_retried(self):
        self.mock.project['requirements']['budget_krw'] = None
        self.mock.project['requirements']['missing_fields'] = ['budget_krw']
        attempts = []
        def stale(req):
            if req.method == 'PATCH':
                attempts.append(req)
                return httpx2.Response(409, json={'error':{'code':'STALE_VERSION'},'request_id':'req_stale'})
        self.before = stale
        service, principal, run_id, result = await self.run_service()
        self.assertEqual(result['errors'][0]['code'], 'STALE_VERSION')
        self.assertEqual(len(attempts), 1)
        self.assertEqual(self.mock.project['revision'], 1)
        with self.assertRaises(ServiceError):
            await service.retry(run_id,dict(failed_stage='requirements_store',expected_revision=result['revision']),principal,'retry')

    async def test_response_loss_replays_same_checkpoint_and_single_draft(self):
        lost = False
        def lose(req, response):
            nonlocal lost
            if req.method == 'POST' and not lost:
                lost = True
                return httpx2.Response(503,json={'error':{'code':'SERVICE_UNAVAILABLE'},'request_id':'req_lost'})
            return response
        self.fail = lose
        service, principal, run_id, result = await self.run_service()
        diagnostics = await service.diagnostics(run_id, principal)
        self.assertFalse(diagnostics['writes_performed'])
        self.assertEqual(diagnostics['http_write_unconfirmed'], 1)
        child = await service.retry(run_id,dict(failed_stage='draft_store',expected_revision=result['revision']),principal,'retry')
        await service.execute(child['data']['run_id'])
        calls = [c for c in self.mock.calls if c['method']=='POST']
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0],calls[1])
        self.assertEqual(len(self.mock.documents), 1)

    async def test_redirect_not_followed(self):
        self.fail = lambda req,response: httpx2.Response(307,headers={'Location':'http://localhost:8000/elsewhere'},json={})
        backend = self.backend()
        with self.assertRaises(BackendError):
            await backend.get_project('PRJ-001')
        self.assertEqual(len(self.mock.calls), 1)

    async def test_b09_mismatch_is_not_reported_as_verified(self):
        def mismatch(req,response):
            if '/email-drafts/' in req.url.path:
                body = response.json()
                body['data']['body'] += ' corrupted'
                return httpx2.Response(200,json=body)
            return response
        self.fail = mismatch
        _, _, _, result = await self.run_service()
        self.assertEqual(result['errors'][0]['code'],'DOCUMENT_REFERENCE_MISMATCH')

    async def test_read_token_denial_is_not_retried(self):
        attempts = []
        def deny(req):
            if req.method == 'POST':
                attempts.append(req)
                return httpx2.Response(403,json={'error':{'code':'FORBIDDEN'},'request_id':'req_forbidden'})
        self.before = deny
        service, principal, run_id, result = await self.run_service()
        self.assertEqual(result['errors'][0]['code'],'FORBIDDEN')
        self.assertEqual(len(attempts),1)
        self.assertEqual(len(self.mock.documents),0)
        with self.assertRaises(ServiceError):
            await service.retry(run_id,dict(failed_stage='draft_store',expected_revision=result['revision']),principal,'retry')

    async def test_write_and_read_tokens_are_routed_separately(self):
        seen = []
        def observe(req):
            seen.append((req.method,req.headers['Authorization']))
        self.before = observe
        await self.run_service()
        self.assertTrue(any(method=='POST' for method,_ in seen))
        for method,header in seen:
            self.assertEqual(header,'Bearer offline-'+('read-'+'r'*32 if method=='GET' else 'write-'+'w'*32))

    async def test_write_redirect_remains_unconfirmed_without_following(self):
        def redirect(req):
            if req.method == 'POST':
                return httpx2.Response(307,headers={'Location':'http://localhost:8000/unsafe'},json={})
        self.before = redirect
        service,principal,run_id,result = await self.run_service()
        diagnostics = await service.diagnostics(run_id,principal)
        self.assertEqual(diagnostics['http_write_calls'],1)
        self.assertEqual(diagnostics['http_write_unconfirmed'],1)
        self.assertEqual(diagnostics['http_write_successes'],0)
        self.assertEqual(len(self.mock.documents),0)
