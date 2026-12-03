"""Experiment control tests. Injected adapters/Harness; no API or real key use."""
import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from communication_agent import AgentError
from openai_experiment import CASES, plan, run_experiment


class RunnerAdapter:
    def __init__(self, *, client, approved, budget):
        self.client, self.approved, self.budget = client, approved, budget
        self.request_count, self.usage = 0, []
        self.responses = ['RAW_RESPONSE_SECRET_CANARY']


def successful_case(case):
    result = {'execution': {'backend_called': False, 'writes_performed': False, 'llm_called': True}}
    if case.startswith('D-') or case == 'C-injection':
        result['error'] = {'code': 'UNTRUSTED_INSTRUCTION' if case == 'C-injection' else 'TOOL_LOOKUP_FAILED'}
    else:
        result['data'] = {'analysis_result': {'missing_fields': ['shoot_date'] if case == 'B-missing' else []}}
    return result


class OpenAIExperimentTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)
        self.patches = [patch('openai_experiment.ROOT', self.root),
                        patch.dict('os.environ', {'OPENAI_API_KEY': 'LOCAL_KEY_CANARY'}, clear=True)]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)

    def report(self):
        return json.loads(next(self.root.glob('evidence/*/report.json')).read_text(encoding='utf-8'))

    def test_prepare_reports_only_key_presence(self):
        result = plan()
        self.assertEqual(result['key_status'], {'OPENAI_API_KEY': 'SET'})
        self.assertEqual(result['model_id'], 'gpt-6.1-terra')
        self.assertEqual(result['service_tier'], 'default')
        self.assertEqual(result['limits']['local_reserved_usd'], .5)
        self.assertFalse(result['llm_called'])
        self.assertEqual(result['live_status'], 'NOT_TESTED')
        self.assertNotIn('LOCAL_KEY_CANARY', json.dumps(result))
        self.assertFalse((self.root / 'evidence').exists())

    async def test_unapproved_never_creates_client_or_evidence(self):
        factory = Mock()
        with self.assertRaises(AgentError) as error:
            await run_experiment(client_factory=factory)
        self.assertEqual(error.exception.code, 'LIVE_NOT_APPROVED')
        factory.assert_not_called()
        self.assertFalse((self.root / 'evidence').exists())

    async def test_missing_key_never_creates_client_or_evidence(self):
        factory = Mock()
        for value in ('', '   '):
            with self.subTest(value_is_whitespace=bool(value)):
                with patch.dict('os.environ', {'OPENAI_API_KEY': value}, clear=True), self.assertRaises(AgentError) as error:
                    await run_experiment(approved=True, client_factory=factory)
                self.assertEqual(error.exception.code, 'KEY_NOT_CONFIGURED')
        factory.assert_not_called()
        self.assertFalse((self.root / 'evidence').exists())

    async def test_unverified_pricing_is_unknown_even_with_complete_usage(self):
        client = SimpleNamespace(close=AsyncMock())
        class HarnessStub:
            def __init__(self, adapter, registry, allow_live):
                self.adapter = adapter
            async def run(self, context):
                self.adapter.budget.reserve(100, 20)
                self.adapter.request_count = 1
                self.adapter.usage = [{'estimated_usd': .0002, 'pricing_verified': False}]
                return {'error': {'code': 'SERVICE_TIER_INVALID'},
                        'execution': {'backend_called': False, 'writes_performed': False, 'llm_called': True}}
        with patch('openai_experiment.OpenAIAdapter', RunnerAdapter), patch('openai_experiment.Harness', HarnessStub):
            report = await run_experiment(approved=True, client_factory=lambda *a, **kw: client)
        self.assertTrue(report['records'][0]['usage_complete'])
        self.assertFalse(report['records'][0]['pricing_verified'])
        self.assertTrue(report['unknown_charge'])

    async def test_factory_failure_has_sanitized_report_and_all_cases(self):
        factory = Mock(side_effect=RuntimeError('LOCAL_KEY_CANARY'))
        report = await run_experiment(approved=True, client_factory=factory)
        self.assertEqual(report['error'], 'EXPERIMENT_FAILED')
        self.assertEqual([r['status'] for r in report['records']], ['NOT_TESTED'] * len(CASES))
        self.assertEqual(report['provider_requests'], 0)
        self.assertNotIn('LOCAL_KEY_CANARY', json.dumps(self.report()))

    async def test_expected_cases_share_budget_and_close_without_raw_response_logs(self):
        client = SimpleNamespace(close=AsyncMock())
        budgets = []
        class HarnessStub:
            def __init__(self, adapter, registry, allow_live):
                self.adapter = adapter
                budgets.append(adapter.budget)
            async def run(self, context):
                self.adapter.budget.reserve(100, 20)
                self.adapter.request_count = 1
                self.adapter.usage = [{'estimated_usd': .0002}]
                return successful_case(context['case'])
        with patch('openai_experiment.OpenAIAdapter', RunnerAdapter), patch('openai_experiment.Harness', HarnessStub), patch(
                'openai_experiment.build_case', side_effect=lambda case: ({'case': case}, None)):
            report = await run_experiment(approved=True, client_factory=lambda *a, **kw: client)
        self.assertEqual([r['status'] for r in report['records']], ['PASS'] * len(CASES))
        self.assertEqual(report['provider_requests'], len(CASES))
        self.assertEqual(len({id(budget) for budget in budgets}), 1)
        self.assertFalse(report['unknown_charge'])
        self.assertEqual(report['service_tier'], 'default')
        client.close.assert_awaited_once()
        for file in self.root.glob('evidence/*/*.json'):
            content = file.read_text(encoding='utf-8')
            self.assertNotIn('RAW_RESPONSE_SECRET_CANARY', content)
            self.assertNotIn('LOCAL_KEY_CANARY', content)

    async def test_failed_case_stops_without_retry_or_fallback(self):
        client = SimpleNamespace(close=AsyncMock())
        class HarnessStub:
            def __init__(self, adapter, registry, allow_live):
                self.adapter = adapter
            async def run(self, context):
                self.adapter.budget.reserve(100, 20)
                self.adapter.request_count = 1
                return {'error': {'code': 'MODEL_TRANSPORT_ERROR'},
                        'execution': {'backend_called': False, 'writes_performed': False, 'llm_called': True}}
        with patch('openai_experiment.OpenAIAdapter', RunnerAdapter), patch('openai_experiment.Harness', HarnessStub):
            report = await run_experiment(approved=True, client_factory=lambda *a, **kw: client)
        self.assertEqual([r['status'] for r in report['records']], ['FAIL'] + ['NOT_TESTED'] * 4)
        self.assertEqual(report['provider_requests'], 1)
        self.assertTrue(report['unknown_charge'])
        self.assertTrue(report['records'][0]['pricing_verified'])
        client.close.assert_awaited_once()

    async def test_cancellation_preserves_unknown_charge_and_pending_cases(self):
        started = asyncio.Event()
        client = SimpleNamespace(close=AsyncMock())
        class HarnessStub:
            def __init__(self, adapter, registry, allow_live):
                self.adapter = adapter
            async def run(self, context):
                self.adapter.budget.reserve(100, 20)
                self.adapter.request_count = 1
                started.set()
                await asyncio.Event().wait()
        with patch('openai_experiment.OpenAIAdapter', RunnerAdapter), patch('openai_experiment.Harness', HarnessStub):
            task = asyncio.create_task(run_experiment(approved=True, client_factory=lambda *a, **kw: client))
            await asyncio.wait_for(started.wait(), timeout=3)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        report = self.report()
        self.assertEqual(report['error'], 'EXPERIMENT_INTERRUPTED')
        self.assertTrue(report['records'][0]['pricing_verified'])
        self.assertEqual([r['status'] for r in report['records']], ['REVIEW_REQUIRED'] + ['NOT_TESTED'] * 4)
        self.assertEqual(report['provider_requests'], 1)
        self.assertGreater(report['reserved_usd'], 0)
        self.assertTrue(report['unknown_charge'])
        client.close.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
