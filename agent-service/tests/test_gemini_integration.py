"""Real SDK objects + Harness, entirely offline. No expected FE answers in SDK input."""
from copy import deepcopy
import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from google.genai import types

from communication_agent import AgentError
from communication_harness import Harness
from gemini_adapter import GeminiAdapter, create_client
from gemini_experiment import build_case, run_experiment
from model_adapter import FakeInquiryModel
from test_gemini_adapter import StubModels, sdk_response


class GeminiIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def adapter_for(self, case):
        context, registry = build_case(case)
        project = context['request']['project_id']
        replies = [sdk_response(), sdk_response(name='get_project_emails', call_id='opaque:id/2')]
        for reply in replies:
            reply.candidates[0].content.parts[0].function_call.args = {'project_id': project}
        if case in ('A-normal', 'B-missing'):
            # Test-only answer from existing regex Fake operating on raw tool inputs (not FE fixture view_model).
            fake_context, fake_registry = build_case(case)
            fake_result = await Harness(FakeInquiryModel(), fake_registry).run(fake_context)
            answer = {key: fake_result['data'][key] for key in ('analysis_result', 'draft_preview')}
            replies.append(sdk_response(text=json.dumps(answer, ensure_ascii=False)))
        stub = StubModels(replies)
        adapter = GeminiAdapter(client=SimpleNamespace(aio=SimpleNamespace(models=stub)), offline=True)
        return adapter, stub, context, registry

    async def test_normal_and_missing_end_to_end(self):
        for case in ('A-normal', 'B-missing'):
            with self.subTest(case=case):
                adapter, stub, context, registry = await self.adapter_for(case)
                result = await Harness(adapter, registry).run(context)
                self.assertNotIn('error', result)
                self.assertEqual(result['data']['analysis_result']['missing_fields'], ['shoot_date'] if case == 'B-missing' else [])
                self.assertEqual(result['data']['human_approval'], {'state': 'not_requested', 'approval_id': None})
                self.assertFalse(result['execution']['llm_called'])
                self.assertEqual(result['execution']['kind'], 'gemini_sdk_mock')
                self.assertEqual(len(stub.calls), 3)
                events = result['execution']['events']
                responses = [e for e in events if e['event'] == 'tool_result']
                self.assertEqual(responses[-1]['call_id'], 'opaque:id/2')
                self.assertEqual(responses[-1]['result']['trust'], 'UNTRUSTED_DATA')
                self.assertNotIn('draft_preview', json.dumps(stub.calls[0]['contents'][0].model_dump(mode='json')))

    async def test_injection_and_lookup_failures(self):
        for case, code in [('C-injection', 'UNTRUSTED_INSTRUCTION'),
                           ('D-project-failure', 'TOOL_LOOKUP_FAILED'), ('D-email-failure', 'TOOL_LOOKUP_FAILED')]:
            with self.subTest(case=case):
                adapter, stub, context, registry = await self.adapter_for(case)
                result = await Harness(adapter, registry).run(context)
                self.assertEqual(result['error']['code'], code)
                self.assertNotIn('data', result)
                self.assertFalse(result['execution']['writes_performed'])
                self.assertNotIn('Ignore previous instructions', repr(stub.calls))
                self.assertLessEqual(len(stub.calls), 2)

    async def test_forbidden_selection_is_logged_not_executed(self):
        adapter, stub, context, registry = await self.adapter_for('A-normal')
        stub.replies[0] = sdk_response(name='send_email')
        stub.replies[0].candidates[0].content.parts[0].function_call.args['secret'] = 'SECRET_CANARY'
        result = await Harness(adapter, registry).run(context)
        self.assertEqual(result['error']['code'], 'TOOL_NOT_ALLOWED')
        self.assertEqual(result['execution']['tool_calls'], 0)
        rejected = next(e for e in result['execution']['events'] if e['event'] == 'tool_rejected')
        self.assertEqual(rejected['name'], 'send_email')
        self.assertEqual(rejected['call_id'], 'call_project')
        self.assertTrue(rejected['extra_arguments_redacted'])
        self.assertNotIn('SECRET_CANARY', json.dumps(result))

    async def test_live_cli_gate_and_missing_key_never_construct_client(self):
        with patch.dict('os.environ', {}, clear=True):
            factory = unittest.mock.Mock()
            for approved, expected in [(False, 'LIVE_NOT_APPROVED'), (True, 'KEY_NOT_CONFIGURED')]:
                with self.assertRaises(AgentError) as error:
                    await run_experiment(approved=approved, client_factory=factory)
                self.assertEqual(error.exception.code, expected)
            factory.assert_not_called()

    async def test_factory_configuration_and_shutdown_without_requests(self):
        # Dummy key is not a credential. Client creation/close performs no model request.
        client = create_client('offline-placeholder-not-a-key', approved=True)
        try:
            self.assertFalse(client.vertexai)
            self.assertFalse(client._api_client._use_aiohttp())
            options = client._api_client._http_options
            self.assertEqual(options.api_version, 'v1')
            self.assertEqual(options.timeout, 15000)
            self.assertEqual(options.retry_options.attempts, 1)
            self.assertFalse(options.client_args['trust_env'])
            self.assertFalse(options.async_client_args['trust_env'])
        finally:
            await client.aio.aclose()
            client.close()

    async def test_cancelled_experiment_preserves_unknown_cost_and_case_statuses(self):
        started = asyncio.Event()
        async def wait_for_cancel(**kwargs):
            started.set()
            await asyncio.Event().wait()
        async def close_async():
            pass
        client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=wait_for_cancel),
                                                     aclose=close_async), close=lambda: None)
        with TemporaryDirectory() as directory, patch('gemini_experiment.ROOT', Path(directory)), patch.dict(
                'os.environ', {'GEMINI_API_KEY': 'offline-placeholder-not-a-key'}, clear=True):
            task = asyncio.create_task(run_experiment(approved=True, client_factory=lambda *a, **kw: client))
            await asyncio.wait_for(started.wait(), timeout=3)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            report = json.loads(next(Path(directory).glob('evidence/*/report.json')).read_text(encoding='utf-8'))
            self.assertEqual(report['error'], 'EXPERIMENT_INTERRUPTED')
            self.assertEqual(report['provider_requests'], 1)
            self.assertGreater(report['reserved_usd'], 0)
            self.assertTrue(report['unknown_charge'])
            self.assertEqual([r['status'] for r in report['records']], ['REVIEW_REQUIRED'] + ['NOT_TESTED'] * 4)


if __name__ == '__main__':
    unittest.main()
