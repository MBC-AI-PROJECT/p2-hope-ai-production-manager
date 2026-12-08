"""STEP04 mock HTTP contract tests; no Backend module, database or socket use."""
from copy import deepcopy
import json
import unittest
import httpx2
from integration.backend import CommonBackendAdapter, BackendFailure
from integration.host import fixture_input


PID = 'MOCK-PRD-P01-NORMAL'
HASH = 'a' * 64


def success(data, status=200):
    return httpx2.Response(status, json={'data': data, 'meta': {'request_id': 'req_sprint', 'schema_version': '1.1'}})


def receipt(version=1):
    return {'document_version_id': 'DOC-' + str(version), 'project_id': PID, 'target_type': 'ESTIMATE',
            'target_id': 'EST-1', 'target_version': version, 'content_hash': HASH, 'status': 'draft',
            'materialization_status': 'ready', 'pricing_date': '2026-12-06', 'currency': 'KRW',
            'fee_bps': 0, 'tax_bps': 1000, 'subtotal_krw': 1000, 'fee_krw': 0,
            'taxable_krw': 1000, 'tax_krw': 100, 'total_krw': 1100}


def request_body():
    return {'items': [{'rate_id': 'RATE-1', 'rate_version': 1, 'quantity': 1, 'days': 1}],
            'fee_bps': 0, 'tax_bps': 1000, 'evidence_ids': ['EVIDENCE-1']}


