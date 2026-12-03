"""Single-case experiment controls. All live-path dependencies are local stubs."""
import asyncio
import io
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
from openai_experiment import CASES, main, plan, run_experiment
from test_openai_experiment import RunnerAdapter, successful_case

ROOT = Path(__file__).resolve().parents[1]


class JsonOutput(io.StringIO):
    def reconfigure(self, **kwargs):
        pass


class OpenAISelectionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.subprocess_env = dict(os.environ, PYTHONUTF8='1', OPENAI_API_KEY='')
        self.temp = TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)
        for item in (patch('openai_experiment.ROOT', self.root),
                     patch.dict('os.environ', {'OPENAI_API_KEY': 'OFFLINE_TEST_PLACEHOLDER'}, clear=True)):
            item.start()
            self.addCleanup(item.stop)

    def test_prepare_normal_selection_and_default_all(self):
        result = plan(case='A-normal')
        self.assertEqual(result['selected_cases'], ['A-normal'])
        self.assertEqual(result['cases'], ['A-normal'])
        self.assertEqual(result['limits']['requests_total'], 4)
        self.assertEqual(result['limits']['local_reserved_usd'], .5)
        self.assertEqual([r['case'] for r in result['not_selected']], list(CASES[1:]))
        self.assertTrue(all(r['status'] == 'NOT_TESTED' for r in result['not_selected']))
        self.assertFalse(result['llm_called'])
        self.assertEqual(plan()['selected_cases'], list(CASES))
        self.assertEqual(plan()['limits']['requests_total'], 20)
        self.assertEqual(plan()['not_selected'], [])

    async def test_invalid_selection_rejected_before_client_or_evidence(self):
        factory = Mock()
        for selected in ('unknown', '', None):
            with self.subTest(selected=selected):
                with self.assertRaises(AgentError) as error:
                    await run_experiment(approved=True, case=selected, client_factory=factory)
                self.assertEqual(error.exception.code, 'INVALID_CASE')
        factory.assert_not_called()
        self.assertFalse((self.root / 'evidence').exists())

    async def test_only_selected_case_runs_and_metadata_is_saved(self):
        client = SimpleNamespace(close=AsyncMock())
        metadata = [{'response_id': 'resp_synthetic', 'request_id': 'req_synthetic',
                     'actual_model': 'gpt-6.1-terra'}]
        adapters = []
        class Adapter(RunnerAdapter):
            def __init__(self, **kwargs):
                super().__init__(**kwargs)
                self.request_metadata = metadata
                adapters.append(self)
        class HarnessStub:
            def __init__(self, adapter, registry, allow_live):
                self.adapter = adapter
            async def run(self, context):
                self.adapter.budget.reserve(100, 20)
                self.adapter.request_count = 1
                self.adapter.usage = [{'estimated_usd': .0002, 'pricing_verified': True}]
                return successful_case(context['case'])
        with patch('openai_experiment.OpenAIAdapter', Adapter), patch('openai_experiment.Harness', HarnessStub), patch(
                'openai_experiment.build_case', side_effect=lambda case: ({'case': case}, None)) as build:
            report = await run_experiment(approved=True, case='A-normal', client_factory=lambda *a, **kw: client)
        build.assert_called_once_with('A-normal')
        self.assertEqual(len(adapters), 1)
        self.assertEqual(adapters[0].budget.max_requests, 4)
        self.assertEqual(report['selected_cases'], ['A-normal'])
        self.assertEqual([(r['case'], r['status']) for r in report['records']], [('A-normal', 'PASS')])
        self.assertEqual(report['records'][0]['request_metadata'], metadata)
        self.assertEqual(len(report['not_selected']), 4)
        self.assertIn('--case A-normal', report['command'])
        self.assertGreaterEqual(report['elapsed_ms'], 0)
        self.assertRegex(report['prompt_sha256'], r'^[0-9a-f]{64}$')
        case_file = next(self.root.glob('evidence/*/A-normal.json'))
        stored = json.loads(case_file.read_text(encoding='utf-8'))
        self.assertEqual(stored['execution']['request_metadata'], metadata)
        self.assertEqual(len(list(case_file.parent.glob('*.json'))), 2)
        self.assertNotIn('RAW_RESPONSE_SECRET_CANARY', case_file.read_text(encoding='utf-8'))
        client.close.assert_awaited_once()

    async def test_cancel_single_case_keeps_other_cases_separate(self):
        started = asyncio.Event()
        client = SimpleNamespace(close=AsyncMock())
        metadata = [{'requested_model': 'gpt-6.1-terra', 'response_id': None, 'response_status': 'in_flight'}]
        class Adapter(RunnerAdapter):
            def __init__(self, **kwargs):
                super().__init__(**kwargs)
                self.request_metadata = metadata
        class HarnessStub:
            def __init__(self, adapter, registry, allow_live):
                self.adapter = adapter
            async def run(self, context):
                self.adapter.budget.reserve(100, 20)
                self.adapter.request_count = 1
                started.set()
                await asyncio.Event().wait()
        with patch('openai_experiment.OpenAIAdapter', Adapter), patch('openai_experiment.Harness', HarnessStub):
            task = asyncio.create_task(run_experiment(approved=True, case='A-normal', client_factory=lambda *a, **kw: client))
            await asyncio.wait_for(started.wait(), timeout=3)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        report = json.loads(next(self.root.glob('evidence/*/report.json')).read_text(encoding='utf-8'))
        self.assertEqual(report['error'], 'EXPERIMENT_INTERRUPTED')
        self.assertEqual(report['records'][0]['request_metadata'], metadata)
        self.assertEqual([(r['case'], r['status']) for r in report['records']], [('A-normal', 'REVIEW_REQUIRED')])
        self.assertEqual([r['status'] for r in report['not_selected']], ['NOT_TESTED'] * 4)
        self.assertTrue(report['unknown_charge'])
        self.assertGreaterEqual(report['elapsed_ms'], 0)

    def test_not_selected_cases_do_not_fail_selected_success_cli(self):
        result = {'records': [{'case': 'A-normal', 'status': 'PASS'}],
                  'not_selected': [{'case': 'B-missing', 'status': 'NOT_TESTED'}]}
        output = JsonOutput()
        with patch('openai_experiment.run_experiment', AsyncMock(return_value=result)) as run, patch(
                'sys.argv', ['openai_experiment.py', '--mode', 'live', '--approve-live', '--case', 'A-normal']), patch(
                'sys.stdout', output):
            code = main()
        self.assertEqual(code, 0)
        run.assert_awaited_once_with(approved=True, case='A-normal')

    def test_help_prepare_and_unapproved_cli_without_network(self):
        env = self.subprocess_env
        commands = [(['--help'], 0), (['--mode', 'prepare', '--case', 'A-normal'], 0),
                    (['--mode', 'live', '--case', 'A-normal'], 1)]
        for arguments, expected in commands:
            with self.subTest(arguments=arguments):
                result = subprocess.run([sys.executable, '-B', 'openai_experiment.py', *arguments], cwd=ROOT,
                                        env=env, capture_output=True, encoding='utf-8', timeout=20)
                self.assertEqual(result.returncode, expected, result.stderr)
                if arguments == ['--help']:
                    self.assertIn('--case', result.stdout)
                else:
                    payload = json.loads(result.stdout)
                    if expected:
                        self.assertEqual(payload['error']['code'], 'LIVE_NOT_APPROVED')
                        self.assertFalse(payload['execution']['llm_called'])
                    else:
                        self.assertEqual(payload['selected_cases'], ['A-normal'])
                        self.assertFalse(payload['llm_called'])


if __name__ == '__main__':
    unittest.main()
