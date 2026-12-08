import unittest
import httpx2
from integration.backend import CommonBackendAdapter, BackendFailure
from integration.host import fixture_input


def failure(status, code):
    return httpx2.Response(status, json={'error': {'code': code, 'message': 'Synthetic failure', 'details': {}}, 'request_id': 'req_fixture'})


class BackendTests(unittest.IsolatedAsyncioTestCase):
    def adapter(self, handler):
        return CommonBackendAdapter(base_url='https://backend.example.invalid', read_token='fixture-reader',
            agent_token='fixture-agent', project_ids={fixture_input()['project']['project_id']}, transport=httpx2.MockTransport(handler))

    async def test_reader_agent_separation_and_replay(self):
        calls = []
        inp = fixture_input();pid = inp['project']['project_id']
        def handler(request):
            calls.append((request.method, request.headers['Authorization'], request.headers.get('Idempotency-Key')))
            if request.method == 'GET':
                return httpx2.Response(200, json={'data': inp['project'], 'meta': {'request_id': 'req_read', 'schema_version': '1.1'}})
            return failure(409, 'REVIEW_REQUIRED')
        async with self.adapter(handler) as adapter:
            await adapter.call('B04', project_id=pid, resource_id=pid)
            for _ in range(2):
                with self.assertRaises(BackendFailure):
                    await adapter.call('B08', project_id=pid, key='draft', body={'project_id': pid,
                        'recipients': ['synthetic@example.invalid'], 'subject': 'Synthetic', 'body': 'Draft', 'related_estimate_document_id': None})
        self.assertEqual(calls, [('GET', 'Bearer fixture-reader', None), ('POST', 'Bearer fixture-agent', 'draft')])

    async def test_human_and_project_write_denied(self):
        calls = []
        async with self.adapter(lambda request: calls.append(request)) as adapter:
            for operation in ('B02', 'B29', 'B20', 'B23', 'candidateProductionPlanReview'):
                with self.assertRaisesRegex(BackendFailure, 'TOOL_NOT_ALLOWED'):
                    await adapter.call(operation, project_id=fixture_input()['project']['project_id'])
        self.assertEqual(calls, [])

    async def test_501_never_falls_back(self):
        calls = []
        def handler(request):
            calls.append(request.method)
            return failure(501, 'FEATURE_DISABLED')
        pid = fixture_input()['project']['project_id']
        async with self.adapter(handler) as adapter:
            with self.assertRaises(BackendFailure) as caught:
                await adapter.call('B35', project_id=pid, key='live-contract',
                    body={'project_id': pid, 'workflow': 'intake', 'mode': 'live', 'prompt_version': 'fixture-v1'})
        self.assertEqual(caught.exception.http_status, 501)
        self.assertEqual(caught.exception.code, 'FEATURE_DISABLED')
        self.assertEqual(calls, ['POST'])

    async def test_write_timeout_unknown_no_retry(self):
        calls = []
        def handler(request):
            calls.append(request.method)
            raise httpx2.ReadTimeout('fixture', request=request)
        pid = fixture_input()['project']['project_id']
        async with self.adapter(handler) as adapter:
            for _ in range(2):
                with self.assertRaises(BackendFailure) as caught:
                    await adapter.call('B35', project_id=pid, key='unknown', body={
                        'project_id': pid, 'workflow': 'intake', 'mode': 'demo', 'prompt_version': 'fixture-v1'})
                self.assertEqual(caught.exception.state, 'OUTCOME_UNKNOWN')
        self.assertEqual(calls, ['POST'])

    async def test_response_schema_mismatch(self):
        async with self.adapter(lambda request: httpx2.Response(200, json={'data': {}})) as adapter:
            pid = fixture_input()['project']['project_id']
            with self.assertRaisesRegex(BackendFailure, 'RESPONSE_CONTRACT_INVALID'):
                await adapter.call('B04', project_id=pid, resource_id=pid)

    async def test_request_revision_and_document_binding(self):
        calls = []
        pid = fixture_input()['project']['project_id']
        async with self.adapter(lambda request: calls.append(request)) as adapter:
            with self.assertRaisesRegex(BackendFailure, 'STALE_REVISION'):
                await adapter.call('B07', project_id=pid, resource_id=pid, key='stale',
                    body={'expected_revision': 1, 'requirements': {'shoot_date': '2026-12-06'}, 'source_email_id': 'SYNTH'}, expected_revision=2)
            with self.assertRaises(BackendFailure):
                await adapter.call('B09', project_id=pid, resource_id='DOC-A', document_version='DOC-B', content_hash='0' * 64)
        self.assertEqual(calls, [])

    async def test_no_network_transport(self):
        with self.assertRaisesRegex(BackendFailure, 'MOCK_TRANSPORT_REQUIRED'):
            CommonBackendAdapter(base_url='https://backend.example.invalid', read_token='fixture-reader',
                agent_token='fixture-agent', project_ids={'SYNTH'}, transport=None)

    async def test_read_retry_bounded(self):
        calls = []
        def handler(request):
            calls.append(request.method)
            return failure(503, 'SERVICE_UNAVAILABLE')
        pid = fixture_input()['project']['project_id']
        async with self.adapter(handler) as adapter:
            with self.assertRaises(BackendFailure):
                await adapter.call('B04', project_id=pid, resource_id=pid)
        self.assertEqual(calls, ['GET', 'GET'])

    async def test_same_key_different_body_conflicts(self):
        pid = fixture_input()['project']['project_id']
        calls = []
        def handler(request):
            calls.append(request.method)
            return failure(409, 'REVIEW_REQUIRED')
        async with self.adapter(handler) as adapter:
            body = {'project_id': pid, 'workflow': 'intake', 'mode': 'demo', 'prompt_version': 'fixture-v1'}
            with self.assertRaises(BackendFailure):
                await adapter.call('B35', project_id=pid, key='conflict', body=body)
            with self.assertRaisesRegex(BackendFailure, 'IDEMPOTENCY_CONFLICT'):
                await adapter.call('B35', project_id=pid, key='conflict', body={**body, 'mode': 'live'})
        self.assertEqual(calls, ['POST'])
