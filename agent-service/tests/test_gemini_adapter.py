"""Offline SDK contract tests. No real client, credentials, or API requests."""
from copy import deepcopy
from types import SimpleNamespace
import unittest

from google.genai import types

from communication_agent import load_package
from gemini_adapter import GeminiAdapter, GeminiError, ExperimentBudget
from harness_context import prepare


def sdk_response(*, name='get_project', call_id='call_project', text=None,
                 finish='STOP', usage=True):
    part = (types.Part(text=text) if text is not None else types.Part(
        function_call=types.FunctionCall(id=call_id, name=name, args={'project_id': 'PRJ-001'}),
        thought_signature=b'sig'))
    return types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(role='model', parts=[part]), finish_reason=finish)],
        usage_metadata=types.GenerateContentResponseUsageMetadata(
            prompt_token_count=100, candidates_token_count=20, thoughts_token_count=10,
            total_token_count=130) if usage else None,
        model_version='gemini-4-hydrogen', response_id='synthetic_sdk_response')


class StubModels:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    async def generate_content(self, **kwargs):
        self.calls.append(deepcopy(kwargs))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


class GeminiAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.request = {'project_id': 'PRJ-001', 'workflow': 'intake', 'mode': 'demo',
                        'expected_project_revision': 1}
        self.context, self.registry = prepare(load_package(), 'normal_inquiry', self.request)

    def adapter(self, replies, **kwargs):
        self.stub = StubModels(replies)
        client = SimpleNamespace(aio=SimpleNamespace(models=self.stub))
        return GeminiAdapter(client=client, offline=True, **kwargs)

    async def call(self, adapter):
        return await adapter.complete(self.context, self.registry.declarations, max_output_tokens=2048)

    async def return_tool(self, call):
        result = await self.registry.invoke(call)
        self.context['messages'].extend([
            {'role': 'assistant', 'call_id': call.call_id, 'name': call.name,
             'arguments': deepcopy(call.arguments)},
            {'role': 'tool', 'call_id': call.call_id, 'name': call.name, 'content': result},
        ])

    async def test_unapproved_live_rejected_before_sdk(self):
        stub = StubModels([sdk_response()])
        client = SimpleNamespace(aio=SimpleNamespace(models=stub))
        adapter = GeminiAdapter(client=client, approved=False, offline=False)
        with self.assertRaises(GeminiError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'LIVE_NOT_APPROVED')
        self.assertEqual(stub.calls, [])

    async def test_manual_tools_and_limits(self):
        adapter = self.adapter([sdk_response()])
        turn = await self.call(adapter)
        config = self.stub.calls[0]['config']
        self.assertTrue(config.automatic_function_calling.disable)
        self.assertFalse(config.automatic_continuation)
        self.assertEqual(config.max_output_tokens, 2048)
        declarations = config.tools[0].function_declarations
        self.assertEqual({d.name for d in declarations}, {'get_project', 'get_project_emails'})
        self.assertIsNone(config.response_json_schema)
        self.assertEqual(turn.calls[0].call_id, 'call_project')
        self.assertEqual(turn.calls[0].arguments, {'project_id': 'PRJ-001'})
        self.assertEqual(adapter.kind, 'sdk_mock')
        self.assertEqual(adapter.request_count, 1)
        self.assertEqual(len(adapter.usage), 1)

    async def test_signature_response_and_call_id_preserved(self):
        first = sdk_response()
        adapter = self.adapter([first, sdk_response(name='get_project_emails', call_id='call_emails')])
        turn = await self.call(adapter)
        await self.return_tool(turn.calls[0])
        await self.call(adapter)
        contents = self.stub.calls[1]['contents']
        model_content = next(c for c in contents if c.role == 'model')
        self.assertEqual(model_content, first.candidates[0].content)
        self.assertEqual(model_content.parts[0].thought_signature, b'sig')
        responses = [p.function_response for c in contents for p in c.parts if p.function_response]
        self.assertEqual(len(responses), 1)
        self.assertEqual(responses[0].id, 'call_project')
        self.assertEqual(responses[0].name, 'get_project')
        self.assertEqual(responses[0].response['data']['project_id'], 'PRJ-001')
        self.assertEqual(adapter.responses[0], first)

    async def test_final_phase_schema_without_tools(self):
        adapter = self.adapter([sdk_response(),
            sdk_response(name='get_project_emails', call_id='call_emails'), sdk_response(text='{}')])
        for _ in range(2):
            turn = await self.call(adapter)
            await self.return_tool(turn.calls[0])
        final = await self.call(adapter)
        config = self.stub.calls[2]['config']
        self.assertFalse(config.tools)
        self.assertEqual(config.response_mime_type, 'application/json')
        self.assertIsNotNone(config.response_json_schema)
        self.assertEqual(final.final, '{}')
        self.assertEqual(final.calls, [])

    async def test_missing_call_id_rejected(self):
        adapter = self.adapter([sdk_response(call_id=None)])
        with self.assertRaises(GeminiError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'CALL_ID_MISSING')

    async def test_truncation_rejected(self):
        adapter = self.adapter([sdk_response(text='{', finish='MAX_TOKENS')])
        with self.assertRaises(GeminiError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'MODEL_INCOMPLETE')

    async def test_missing_usage_rejected(self):
        adapter = self.adapter([sdk_response(usage=False)])
        with self.assertRaises(GeminiError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'USAGE_UNAVAILABLE')

    async def test_sdk_exception_has_no_retry_or_fallback(self):
        adapter = self.adapter([RuntimeError('SECRET_CANARY')])
        with self.assertRaises(GeminiError) as error:
            await self.call(adapter)
        self.assertNotIn('SECRET_CANARY', str(error.exception))
        self.assertEqual(len(self.stub.calls), 1)

    async def test_shared_request_budget(self):
        budget = ExperimentBudget(max_requests=1, max_usd=2.5)
        first = self.adapter([sdk_response()], budget=budget)
        await self.call(first)
        second = self.adapter([sdk_response()], budget=budget)
        with self.assertRaises(GeminiError):
            await self.call(second)
        self.assertEqual(self.stub.calls, [])
        self.assertEqual(budget.requests, 1)

    async def test_cost_budget_denies_before_sdk(self):
        budget = ExperimentBudget(max_requests=20, max_usd=0.000001)
        adapter = self.adapter([sdk_response()], budget=budget)
        with self.assertRaises(GeminiError):
            await self.call(adapter)
        self.assertEqual(self.stub.calls, [])

    async def test_mismatched_tool_response_id_rejected(self):
        adapter = self.adapter([sdk_response(), sdk_response(text='{}')])
        turn = await self.call(adapter)
        await self.return_tool(turn.calls[0])
        self.context['messages'][-1]['call_id'] = 'other_call'
        with self.assertRaises(GeminiError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'CALL_ID_MISMATCH')
        self.assertEqual(len(self.stub.calls), 1)

    async def test_usage_limit_halts_shared_budget(self):
        response = sdk_response()
        response.usage_metadata.thoughts_token_count = 2048
        budget = ExperimentBudget()
        adapter = self.adapter([response], budget=budget)
        with self.assertRaises(GeminiError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'USAGE_BOUND_EXCEEDED')
        self.assertTrue(budget.halted)
        self.assertGreater(budget.reserved_usd, 0)

    async def test_safety_finish_is_not_success(self):
        adapter = self.adapter([sdk_response(text='blocked', finish='SAFETY')])
        with self.assertRaises(GeminiError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'MODEL_INCOMPLETE')

    async def test_continuation_requires_explicit_new_request(self):
        adapter = self.adapter([sdk_response(text='partial', finish='CONTINUATION')])
        with self.assertRaises(GeminiError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'MODEL_INCOMPLETE')
        self.assertEqual(len(self.stub.calls), 1)
        self.assertFalse(self.stub.calls[0]['config'].automatic_continuation)


if __name__ == '__main__':
    unittest.main()
