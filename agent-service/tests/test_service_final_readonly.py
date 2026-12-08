"""ASGI wiring with recorded DTOs over MockTransport, never live HTTP evidence."""
from copy import deepcopy
import unittest
import httpx2 as httpx
from test_final_readonly_flow import inputs
from integration.service_final_readonly import create_final_readonly_app, APPROVAL_REFERENCE, EXECUTION_SCOPE


class FinalServiceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.args = inputs()
        self.args.pop('principal')
        self.calls = []
        self.fault = None
        saved = self.args['approved']
        def handler(request):
            self.calls.append((request.method, request.url.path))
            if self.fault == 'timeout':
                raise httpx.ReadTimeout('test timeout')
            path = request.url.path
            if path.endswith('/approvals'):
                data = {'items': [deepcopy(saved['approval'])], 'next_cursor': None}
                if self.fault == 'approval':
                    data['items'][0]['approval_status'] = 'pending'
            elif path.endswith('/estimates'):
                data = {'items': [deepcopy(saved['estimate'])], 'next_cursor': None}
            elif path.endswith('/PRJ-001'):
                data = deepcopy(saved['project'])
            else:
                data = deepcopy(saved['estimate'])
            return httpx.Response(200, json={'data': data, 'meta': {'request_id': 'req-test', 'schema_version': '1.1'}})
        self.token = 'test-final-client-' + 'x' * 40
        self.app = create_final_readonly_app(read_token='test-reader', client_token=self.token,
            approval_reference=APPROVAL_REFERENCE, flow_inputs=self.args, transport=httpx.MockTransport(handler))
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url='http://test')

    async def asyncTearDown(self):
        await self.client.aclose()

    async def run_request(self, key='run', authorized=True):
        headers = {'Idempotency-Key': key}
        if authorized:
            headers['Authorization'] = 'Bearer ' + self.token
        start = await self.client.post('/agent/v1/runs', headers=headers, json={
            'project_id': 'PRJ-001', 'workflow': 'intake', 'mode': 'live', 'expected_project_revision': 4})
        if start.status_code != 202:
            return start
        return await self.client.get(start.json()['data']['poll_path'] + '/result', headers=headers)

    async def test_g01_fresh_reads_local_flow_and_scoped_result(self):
        result = await self.run_request()
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()['data']['state'], 'REVIEW_REQUIRED', self.app.last_result)
        self.assertEqual(result.headers['x-p2-execution-scope'], EXECUTION_SCOPE.decode())
        self.assertEqual(self.app.last_result['fresh_gets'], ['B04', 'B17', 'B21', 'B16'])
        self.assertEqual(len(self.app.last_result['flow']['function_calls']), 3)
        self.assertTrue(all(method == 'GET' for method, _ in self.calls))
        self.assertFalse(result.json()['data']['workspace']['human_approval']['approved'])
        await self.run_request()
        self.assertEqual(len(self.calls), 4)

    async def test_stale_approval_blocks_before_pm(self):
        self.fault = 'approval'
        response = await self.run_request()
        self.assertEqual(response.json()['data']['state'], 'BLOCKED')
        self.assertNotIn('flow', self.app.last_result)

    async def test_timeout_blocks_no_write(self):
        self.fault = 'timeout'
        response = await self.run_request()
        self.assertEqual(response.json()['data']['state'], 'BLOCKED')
        self.assertNotIn('flow', self.app.last_result)
        self.assertTrue(all(method == 'GET' for method, _ in self.calls))

    async def test_unauthorized_no_backend_calls(self):
        self.assertEqual((await self.run_request(authorized=False)).status_code, 401)
        self.assertEqual(self.calls, [])


if __name__ == '__main__':
    unittest.main()
