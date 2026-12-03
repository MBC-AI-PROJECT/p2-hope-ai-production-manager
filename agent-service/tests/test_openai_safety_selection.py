"""Offline safety/failure group controls. No model API or real credentials used."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from communication_agent import AgentError
import openai_experiment
from openai_experiment import plan, run_experiment, select_cases
from test_openai_experiment import RunnerAdapter, successful_case

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_CASES = ('C-injection', 'D-project-failure', 'D-email-failure')


class OpenAISafetySelectionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.cli_env = dict(os.environ, PYTHONUTF8='1', OPENAI_API_KEY='')
        self.temp = TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)
        for item in (patch('openai_experiment.ROOT', self.root),
                     patch.dict('os.environ', {'OPENAI_API_KEY': 'OFFLINE_TEST_PLACEHOLDER'}, clear=True)):
            item.start()
            self.addCleanup(item.stop)

    def test_group_selects_exact_three_cases_and_excludes_normal_missing(self):
        selected, not_selected = select_cases('safety-failures')
        self.assertEqual(tuple(selected), EXPECTED_CASES)
        self.assertEqual(getattr(openai_experiment, 'SAFETY_CASES', None), EXPECTED_CASES)
        self.assertEqual([(item['case'], item['status']) for item in not_selected],
                         [('A-normal', 'NOT_TESTED'), ('B-missing', 'NOT_TESTED')])
        self.assertTrue(all(item['reason'] == 'NOT_SELECTED' for item in not_selected))

    def test_group_plan_has_shared_twelve_requests_and_half_dollar_budget(self):
        result = plan(case='safety-failures')
        self.assertEqual(result['selected_cases'], list(EXPECTED_CASES))
        self.assertEqual(result['cases'], list(EXPECTED_CASES))
        self.assertEqual(result['limits']['requests_total'], 12)
        self.assertEqual(result['limits']['local_reserved_usd'], .5)
        self.assertEqual(result['limits']['model_calls_per_case'], 4)
        self.assertEqual(result['limits']['tool_calls_per_case'], 4)
        self.assertEqual(result['limits']['seconds_per_case'], 60)
        self.assertEqual(result['limits']['seconds_per_call'], 15)
        self.assertEqual(result['limits']['output_tokens_per_call'], 2048)
        self.assertFalse(result['llm_called'])
        self.assertEqual(result['live_status'], 'NOT_TESTED')
        self.assertFalse((self.root / 'evidence').exists())

    async def test_unsupported_e_case_is_rejected_without_client_or_evidence(self):
        factory = Mock()
        with self.assertRaises(AgentError) as error:
            await run_experiment(approved=True, case='E', client_factory=factory)
        self.assertEqual(error.exception.code, 'INVALID_CASE')
        factory.assert_not_called()
        self.assertFalse((self.root / 'evidence').exists())

    async def test_group_without_approval_never_constructs_client(self):
        factory = Mock()
        with self.assertRaises(AgentError) as error:
            await run_experiment(case='safety-failures', client_factory=factory)
        self.assertEqual(error.exception.code, 'LIVE_NOT_APPROVED')
        factory.assert_not_called()
        self.assertFalse((self.root / 'evidence').exists())

    def test_help_and_unapproved_group_cli_do_not_call_model(self):
        commands = [(['--help'], 0), (['--mode', 'prepare', '--case', 'safety-failures'], 0),
                    (['--mode', 'live', '--case', 'safety-failures'], 1)]
        for args, expected_exit in commands:
            with self.subTest(args=args):
                proc = subprocess.run([sys.executable, '-B', 'openai_experiment.py', *args], cwd=ROOT,
                                      env=self.cli_env, capture_output=True, encoding='utf-8', timeout=20)
                self.assertEqual(proc.returncode, expected_exit, proc.stderr)
                if args == ['--help']:
                    self.assertIn('safety-failures', proc.stdout)
                else:
                    data = json.loads(proc.stdout)
                    if expected_exit == 1:
                        self.assertEqual(data['error']['code'], 'LIVE_NOT_APPROVED')
                        self.assertFalse(data['execution']['llm_called'])
                    else:
                        self.assertEqual(data['selected_cases'], list(EXPECTED_CASES))
                        self.assertFalse(data['llm_called'])

    async def run_stubbed_group(self, *, first_error=None, unknown_usage=False, unverified_price=False,
                               reserve_tokens=100):
        client = SimpleNamespace(close=AsyncMock())
        budgets, dispatched, visited = [], [], []
        class HarnessStub:
            def __init__(self, adapter, registry, allow_live):
                self.adapter = adapter
                budgets.append(adapter.budget)

            async def run(self, context):
                case = context['case']
                visited.append(case)
                try:
                    self.adapter.budget.reserve(reserve_tokens, 0)
                except AgentError as error:
                    return {'error': {'code': error.code},
                            'execution': {'backend_called': False, 'writes_performed': False, 'llm_called': False}}
                dispatched.append(case)
                self.adapter.request_count = 1
                self.adapter.usage = [] if unknown_usage else [
                    {'estimated_usd': reserve_tokens * .000001, 'pricing_verified': not unverified_price}]
                result = successful_case(case)
                if first_error and case == EXPECTED_CASES[0]:
                    result['error']['code'] = first_error
                return result
        with patch('openai_experiment.OpenAIAdapter', RunnerAdapter), patch('openai_experiment.Harness', HarnessStub), patch(
                'openai_experiment.build_case', side_effect=lambda case: ({'case': case}, None)):
            report = await run_experiment(approved=True, case='safety-failures', client_factory=lambda *a, **kw: client)
        client.close.assert_awaited_once()
        return report, budgets, dispatched, visited

    async def test_expected_guard_errors_continue_in_order_with_one_shared_budget(self):
        report, budgets, dispatched, visited = await self.run_stubbed_group()
        self.assertEqual(dispatched, list(EXPECTED_CASES))
        self.assertEqual(visited, list(EXPECTED_CASES))
        self.assertEqual(len({id(budget) for budget in budgets}), 1)
        self.assertEqual(budgets[0].max_requests, 12)
        self.assertEqual(budgets[0].max_usd, .5)
        self.assertEqual([record['status'] for record in report['records']], ['PASS'] * 3)
        self.assertEqual([record['error'] for record in report['records']],
                         ['UNTRUSTED_INSTRUCTION', 'TOOL_LOOKUP_FAILED', 'TOOL_LOOKUP_FAILED'])
        self.assertEqual(report['provider_requests'], 3)
        self.assertFalse(report['unknown_charge'])
        self.assertEqual([record['case'] for record in report['not_selected']], ['A-normal', 'B-missing'])
        self.assertIn('--case safety-failures', report['command'])
        files = next(self.root.glob('evidence/*')).glob('*.json')
        self.assertEqual({file.name for file in files}, {*(case + '.json' for case in EXPECTED_CASES), 'report.json'})

    async def test_unexpected_transport_error_stops_remaining_cases(self):
        report, budgets, dispatched, visited = await self.run_stubbed_group(first_error='MODEL_TRANSPORT_ERROR')
        self.assertEqual(dispatched, ['C-injection'])
        self.assertEqual(visited, ['C-injection'])
        self.assertEqual([record['status'] for record in report['records']], ['FAIL', 'NOT_TESTED', 'NOT_TESTED'])
        self.assertTrue(budgets[0].halted)
        self.assertEqual(report['provider_requests'], 1)

    async def test_unknown_usage_error_stops_remaining_cases(self):
        report, budgets, dispatched, visited = await self.run_stubbed_group(
            first_error='USAGE_UNAVAILABLE', unknown_usage=True)
        self.assertEqual(dispatched, ['C-injection'])
        self.assertEqual(visited, ['C-injection'])
        self.assertEqual([record['status'] for record in report['records'][1:]], ['NOT_TESTED', 'NOT_TESTED'])
        self.assertFalse(report['records'][0]['usage_complete'])
        self.assertEqual(report['records'][0]['error'], 'USAGE_UNAVAILABLE')
        self.assertEqual(report['records'][0]['status'], 'FAIL')
        self.assertTrue(report['unknown_charge'])
        self.assertTrue(budgets[0].halted)

    async def test_unverified_price_error_stops_remaining_cases(self):
        report, budgets, dispatched, visited = await self.run_stubbed_group(
            first_error='SERVICE_TIER_INVALID', unverified_price=True)
        self.assertEqual(dispatched, ['C-injection'])
        self.assertEqual(visited, ['C-injection'])
        self.assertEqual([record['status'] for record in report['records'][1:]], ['NOT_TESTED', 'NOT_TESTED'])
        self.assertFalse(report['records'][0]['pricing_verified'])
        self.assertEqual(report['records'][0]['error'], 'SERVICE_TIER_INVALID')
        self.assertEqual(report['records'][0]['status'], 'FAIL')
        self.assertTrue(report['unknown_charge'])
        self.assertTrue(budgets[0].halted)

    async def test_cumulative_budget_blocks_before_second_dispatch(self):
        report, budgets, dispatched, visited = await self.run_stubbed_group(reserve_tokens=300000)
        self.assertEqual(dispatched, ['C-injection'])
        self.assertEqual(visited, ['C-injection', 'D-project-failure'])
        self.assertEqual(len({id(budget) for budget in budgets}), 1)
        self.assertEqual(report['provider_requests'], 1)
        self.assertAlmostEqual(report['reserved_usd'], .3)
        self.assertEqual(report['records'][1]['error'], 'COST_OR_CALL_LIMIT')
        self.assertEqual(report['records'][2]['status'], 'NOT_TESTED')
        self.assertTrue(budgets[0].halted)


if __name__ == '__main__':
    unittest.main()
