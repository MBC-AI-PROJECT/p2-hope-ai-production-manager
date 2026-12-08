from copy import deepcopy
import unittest
from integration.sprint_host import SprintHost
from integration.host import fixture_input
from integration.extended_native import build_synthetic_context


class SprintHostTests(unittest.IsolatedAsyncioTestCase):
    async def test_full_offline_a_and_b(self):
        self.evidence = {}
        for option in ('A', 'B'):
            async with SprintHost() as host:
                result = await host.run_offline(fixture_input(), key='full-' + option,
                    reviewed=build_synthetic_context(option))
            self.evidence[option] = result
            self.assertEqual(result['state'], 'HUMAN_APPROVAL_REQUIRED', result)
            self.assertEqual(result['selected_option_id'], option)
            self.assertEqual(result['chain_a']['state'], 'REVIEW_REQUIRED')
            self.assertFalse(result['chain_a']['producer']['output']['handoff']['can_submit_estimate'])
            self.assertEqual(result['counts']['estimator'], 1)
            self.assertEqual(result['counts']['verification'], 1)
            self.assertEqual(result['counts']['external_llm'], 0)
            self.assertEqual(result['counts']['backend_mutations'], 0)
            self.assertFalse(result['human_approval']['approved'])
            from integration.frontend import workspace_view
            view = workspace_view(result)
            self.assertEqual(view['state'], 'HUMAN_APPROVAL_REQUIRED')
            self.assertEqual(view['selected_option_id'], option)

    async def test_without_review_stops_at_plan_review(self):
        async with SprintHost() as host:
            result = await host.run_offline(fixture_input(), key='no-review')
        self.assertEqual(result['state'], 'REVIEW_REQUIRED')
        self.assertEqual(result['counts']['estimator'], 0)

    async def test_bad_gate_no_estimator(self):
        bundle = build_synthetic_context('A')
        bundle['gate']['backend_content_hash'] = '0' * 64
        async with SprintHost() as host:
            result = await host.run_offline(fixture_input(), key='bad-gate', reviewed=bundle)
        self.assertEqual(result['state'], 'BLOCKED')
        self.assertEqual(result['counts']['estimator'], 0)

    async def test_reviewed_replay_and_conflict(self):
        from integration.contracts import IntegrationError
        async with SprintHost() as host:
            bundle = build_synthetic_context('A')
            result = await host.run_offline(fixture_input(), key='same-sprint', reviewed=bundle)
            launches = host.launch_count
            self.assertEqual(result, await host.run_offline(fixture_input(), key='same-sprint', reviewed=bundle))
            self.assertEqual(launches, host.launch_count)
            with self.assertRaises(IntegrationError):
                await host.run_offline(fixture_input(), key='same-sprint', reviewed=build_synthetic_context('B'))
