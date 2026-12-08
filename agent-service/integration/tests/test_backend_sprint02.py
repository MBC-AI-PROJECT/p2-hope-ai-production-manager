import unittest
import httpx2
from integration import backend
from integration.host import fixture_input


class Ledger:
    def __init__(self):
        self.entries = {}

    def reserve(self, key, digest):
        if key in self.entries:
            return False
        self.entries[key] = digest
        return True


class HTTPActivationTests(unittest.IsolatedAsyncioTestCase):
    def options(self, handler, **kw):
        pid = fixture_input()['project']['project_id']
        grant = backend.HTTPActivationGrant(base_url='https://backend.example.invalid',
            project_ids=frozenset({pid}), read_operations=frozenset({'B04'}),
            write_operations=frozenset({'B35'}), approval_reference='synthetic-approval')
        return dict(base_url=grant.base_url, project_ids={pid}, read_token='reader-test',
            agent_token='agent-test', transport=httpx2.MockTransport(handler), mode='http',
            activation=grant, **kw)

    async def test_http_requires_explicit_activation(self):
        with self.assertRaisesRegex(backend.BackendFailure, 'HTTP_ACTIVATION_REQUIRED'):
            backend.CommonBackendAdapter(base_url='https://backend.example.invalid',
                project_ids={'SYNTH'}, read_token='reader', agent_token='agent',
                mode='http', transport=httpx2.MockTransport(lambda r: None))

    async def test_url_scope_and_operation_scope_fail_before_transport(self):
        calls = []
        opts = self.options(lambda r: calls.append(r))
        opts['base_url'] = 'https://other.example.invalid'
        with self.assertRaisesRegex(backend.BackendFailure, 'HTTP_URL_NOT_APPROVED'):
            backend.CommonBackendAdapter(**opts)
        async with backend.CommonBackendAdapter(**self.options(lambda r: calls.append(r))) as adapter:
            for operation in ('B06', 'B08', 'B29', 'B20', 'B23', 'B26'):
                with self.assertRaises(backend.BackendFailure):
                    await adapter.call(operation, project_id=next(iter(adapter.projects)))
        self.assertEqual(calls, [])

    async def test_reader_retries_and_uses_only_reader_credential(self):
        calls = []
        def handler(request):
            calls.append(request)
            if len(calls) == 1:
                raise httpx2.ReadTimeout('synthetic')
            return httpx2.Response(200, json={'data': fixture_input()['project'],
                'meta': {'request_id': 'req_test', 'schema_version': '1.1'}})
        async with backend.CommonBackendAdapter(**self.options(handler)) as adapter:
            pid = next(iter(adapter.projects))
            await adapter.call('B04', project_id=pid, resource_id=pid)
            self.assertTrue(all(e['transport'] == 'in_process_http' for e in adapter.events))
        self.assertEqual(len(calls), 2)
        self.assertTrue(all(r.headers['Authorization'] == 'Bearer reader-test' for r in calls))

    async def test_unknown_write_never_replayed_across_adapter_restart(self):
        calls = []
        ledger = Ledger()
        def handler(request):
            calls.append(request)
            raise httpx2.ReadTimeout('synthetic')
        for restart in range(2):
            async with backend.CommonBackendAdapter(**self.options(handler, recovery_ledger=ledger)) as adapter:
                pid = next(iter(adapter.projects))
                with self.assertRaises(backend.BackendFailure) as caught:
                    await adapter.call('B35', project_id=pid, key='unknown', body={
                        'project_id': pid, 'workflow': 'intake', 'mode': 'demo', 'prompt_version': 'fixture-v1'})
                self.assertEqual(caught.exception.state, 'OUTCOME_UNKNOWN')
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].headers['Authorization'], 'Bearer agent-test')

    async def test_write_without_recovery_ledger_is_blocked(self):
        calls = []
        async with backend.CommonBackendAdapter(**self.options(lambda r: calls.append(r))) as adapter:
            pid = next(iter(adapter.projects))
            with self.assertRaisesRegex(backend.BackendFailure, 'RECOVERY_LEDGER_REQUIRED'):
                await adapter.call('B35', project_id=pid, key='key', body={
                    'project_id': pid, 'workflow': 'intake', 'mode': 'demo', 'prompt_version': 'fixture-v1'})
        self.assertEqual(calls, [])

    async def test_health_read_requires_scope_and_validates_contract(self):
        from dataclasses import replace
        calls = []
        def handler(request):
            calls.append(request)
            return httpx2.Response(200, json={'data': {'status': 'bad'}, 'meta': {'request_id': 'req_health', 'schema_version': '1.1'}})
        opts = self.options(handler)
        opts['activation'] = replace(opts['activation'], read_operations=frozenset({'B41'}))
        async with backend.CommonBackendAdapter(**opts) as adapter:
            with self.assertRaisesRegex(backend.BackendFailure, 'RESPONSE_CONTRACT_INVALID'):
                await adapter.call('B41', project_id=next(iter(adapter.projects)))
        self.assertEqual(calls[0].url.path, '/api/v1/health')

    async def test_revision_preflight_needs_its_own_read_scope(self):
        from dataclasses import replace
        calls = []
        opts = self.options(lambda r: calls.append(r), recovery_ledger=Ledger())
        opts['activation'] = replace(opts['activation'], read_operations=frozenset())
        async with backend.CommonBackendAdapter(**opts) as adapter:
            pid = next(iter(adapter.projects))
            with self.assertRaisesRegex(backend.BackendFailure, 'HTTP_OPERATION_NOT_APPROVED'):
                await adapter.call('B35', project_id=pid, key='revision', expected_revision=1,
                    body={'project_id': pid, 'workflow': 'intake', 'mode': 'demo', 'prompt_version': 'fixture-v1'})
        self.assertEqual(calls, [])


    async def test_project_estimates_read_is_scoped_to_project_route(self):
        from dataclasses import replace
        calls = []
        def handler(request):
            calls.append(request)
            return httpx2.Response(200, json={'data': {'items': [], 'next_cursor': None},
                'meta': {'request_id': 'req_estimates', 'schema_version': '1.1'}})
        opts = self.options(handler)
        opts['activation'] = replace(opts['activation'], read_operations=frozenset({'B16'}))
        async with backend.CommonBackendAdapter(**opts) as adapter:
            pid = next(iter(adapter.projects))
            result = await adapter.call('B16', project_id=pid, resource_id=pid, params={'limit':100})
            self.assertEqual(result['data']['items'], [])
            with self.assertRaisesRegex(backend.BackendFailure, 'PROJECT_MISMATCH'):
                await adapter.call('B16', project_id=pid, resource_id='OTHER')
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].url.path, '/api/v1/projects/' + pid + '/estimates')
        self.assertEqual(calls[0].headers['Authorization'], 'Bearer reader-test')

    async def test_equivalent_origin_cannot_bypass_restart_reservation(self):
        from dataclasses import replace
        ledger = Ledger()
        calls = []
        def handler(request):
            calls.append(request)
            raise httpx2.ReadTimeout('synthetic')
        for origin in ('https://backend.example.invalid', 'https://BACKEND.example.invalid:443/'):
            opts = self.options(handler, recovery_ledger=ledger)
            opts['base_url'] = origin
            opts['activation'] = replace(opts['activation'], base_url=origin)
            async with backend.CommonBackendAdapter(**opts) as adapter:
                pid = next(iter(adapter.projects))
                with self.assertRaises(backend.BackendFailure) as caught:
                    await adapter.call('B35', project_id=pid, key='same-write', body={
                        'project_id': pid, 'workflow': 'intake', 'mode': 'demo', 'prompt_version': 'fixture-v1'})
                self.assertEqual(caught.exception.state, 'OUTCOME_UNKNOWN')
        self.assertEqual(len(calls), 1)
