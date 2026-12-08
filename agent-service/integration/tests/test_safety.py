import asyncio
from copy import deepcopy
import os
import unittest
from unittest.mock import patch
from integration.host import IntegrationHost, fixture_input
from integration.contracts import IntegrationError, validate_producer
from integration.process import WorkerSession, worker_environment
from integration.registry import resolve


class SafetyTests(unittest.IsolatedAsyncioTestCase):
    async def test_worker_timeout_terminates_and_marks_unknown(self):
        session = await WorkerSession('communication', timeout=0.000001).start()
        try:
            with self.assertRaises(IntegrationError) as caught:
                await session.call('analyze', {'input': fixture_input(), 'key': 'timeout'})
            self.assertEqual(caught.exception.state, 'OUTCOME_UNKNOWN')
            self.assertIsNotNone(session.process.returncode)
        finally:
            await session.close()

    async def test_cancel_terminates_worker(self):
        session = await WorkerSession('communication').start()
        try:
            task = asyncio.create_task(session.call('analyze', {'input': fixture_input(), 'key': 'cancel'}))
            await asyncio.sleep(0)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            self.assertIsNotNone(session.process.returncode)
        finally:
            await session.close()

    async def test_host_unknown_not_replayed(self):
        async with IntegrationHost(worker_timeout=0.000001) as host:
            first = await host.run(fixture_input(), key='unknown-host')
            launches = host.launch_count
            second = await host.run(fixture_input(), key='unknown-host')
            self.assertEqual(first['state'], 'OUTCOME_UNKNOWN')
            self.assertEqual(first, second)
            self.assertEqual(host.launch_count, launches)

    async def test_native_output_approval_tampering_blocked(self):
        async with IntegrationHost() as host:
            inp = fixture_input()
            result = await host.run(inp, key='tamper')
        altered = deepcopy(result['producer'])
        altered['output']['handoff']['can_submit_estimate'] = True
        with self.assertRaises(IntegrationError):
            validate_producer(altered, inp)

    async def test_inquiry_does_not_forge_planning(self):
        async with IntegrationHost() as host:
            inp = fixture_input()
            inp['project']['status'] = 'inquiry'
            result = await host.run(inp, key='not-planning')
        self.assertEqual(result['state'], 'BLOCKED')
        self.assertEqual(result['error'], 'PM_ASSIGNMENT_REQUIRED')

    async def test_closed_registry_and_env(self):
        with self.assertRaises(IntegrationError):
            resolve('estimator')
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'synthetic-do-not-inherit',
                                    'P2_OPERATOR_TOKEN': 'synthetic-operator', 'PYTHONPATH': 'synthetic-path'}):
            env = worker_environment()
            self.assertFalse({'OPENAI_API_KEY', 'P2_OPERATOR_TOKEN', 'PYTHONPATH'} & env.keys())
            self.assertTrue(all(k.upper() in {'SYSTEMROOT', 'WINDIR', 'SYSTEMDRIVE'} for k in env))
