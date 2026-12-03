"""Pinned SDK HTTP serialization tests using an in-memory HTTPX2 transport only."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import httpx2

from communication_agent import load_package
from communication_harness import Harness
from gemini_experiment import build_case, assess, CASES
from harness_context import prepare
from model_adapter import FakeInquiryModel
from openai_adapter import OpenAIAdapter, OpenAIError, ExperimentBudget, create_client
from test_openai_adapter import sdk_response, StubResponses


class OpenAITransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_sdk_serializes_standard_stateless_request_without_network(self):
        received = []
        def handle(request):
            received.append(request)
            return httpx2.Response(200, json=sdk_response().model_dump(mode='json', exclude_none=True))
        transport = httpx2.AsyncClient(transport=httpx2.MockTransport(handle), trust_env=False, follow_redirects=False)
        with patch('openai_adapter.DefaultAsyncHttpx2Client', return_value=transport) as factory:
            client = create_client('offline-placeholder-not-a-key', approved=True)
        try:
            self.assertEqual(client.max_retries, 0)
            self.assertEqual(client.timeout, 15)
            factory.assert_called_once_with(trust_env=False, follow_redirects=False, timeout=15)
            context, registry = prepare(load_package(), 'normal_inquiry', {
                'project_id': 'PRJ-001', 'workflow': 'intake', 'mode': 'demo', 'expected_project_revision': 1})
            # This SDK is backed exclusively by MockTransport; wrap to label it an offline test.
            adapter = OpenAIAdapter(client=SimpleNamespace(responses=client.responses), offline=True)
            turn = await adapter.complete(context, registry.declarations, max_output_tokens=2048)
            self.assertEqual(turn.calls[0].call_id, 'call_project')
            self.assertEqual(len(received), 1)
            request = received[0]
            self.assertEqual(str(request.url), 'https://api.openai.com/v1/responses')
            body = json.loads(request.content)
            self.assertEqual(body['service_tier'], 'default')
            self.assertEqual(body['prompt_cache_options'], {'mode': 'explicit'})
            self.assertFalse(body['store'])
            self.assertEqual(body['text']['format']['type'], 'json_schema')
            self.assertNotIn('offline-placeholder-not-a-key', request.content.decode())
        finally:
            await client.close()

    async def test_real_sdk_429_is_one_attempt_and_redacted(self):
        requests = []
        def handle(request):
            requests.append(request)
            return httpx2.Response(429, json={'error': {'message': 'SECRET_CANARY', 'type': 'rate_limit', 'code': 'rate_limit'}},
                                   headers={'retry-after': '0'})
        transport = httpx2.AsyncClient(transport=httpx2.MockTransport(handle), trust_env=False)
        with patch('openai_adapter.DefaultAsyncHttpx2Client', return_value=transport):
            client = create_client('offline-placeholder-not-a-key', approved=True)
        try:
            context, registry = prepare(load_package(), 'normal_inquiry', {
                'project_id': 'PRJ-001', 'workflow': 'intake', 'mode': 'demo', 'expected_project_revision': 1})
            adapter = OpenAIAdapter(client=SimpleNamespace(responses=client.responses), offline=True)
            with self.assertRaises(OpenAIError) as error:
                await adapter.complete(context, registry.declarations, max_output_tokens=2048)
            self.assertEqual(error.exception.code, 'MODEL_TRANSPORT_ERROR')
            self.assertNotIn('SECRET_CANARY', str(error.exception))
            self.assertEqual(len(requests), 1)
            self.assertTrue(adapter.budget.halted)
        finally:
            await client.close()

    async def test_factory_approval_and_actual_sdk_offline_label_guard(self):
        with self.assertRaises(OpenAIError):
            create_client('offline-placeholder-not-a-key', approved=False)
        client = create_client('offline-placeholder-not-a-key', approved=True)
        try:
            with self.assertRaises(OpenAIError) as error:
                OpenAIAdapter(client=client, offline=True)
            self.assertEqual(error.exception.code, 'REAL_CLIENT_IN_OFFLINE_MODE')
        finally:
            await client.close()

    async def test_five_synthetic_cases_fit_shared_reservation_with_stub_responses(self):
        budget = ExperimentBudget()
        for case in CASES:
            context, registry = build_case(case)
            project_id = context['request']['project_id']
            arguments = json.dumps({'project_id': project_id})
            replies = [sdk_response(arguments=arguments),
                       sdk_response(name='get_project_emails', call_id='call_email', arguments=arguments)]
            if case in ('A-normal', 'B-missing'):
                fake_context, fake_registry = build_case(case)
                fake = await Harness(FakeInquiryModel(), fake_registry).run(fake_context)
                answer = {key: fake['data'][key] for key in ('analysis_result', 'draft_preview')}
                replies.append(sdk_response(text=json.dumps(answer, ensure_ascii=False)))
            adapter = OpenAIAdapter(client=SimpleNamespace(responses=StubResponses(replies)), offline=True, budget=budget)
            result = await Harness(adapter, registry).run(context)
            self.assertEqual(assess(case, result)['status'], 'PASS', (case, result.get('error')))
        self.assertEqual(budget.requests, 11)
        self.assertLessEqual(float(budget.reserved_usd), .50)
        self.assertFalse(budget.halted)