class SprintBackendTests(unittest.IsolatedAsyncioTestCase):
    def adapter(self, handler):
        return CommonBackendAdapter(base_url='https://backend.example.invalid', read_token='fixture-reader',
            agent_token='fixture-agent', project_ids={PID}, transport=httpx2.MockTransport(handler))

    async def test_b13_query_and_b21_scope(self):
        seen = []
        def handler(req):
            seen.append((req.url.path, dict(req.url.params), req.headers['Authorization']))
            return success({'items': []} if req.url.path.endswith('/rates') else {'items': [], 'next_cursor': None})
        async with self.adapter(handler) as adapter:
            await adapter.call('B13', project_id=PID, params={'as_of': '2026-12-06', 'kind': 'crew'})
            await adapter.call('B21', project_id=PID, params={'target_type': 'ESTIMATE'})
            for params in ({}, {'as_of': '2026-02-30'}, {'as_of': '2026-12-06', 'unexpected': 1}):
                with self.assertRaises(BackendFailure):
                    await adapter.call('B13', project_id=PID, params=params)
            with self.assertRaises(BackendFailure):
                await adapter.call('B21', project_id=PID, params={'project_id': 'OTHER'})
        self.assertEqual(len(seen), 2)
        self.assertEqual(seen[0][1]['as_of'], '2026-12-06')
        self.assertEqual(seen[1][1]['project_id'], PID)
        self.assertTrue(all(r[2] == 'Bearer fixture-reader' for r in seen))

    async def test_estimate_revision_preflight_and_document_validation(self):
        seen = []
        def handler(req):
            body = json.loads(req.content) if req.content else None
            seen.append((req.method, req.url.path, body, req.headers['Authorization']))
            if req.method == 'GET':
                return success(fixture_input()['project'])
            if req.url.path.endswith('/validations'):
                return success({'validation_id': 'VAL-1', 'result': 'passed', 'errors': []})
            return success(receipt(2 if req.url.path.endswith('/versions') else 1), 201)
        async with self.adapter(handler) as adapter:
            created = await adapter.call('B14', project_id=PID, resource_id=PID, key='create',
                body=request_body(), expected_revision=1)
            self.assertEqual(created['data']['total_krw'], 1100)
            with self.assertRaisesRegex(BackendFailure, 'DOCUMENT_BINDING_REQUIRED'):
                await adapter.call('B15', project_id=PID, resource_id='EST-1', key='wrong-id',
                    body={**request_body(), 'expected_target_version': 1, 'change_reason': 'Synthetic'})
            revised = await adapter.call('B15', project_id=PID, resource_id='DOC-1', key='revise',
                body={**request_body(), 'expected_target_version': 1, 'change_reason': 'Synthetic option B'},
                expected_target_version=1, document_version='DOC-1', content_hash=HASH)
            await adapter.call('B18', project_id=PID, resource_id='DOC-2', key='validate',
                body={'expected_target_version': 2, 'content_hash': HASH}, expected_target_version=2,
                document_version='DOC-2', content_hash=HASH)
            with self.assertRaises(BackendFailure):
                await adapter.call('B18', project_id=PID, resource_id='DOC-2', key='wrong-hash',
                    body={'expected_target_version': 2, 'content_hash': 'b' * 64}, content_hash=HASH)
            with self.assertRaisesRegex(BackendFailure, 'STALE_DOCUMENT_VERSION'):
                await adapter.call('B15', project_id=PID, resource_id='DOC-1', key='old-doc',
                    body={**request_body(), 'expected_target_version': 1, 'change_reason': 'Synthetic'})
        self.assertEqual(len(seen), 4)
        self.assertEqual([s[0] for s in seen], ['GET', 'POST', 'POST', 'POST'])
        self.assertNotIn('expected_revision', seen[1][2])
        self.assertEqual(revised['data']['target_version'], 2)

    async def test_stale_revision_preflight_prevents_mutation(self):
        calls = []
        def handler(req):
            calls.append(req.method)
            return success(fixture_input()['project'])
        async with self.adapter(handler) as adapter:
            with self.assertRaisesRegex(BackendFailure, 'STALE_REVISION'):
                await adapter.call('B14', project_id=PID, resource_id=PID, key='stale',
                    body=request_body(), expected_revision=2)
        self.assertEqual(calls, ['GET'])

    async def test_rag_and_plan_routes_reach_validated_transport(self):
        from pm_orchestrator.contracts import fixture
        plan = fixture('plan_expected.json')
        pid = plan['detail']['data']['project_id']
        calls = []
        def handler(req):
            calls.append(req.url.path)
            if req.url.path.endswith('/rag/search'):
                return httpx2.Response(409, json={'error': {'code': 'REVIEW_REQUIRED', 'message': 'Synthetic', 'details': {}}, 'request_id': 'req_sprint'})
            if req.method == 'POST':return success(plan['detail']['data'] and {k: plan['detail']['data'][k] for k in ('plan_id','plan_version_id','version','content_hash')}, 201)
            if '/production-plans/' in req.url.path:return success(plan['detail']['data'])
            return success({'items': [], 'next_cursor': None})
        async with CommonBackendAdapter(base_url='https://backend.example.invalid', read_token='fixture-reader',
                agent_token='fixture-agent', project_ids={pid}, transport=httpx2.MockTransport(handler)) as adapter:
            with self.assertRaisesRegex(BackendFailure, 'REVIEW_REQUIRED'):
                await adapter.call('B12', project_id=pid, body={'query':'Synthetic production evidence','project_id':pid}, key='rag')
            await adapter.call('candidateProductionPlanSave', project_id=pid, resource_id=pid,
                body=plan['save']['request'], key='plan')
            await adapter.call('candidateProductionPlanList', project_id=pid, resource_id=pid, params={'limit':5})
            await adapter.call('candidateProductionPlanDetail', project_id=pid, resource_id=plan['detail']['data']['plan_version_id'],
                plan_version=plan['detail']['data']['plan_version_id'], content_hash=plan['detail']['data']['content_hash'])
        self.assertEqual(len(calls), 4)

    async def test_response_cross_project_page_is_rejected(self):
        inp = fixture_input(); email = deepcopy(inp['emails'][0]); email['project_id'] = 'OTHER'
        async with self.adapter(lambda req: success({'items': [email], 'next_cursor': None})) as adapter:
            with self.assertRaisesRegex(BackendFailure, 'RESPONSE_PROJECT_MISMATCH'):
                await adapter.call('B06', project_id=PID, resource_id=PID)

    async def test_restart_requires_rehydrate_document_binding(self):
        calls = []
        async with self.adapter(lambda req: calls.append(req)) as fresh:
            with self.assertRaisesRegex(BackendFailure, 'DOCUMENT_BINDING_REQUIRED'):
                await fresh.call('B18', project_id=PID, resource_id='DOC-1', key='after-restart',
                    body={'expected_target_version':1,'content_hash':HASH}, document_version='DOC-1',
                    expected_target_version=1, content_hash=HASH)
        self.assertEqual(calls, [])

    async def test_target_identity_is_scoped_by_project_and_type(self):
        calls = []
        def handler(req):
            calls.append(req.url.path)
            if req.url.path.endswith('/email-drafts'):
                return success({'document_version_id': 'EMAIL-DOC', 'target_type': 'EMAIL',
                    'target_id': 'EST-1', 'target_version': 1, 'content_hash': HASH, 'status': 'draft'}, 201)
            data = receipt(2 if req.url.path.endswith('/versions') else 1)
            other = '/projects/OTHER/' in req.url.path
            data['project_id'] = 'OTHER' if other else PID
            data['document_version_id'] = ('OTHER-' if other else '') + data['document_version_id']
            return success(data, 201)
        async with CommonBackendAdapter(base_url='https://backend.example.invalid', read_token='fixture-reader',
                agent_token='fixture-agent', project_ids={PID, 'OTHER'}, transport=httpx2.MockTransport(handler)) as adapter:
            for pid in (PID, 'OTHER'):
                await adapter.call('B14', project_id=pid, resource_id=pid, key='create', body=request_body())
            await adapter.call('B08', project_id=PID, key='draft', body={'project_id': PID,
                'recipients': ['synthetic@example.invalid'], 'subject': 'Synthetic', 'body': 'Draft',
                'related_estimate_document_id': None})
            with self.assertRaisesRegex(BackendFailure, 'DOCUMENT_TYPE_MISMATCH'):
                await adapter.call('B15', project_id=PID, resource_id='EMAIL-DOC', key='wrong-type',
                    body={**request_body(), 'expected_target_version': 1, 'change_reason': 'Synthetic'})
            revised = await adapter.call('B15', project_id=PID, resource_id='DOC-1', key='revise',
                body={**request_body(), 'expected_target_version': 1, 'change_reason': 'Synthetic'})
            self.assertEqual(revised['data']['target_version'], 2)
            self.assertEqual(len(adapter.targets), 3)
        self.assertEqual(len(calls), 4)

    async def test_b14_rejects_email_receipt_before_binding(self):
        invalid = receipt(); invalid['target_type'] = 'EMAIL'
        async with self.adapter(lambda req: success(invalid, 201)) as adapter:
            with self.assertRaisesRegex(BackendFailure, 'RESPONSE_CONTRACT_INVALID') as caught:
                await adapter.call('B14', project_id=PID, resource_id=PID, key='wrong-type', body=request_body())
            self.assertEqual(caught.exception.state, 'OUTCOME_UNKNOWN')
            self.assertEqual(adapter.documents, {})
