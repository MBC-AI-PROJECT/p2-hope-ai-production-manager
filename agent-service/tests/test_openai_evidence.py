"""Safe provider evidence and tool-result submission records; no paid API calls."""
import json
from types import SimpleNamespace
import unittest

from gemini_experiment import build_case
from openai_adapter import OpenAIAdapter, OpenAIError
from test_openai_adapter import StubResponses, sdk_response


class OpenAIEvidenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_actual_model_and_submitted_tool_ids_are_recorded(self):
        context, registry = build_case('A-normal')
        first, second = sdk_response(), sdk_response(name='get_project_emails', call_id='email_call')
        first.model = 'gpt-6.1-terra-synthetic-snapshot'
        first._request_id = 'req_synthetic'
        stub = StubResponses([first, second])
        adapter = OpenAIAdapter(client=SimpleNamespace(responses=stub), offline=True)
        turn = await adapter.complete(context, registry.declarations, max_output_tokens=2048)
        call = turn.calls[0]
        result = await registry.invoke(call)
        context['messages'].extend([
            {'role': 'assistant', 'name': call.name, 'call_id': call.call_id, 'arguments': call.arguments},
            {'role': 'tool', 'name': call.name, 'call_id': call.call_id, 'content': result},
        ])
        await adapter.complete(context, registry.declarations, max_output_tokens=2048)
        meta = adapter.request_metadata
        self.assertEqual(meta[0]['response_model'], 'gpt-6.1-terra-synthetic-snapshot')
        self.assertEqual(meta[0]['requested_model'], 'gpt-6.1-terra')
        self.assertEqual(meta[0]['request_id'], 'req_synthetic')
        self.assertEqual(meta[0]['response_id'], 'resp_synthetic')
        self.assertEqual(meta[0]['tool_result_call_ids_in_request'], [])
        self.assertEqual(meta[1]['tool_result_call_ids_in_request'], ['call_project'])
        self.assertEqual(meta[1]['response_status'], 'completed')
        self.assertGreaterEqual(meta[1]['elapsed_ms'], 0)
        serialized = json.dumps(meta)
        self.assertNotIn('opaque-test-reasoning', serialized)
        self.assertNotIn('extracted_requirements', serialized)

    async def test_transport_error_records_attempt_not_success(self):
        context, registry = build_case('A-normal')
        adapter = OpenAIAdapter(client=SimpleNamespace(responses=StubResponses([RuntimeError('SECRET_CANARY')])), offline=True)
        with self.assertRaises(OpenAIError):
            await adapter.complete(context, registry.declarations, max_output_tokens=2048)
        self.assertEqual(adapter.request_metadata[0]['response_status'], 'transport_error')
        self.assertIsNone(adapter.request_metadata[0]['response_model'])
        self.assertNotIn('SECRET_CANARY', json.dumps(adapter.request_metadata))
