"""Focused synthetic ASGI regression; no Backend, browser, or live workflow."""
import unittest

import httpx2 as httpx

from integration.service import create_app


class BlockingReasonTests(unittest.IsolatedAsyncioTestCase):
    async def result_for(self, payload):
        async def execute(request, *, key):
            return payload
        app = create_app(executor=execute)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://in-process') as client:
            response = await client.post('/agent/v1/runs', json={
                'project_id': 'PRJ-001', 'workflow': 'intake', 'mode': 'demo',
                'expected_project_revision': 1,
            }, headers={'Idempotency-Key': 'v26-reason'})
            self.assertEqual(response.status_code, 202)
            path = response.json()['data']['poll_path']
            result = await client.get(path + '/result')
            self.assertEqual(result.status_code, 200)
            self.assertEqual((await client.post(path + '/retry', json={})).status_code, 409)
            return result.json()['data']

    async def test_known_error_code_reaches_display_without_raw_details(self):
        data = await self.result_for({'state': 'BLOCKED', 'error': 'BACKEND_PLANNING_REQUIRED',
                                      'details': {'token': 'SECRET'}})
        self.assertEqual(data['blocking_reasons'], ['BACKEND_PLANNING_REQUIRED'])
        self.assertEqual(data['workspace']['blocking_reasons'], data['blocking_reasons'])
        self.assertFalse(data['workspace']['human_approval']['approved'])
        self.assertNotIn('SECRET', str(data))

    async def test_known_reason_field_reaches_display(self):
        data = await self.result_for({'state': 'BLOCKED', 'reason': 'MISSING_REQUIREMENTS'})
        self.assertEqual(data['blocking_reasons'], ['MISSING_REQUIREMENTS'])

    async def test_backend_unavailable_code_is_not_relabelled_as_success(self):
        data = await self.result_for({'state': 'BLOCKED', 'error': 'SERVICE_UNAVAILABLE'})
        self.assertEqual(data['state'], 'BLOCKED')
        self.assertEqual(data['blocking_reasons'], ['SERVICE_UNAVAILABLE'])

    async def test_untrusted_codes_and_non_strings_are_redacted(self):
        for value in ('SECRET', 'BACKEND_PLANNING_REQUIRED SECRET', {'code': 'SECRET'}, ['SECRET'], None):
            with self.subTest(value_type=type(value).__name__):
                data = await self.result_for({'state': 'BLOCKED', 'error': value})
                self.assertEqual(data['state'], 'BLOCKED')
                self.assertEqual(data['blocking_reasons'], ['HOST_BLOCKED_REVIEW_REQUIRED'])
                self.assertNotIn('SECRET', str(data))

    async def test_human_gate_retained_even_when_host_reports_error(self):
        for state in ('REVIEW_REQUIRED', 'HUMAN_APPROVAL_REQUIRED'):
            data = await self.result_for({'state': state, 'error': 'SERVICE_UNAVAILABLE'})
            self.assertEqual(data['blocking_reasons'], ['HUMAN_REVIEW_REQUIRED'])
            self.assertFalse(data['workspace']['human_approval']['approved'])
