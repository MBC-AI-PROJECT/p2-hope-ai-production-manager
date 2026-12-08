import asyncio
from copy import deepcopy
import unittest

from integration.host import IntegrationHost, fixture_input
from integration.contracts import IntegrationError


class ChainTests(unittest.IsolatedAsyncioTestCase):
    async def test_native_chain_review_gate(self):
        async with IntegrationHost() as host:
            result = await host.run(fixture_input(), key='chain-normal')
        self.evidence = result
        self.assertEqual(result['state'], 'REVIEW_REQUIRED')
        self.assertEqual(result['producer']['output']['decision'], 'GO')
        self.assertFalse(result['producer']['output']['handoff']['can_submit_estimate'])
        self.assertFalse(result['backend_saved'])
        self.assertFalse(result['estimator_dispatched'])
        self.assertEqual(result['counts']['estimator'], 0)
        self.assertEqual(result['counts']['external_llm'], 0)
        self.assertEqual(result['counts']['backend_mutations'], 0)
        self.assertEqual(result['pm']['status'], 'waiting_review')
        self.assertEqual(len({x['pid'] for x in result['trace']}), 3)
        self.assertEqual(result['counts']['producer'], 1)

    async def test_missing_stops_producer(self):
        async with IntegrationHost() as host:
            result = await host.run(fixture_input(2), key='missing')
        self.assertEqual(result['counts']['producer'], 0)
        self.assertEqual(result['state'], 'BLOCKED')

    async def test_idempotency_conflict(self):
        async with IntegrationHost() as host:
            inp = fixture_input()
            first = await host.run(inp, key='same')
            self.assertEqual(first, await host.run(inp, key='same'))
            changed = deepcopy(inp)
            changed['context']['snapshot_id'] += '-other'
            with self.assertRaisesRegex(IntegrationError, 'IDEMPOTENCY_CONFLICT'):
                await host.run(changed, key='same')

    async def test_schema_rejected_before_launch(self):
        async with IntegrationHost() as host:
            inp = fixture_input()
            inp['project']['revision'] = '1'
            with self.assertRaises(IntegrationError):
                await host.run(inp, key='invalid')
            self.assertEqual(host.launch_count, 0)

    async def test_stale_revision_and_snapshot(self):
        for field, value in [('project_revision', 2), ('snapshot_id', 'STALE')]:
            async with IntegrationHost() as host:
                ctx = host.context_for(fixture_input())
                ctx[field] = value
                with self.assertRaises(IntegrationError):
                    await host.run(fixture_input(), key=field, context=ctx)
                self.assertEqual(host.launch_count, 0)

    async def test_human_review_not_agent_approval(self):
        async with IntegrationHost() as host:
            result = await host.run(fixture_input(), key='review')
            for option in ('A', 'B'):
                selected = host.record_selection(result, option, actor='human')
                self.assertEqual(selected['selected_option_id'], option)
                self.assertFalse(selected['can_dispatch_estimator'])
            with self.assertRaises(IntegrationError):
                host.record_selection(result, 'A', actor='agent')


if __name__ == '__main__':
    unittest.main()
