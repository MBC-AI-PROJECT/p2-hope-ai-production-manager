"""Offline handover boundaries, not Producer business behavior or API contracts."""
import json
import unittest

from agent_runtime import Principal, ServiceError
from communication_agent import load_package
from communication_harness import Harness
from harness_context import prepare
from model_adapter import ModelTurn, ScriptedFake, ToolCall
from examples.producer_module_probe import run_probe


class ProducerReuseTests(unittest.IsolatedAsyncioTestCase):
    async def test_b04_context_reuse_preserves_call_id_without_business_output(self):
        report = await run_probe()
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['execution']['model_calls'], 2)
        self.assertEqual(report['execution']['mock_http_calls'], 1)
        self.assertEqual(report['execution']['tool_calls'], 1)
        self.assertFalse(report['execution']['llm_called'])
        self.assertFalse(report['execution']['backend_called'])
        self.assertFalse(report['execution']['writes_performed'])
        messages = report['model_contexts'][1]['messages']
        self.assertEqual([m['call_id'] for m in messages], ['probe_b04', 'probe_b04'])
        self.assertEqual(messages[1]['content']['data']['project_id'], 'PRJ-001')
        self.assertNotIn('analysis_result', json.dumps(report['model_contexts']))
        self.assertNotIn('draft_preview', json.dumps(report['model_contexts']))
        self.assertEqual(report['stored_record']['payload'], report['output'])
        self.assertEqual(report['idempotent_replay'], report['output'])

    async def test_principal_cannot_probe_another_project(self):
        principal = Principal('producer-other', {'OTHER-001'}, {'project:read'})
        with self.assertRaises(ServiceError) as raised:
            await run_probe(principal=principal)
        self.assertEqual(raised.exception.code, 'FORBIDDEN')

    async def test_forbidden_tool_is_blocked_before_mock_http(self):
        model = ScriptedFake([ModelTurn(calls=[ToolCall('forbidden', 'send_email', {'project_id': 'PRJ-001'})])])
        report = await run_probe(model=model)
        self.assertEqual(report['status'], 'FAIL')
        self.assertEqual(report['error']['code'], 'TOOL_NOT_ALLOWED')
        self.assertEqual(report['execution']['mock_http_calls'], 0)

    async def test_cross_project_tool_is_blocked_before_mock_http(self):
        model = ScriptedFake([ModelTurn(calls=[ToolCall('wrong', 'get_project', {'project_id': 'OTHER-001'})])])
        report = await run_probe(model=model)
        self.assertEqual(report['error']['code'], 'PROJECT_FORBIDDEN')
        self.assertEqual(report['execution']['mock_http_calls'], 0)

    async def test_existing_harness_rejects_producer_shaped_final(self):
        package = load_package()
        request = {'project_id': 'PRJ-001', 'workflow': 'intake', 'mode': 'demo', 'expected_project_revision': 1}
        context, registry = prepare(package, 'normal_inquiry', request)
        model = ScriptedFake([
            ModelTurn(calls=[ToolCall('project', 'get_project', {'project_id': 'PRJ-001'}),
                             ToolCall('emails', 'get_project_emails', {'project_id': 'PRJ-001'})]),
            ModelTurn(final=json.dumps({'project_id': 'PRJ-001', 'production_plan': []})),
        ])
        result = await Harness(model, registry).run(context)
        self.assertEqual(result['error']['code'], 'OUTPUT_INVALID')
        self.assertNotIn('data', result)
        self.assertFalse(result['execution']['llm_called'])

    async def test_example_rejects_live_or_sdk_adapter_without_calling_it(self):
        class NeverCall:
            kind = 'live'

            async def complete(self, *args, **kwargs):
                raise AssertionError('A live adapter must never be invoked by the probe')

        with self.assertRaises(ServiceError) as raised:
            await run_probe(model=NeverCall())
        self.assertEqual(raised.exception.code, 'OFFLINE_SCRIPTED_FAKE_REQUIRED')

    async def test_local_output_schema_rejects_invented_business_plan(self):
        model = ScriptedFake([
            ModelTurn(calls=[ToolCall('project', 'get_project', {'project_id': 'PRJ-001'})]),
            ModelTurn(final=json.dumps({'project_id': 'PRJ-001', 'production_plan': []})),
        ])
        report = await run_probe(model=model)
        self.assertEqual(report['error']['code'], 'OUTPUT_INVALID')
        self.assertNotIn('stored_record', report)


if __name__ == '__main__':
    unittest.main()
