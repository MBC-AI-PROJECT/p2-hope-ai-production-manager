"""Offline Responses SDK contract tests; no real credentials or model requests."""
from copy import deepcopy
import json
from types import SimpleNamespace
import unittest

from jsonschema import Draft202012Validator

from openai.types.responses import (Response, ResponseFunctionToolCall, ResponseOutputMessage,
                                    ResponseOutputRefusal, ResponseOutputText, ResponseReasoningItem)
from openai.types.responses.response_usage import ResponseUsage, InputTokensDetails, OutputTokensDetails

from communication_agent import load_package
from communication_harness import Harness
from gemini_experiment import build_case
from harness_context import prepare
from model_adapter import FakeInquiryModel
from openai_adapter import OpenAIAdapter, OpenAIError, ExperimentBudget


def sdk_response(*, name='get_project', call_id='call_project', text=None,
                 status='completed', usage=True, tier='default', arguments=None, refusal=False):
    if text is not None or refusal:
        content = [ResponseOutputRefusal(type='refusal', refusal='synthetic refusal')] if refusal else [
            ResponseOutputText(type='output_text', text=text, annotations=[])]
        output = [ResponseOutputMessage(id='msg_test', type='message', role='assistant',
                                        status='completed', phase='final_answer', content=content)]
    else:
        output = [
            ResponseReasoningItem(id='rs_test', type='reasoning', summary=[], encrypted_content='opaque-test-reasoning'),
            ResponseFunctionToolCall(id='fc_item_distinct_from_call_id', type='function_call',
                name=name, call_id=call_id, arguments=arguments if arguments is not None else '{"project_id":"PRJ-001"}',
                status='completed'),
        ]
    token_usage = ResponseUsage(input_tokens=100, output_tokens=20, total_tokens=120,
        input_tokens_details=InputTokensDetails(cached_tokens=0, cache_write_tokens=0),
        output_tokens_details=OutputTokensDetails(reasoning_tokens=10)) if usage else None
    return Response.model_construct(id='resp_synthetic', object='response', created_at=0, model='gpt-6.1-terra',
                                    status=status, output=output, usage=token_usage, service_tier=tier,
                                    error=None, incomplete_details=None)


class StubResponses:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    async def create(self, **kwargs):
        self.calls.append(deepcopy(kwargs))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def as_dict(item):
    return item if isinstance(item, dict) else item.model_dump(mode='json', exclude_none=True)


class OpenAIAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.request = {'project_id': 'PRJ-001', 'workflow': 'intake', 'mode': 'demo',
                        'expected_project_revision': 1}
        self.context, self.registry = prepare(load_package(), 'normal_inquiry', self.request)

    def adapter(self, replies, **kwargs):
        self.stub = StubResponses(replies)
        return OpenAIAdapter(client=SimpleNamespace(responses=self.stub), offline=True, **kwargs)

    async def call(self, adapter):
        return await adapter.complete(self.context, self.registry.declarations, max_output_tokens=2048)

    async def return_tool(self, call):
        result = await self.registry.invoke(call)
        self.context['messages'].extend([
            {'role': 'assistant', 'call_id': call.call_id, 'name': call.name, 'arguments': deepcopy(call.arguments)},
            {'role': 'tool', 'call_id': call.call_id, 'name': call.name, 'content': result},
        ])

    async def test_unapproved_live_never_invokes_sdk(self):
        stub = StubResponses([sdk_response()])
        adapter = OpenAIAdapter(client=SimpleNamespace(responses=stub), approved=False)
        with self.assertRaises(OpenAIError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'LIVE_NOT_APPROVED')
        self.assertEqual(stub.calls, [])

    async def test_standard_manual_tools_and_output_limits(self):
        adapter = self.adapter([sdk_response()])
        turn = await self.call(adapter)
        request = self.stub.calls[0]
        self.assertEqual(request['model'], 'gpt-6.1-terra')
        self.assertEqual(request['service_tier'], 'default')
        self.assertFalse(request['store'])
        self.assertIn('reasoning.encrypted_content', request['include'])
        self.assertEqual(request['max_output_tokens'], 2048)
        self.assertEqual(request['reasoning']['effort'], 'low')
        self.assertEqual(request['prompt_cache_options'], {'mode': 'explicit'})
        self.assertFalse(request.get('stream', False))
        self.assertFalse(request.get('background', False))
        self.assertEqual({t['name'] for t in request['tools']}, {'get_project', 'get_project_emails'})
        for tool in request['tools']:
            self.assertEqual(tool['type'], 'function')
            self.assertTrue(tool['strict'])
            self.assertFalse(tool['parameters']['additionalProperties'])
        self.assertEqual(request['text']['format']['type'], 'json_schema')
        self.assertTrue(request['text']['format']['strict'])
        self.assertEqual(turn.calls[0].call_id, 'call_project')
        self.assertEqual(adapter.provider, 'openai')
        self.assertEqual(adapter.kind, 'sdk_mock')

    async def test_full_reasoning_and_function_call_id_preserved(self):
        first = sdk_response()
        adapter = self.adapter([first, sdk_response(name='get_project_emails', call_id='call_emails')])
        turn = await self.call(adapter)
        await self.return_tool(turn.calls[0])
        await self.call(adapter)
        history = [as_dict(item) for item in self.stub.calls[1]['input']]
        reasoning = next(item for item in history if item.get('type') == 'reasoning')
        self.assertEqual(reasoning, as_dict(first.output[0]))
        outputs = [item for item in history if item.get('type') == 'function_call_output']
        self.assertEqual(outputs[0]['call_id'], 'call_project')
        self.assertNotEqual(outputs[0]['call_id'], first.output[1].id)
        self.assertEqual(json.loads(outputs[0]['output'])['data']['project_id'], 'PRJ-001')
        self.assertEqual(adapter.responses[0], first)

    async def test_final_schema_and_tools_stable_with_tool_choice_none(self):
        adapter = self.adapter([sdk_response(), sdk_response(name='get_project_emails', call_id='call_emails'),
                                sdk_response(text='{}')])
        for _ in range(2):
            turn = await self.call(adapter)
            await self.return_tool(turn.calls[0])
        final = await self.call(adapter)
        first, last = self.stub.calls[0], self.stub.calls[2]
        self.assertEqual(first['tools'], last['tools'])
        self.assertEqual(first['text'], last['text'])
        self.assertEqual(last['tool_choice'], 'none')
        self.assertEqual(final.final, '{}')
        self.assertEqual(final.calls, [])

    async def test_provider_schema_is_valid_and_objects_are_strict(self):
        adapter = self.adapter([sdk_response()])
        await self.call(adapter)
        schema = self.stub.calls[0]['text']['format']['schema']
        Draft202012Validator.check_schema(schema)
        def check(node):
            if isinstance(node, dict):
                if node.get('type') == 'object':
                    self.assertFalse(node['additionalProperties'])
                    self.assertEqual(set(node['required']), set(node['properties']))
                for value in node.values():
                    check(value)
            elif isinstance(node, list):
                for value in node:
                    check(value)
        check(schema)

    async def test_saved_fixture_answer_never_enters_sdk_input(self):
        package = load_package()
        package['scenarios']['normal_inquiry']['view_model']['draft_preview']['body'] = 'EXPECTED_ANSWER_CANARY'
        self.context, self.registry = prepare(package, 'normal_inquiry', self.request)
        adapter = self.adapter([sdk_response(), sdk_response(name='get_project_emails', call_id='call_emails')])
        turn = await self.call(adapter)
        await self.return_tool(turn.calls[0])
        await self.call(adapter)
        self.assertNotIn('EXPECTED_ANSWER_CANARY', repr(self.stub.calls))

    async def test_malformed_tool_arguments_rejected(self):
        for arguments in ('{', '[]', '{"project_id":"PRJ-001","project_id":"OTHER"}', '{"project_id":NaN}'):
            with self.subTest(arguments=arguments):
                adapter = self.adapter([sdk_response(arguments=arguments)])
                with self.assertRaises(OpenAIError) as error:
                    await self.call(adapter)
                self.assertEqual(error.exception.code, 'TOOL_ARGUMENTS_INVALID')

    async def test_missing_call_id_rejected(self):
        adapter = self.adapter([sdk_response(call_id='')])
        with self.assertRaises(OpenAIError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'CALL_ID_MISSING')

    async def test_mismatched_tool_result_stops_before_next_request(self):
        adapter = self.adapter([sdk_response(), sdk_response(text='{}')])
        turn = await self.call(adapter)
        await self.return_tool(turn.calls[0])
        self.context['messages'][-1]['call_id'] = 'unrelated'
        with self.assertRaises(OpenAIError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'CALL_ID_MISMATCH')
        self.assertEqual(len(self.stub.calls), 1)

    async def test_refusal_is_not_success(self):
        adapter = self.adapter([sdk_response(refusal=True)])
        with self.assertRaises(OpenAIError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'MODEL_REFUSAL')

    async def test_incomplete_is_not_success(self):
        adapter = self.adapter([sdk_response(text='{', status='incomplete')])
        with self.assertRaises(OpenAIError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'MODEL_INCOMPLETE')
        self.assertEqual(len(self.stub.calls), 1)

    async def test_commentary_is_preserved_but_only_final_answer_returned(self):
        reply = sdk_response(text='{}')
        commentary = ResponseOutputMessage(id='msg_commentary', type='message', role='assistant',
            status='completed', phase='commentary', content=[
                ResponseOutputText(type='output_text', text='Preparing the result.', annotations=[])])
        reply.output.insert(0, commentary)
        adapter = self.adapter([reply])
        final = await self.call(adapter)
        self.assertEqual(final.final, '{}')
        messages = [as_dict(item) for item in adapter.history if as_dict(item).get('type') == 'message']
        self.assertEqual([item['phase'] for item in messages], ['commentary', 'final_answer'])
        self.assertEqual(messages[0]['content'][0]['text'], 'Preparing the result.')

    async def test_commentary_only_response_is_incomplete(self):
        reply = sdk_response(text='Preparing the result.')
        reply.output[0].phase = 'commentary'
        adapter = self.adapter([reply])
        with self.assertRaises(OpenAIError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'MODEL_INCOMPLETE')

    async def test_missing_usage_halts_budget(self):
        adapter = self.adapter([sdk_response(usage=False)])
        with self.assertRaises(OpenAIError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'USAGE_UNAVAILABLE')
        self.assertTrue(adapter.budget.halted)

    async def test_missing_usage_details_cannot_be_assumed_zero(self):
        for missing in ('input_details', 'output_details', 'cache_write_tokens'):
            with self.subTest(missing=missing):
                reply = sdk_response()
                if missing == 'input_details':
                    reply.usage.input_tokens_details = None
                elif missing == 'output_details':
                    reply.usage.output_tokens_details = None
                else:
                    reply.usage.input_tokens_details = InputTokensDetails.model_construct(cached_tokens=0)
                adapter = self.adapter([reply])
                with self.assertRaises(OpenAIError) as error:
                    await self.call(adapter)
                self.assertEqual(error.exception.code, 'USAGE_UNAVAILABLE')
                self.assertTrue(adapter.budget.halted)

    async def test_wrong_service_tier_halts_experiment(self):
        adapter = self.adapter([sdk_response(tier='priority')])
        with self.assertRaises(OpenAIError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'SERVICE_TIER_INVALID')
        self.assertTrue(adapter.budget.halted)

    async def test_nonstandard_pricing_is_not_reported_verified(self):
        for tier, writes, code in [('priority', 0, 'SERVICE_TIER_INVALID'),
                                   ('default', 10, 'CACHE_POLICY_INVALID')]:
            with self.subTest(tier=tier, cache_writes=writes):
                reply = sdk_response(tier=tier)
                reply.usage.input_tokens_details.cache_write_tokens = writes
                adapter = self.adapter([reply])
                with self.assertRaises(OpenAIError) as error:
                    await self.call(adapter)
                self.assertEqual(error.exception.code, code)
                self.assertTrue(adapter.budget.halted)
                self.assertFalse(adapter.usage[-1]['pricing_verified'])

    async def test_reasoning_is_already_part_of_output_tokens(self):
        reply = sdk_response()
        reply.usage.output_tokens = 2000
        reply.usage.output_tokens_details.reasoning_tokens = 1900
        reply.usage.total_tokens = 2100
        adapter = self.adapter([reply])
        await self.call(adapter)
        self.assertFalse(adapter.budget.halted)
        self.assertAlmostEqual(adapter.usage[0]['estimated_usd'], 100 * .000001 + 2000 * .000005)

    async def test_shared_request_budget_stops_before_sdk(self):
        budget = ExperimentBudget(max_requests=1, max_usd=.5)
        first = self.adapter([sdk_response()], budget=budget)
        await self.call(first)
        second = self.adapter([sdk_response()], budget=budget)
        with self.assertRaises(OpenAIError) as error:
            await self.call(second)
        self.assertEqual(error.exception.code, 'COST_OR_CALL_LIMIT')
        self.assertEqual(self.stub.calls, [])

    async def test_cost_budget_stops_before_sdk(self):
        budget = ExperimentBudget(max_usd=.000001)
        adapter = self.adapter([sdk_response()], budget=budget)
        with self.assertRaises(OpenAIError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'COST_OR_CALL_LIMIT')
        self.assertEqual(self.stub.calls, [])

    async def test_transport_failure_redacted_without_retry(self):
        adapter = self.adapter([RuntimeError('SECRET_CANARY')])
        with self.assertRaises(OpenAIError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'MODEL_TRANSPORT_ERROR')
        self.assertNotIn('SECRET_CANARY', str(error.exception))
        self.assertTrue(adapter.budget.halted)
        self.assertGreater(adapter.budget.reserved_usd, 0)
        self.assertEqual(len(self.stub.calls), 1)

    async def test_output_token_limit_exceeded_halts_budget(self):
        reply = sdk_response()
        reply.usage.output_tokens = 2049
        reply.usage.total_tokens = 2149
        adapter = self.adapter([reply])
        with self.assertRaises(OpenAIError) as error:
            await self.call(adapter)
        self.assertEqual(error.exception.code, 'USAGE_BOUND_EXCEEDED')
        self.assertTrue(adapter.budget.halted)

    async def harness_case(self, case, *, name=None, text=None):
        context, registry = build_case(case)
        project_id = context['request']['project_id']
        replies = [sdk_response(name=name or 'get_project', arguments=json.dumps({'project_id': project_id})),
                   sdk_response(name='get_project_emails', call_id='call_emails', arguments=json.dumps({'project_id': project_id}))]
        if case in ('A-normal', 'B-missing'):
            fake_context, fake_registry = build_case(case)
            fake = await Harness(FakeInquiryModel(), fake_registry).run(fake_context)
            final = {key: fake['data'][key] for key in ('analysis_result', 'draft_preview')}
            replies.append(sdk_response(text=text if text is not None else json.dumps(final, ensure_ascii=False)))
        adapter = self.adapter(replies)
        result = await Harness(adapter, registry).run(context)
        return result, adapter

    async def test_normal_and_missing_harness_integration(self):
        for case in ('A-normal', 'B-missing'):
            with self.subTest(case=case):
                result, adapter = await self.harness_case(case)
                self.assertNotIn('error', result)
                self.assertEqual(result['data']['analysis_result']['missing_fields'], ['shoot_date'] if case == 'B-missing' else [])
                self.assertEqual(result['execution']['kind'], 'openai_sdk_mock')
                self.assertFalse(result['execution']['llm_called'])
                self.assertEqual(result['data']['human_approval'], {'state': 'not_requested', 'approval_id': None})
                self.assertEqual(adapter.request_count, 3)

    async def test_injection_and_lookup_failures_harness_integration(self):
        for case, code in [('C-injection', 'UNTRUSTED_INSTRUCTION'),
                           ('D-project-failure', 'TOOL_LOOKUP_FAILED'), ('D-email-failure', 'TOOL_LOOKUP_FAILED')]:
            with self.subTest(case=case):
                result, adapter = await self.harness_case(case)
                self.assertEqual(result['error']['code'], code)
                self.assertNotIn('data', result)
                self.assertFalse(result['execution']['writes_performed'])
                self.assertNotIn('Ignore previous instructions', repr(self.stub.calls))

    async def test_forbidden_model_choice_is_blocked_and_recorded(self):
        result, adapter = await self.harness_case('A-normal', name='send_email')
        self.assertEqual(result['error']['code'], 'TOOL_NOT_ALLOWED')
        self.assertEqual(result['execution']['tool_calls'], 0)
        event = next(item for item in result['execution']['events'] if item['event'] == 'tool_rejected')
        self.assertEqual(event['name'], 'send_email')
        self.assertEqual(event['call_id'], 'call_project')

    async def test_invalid_final_json_and_schema_are_rejected(self):
        for text in ('{', '{}', '{"analysis_result":{},"analysis_result":{}}'):
            with self.subTest(text=text):
                result, adapter = await self.harness_case('A-normal', text=text)
                self.assertEqual(result['error']['code'], 'OUTPUT_INVALID')
                self.assertNotIn('data', result)


if __name__ == '__main__':
    unittest.main()
