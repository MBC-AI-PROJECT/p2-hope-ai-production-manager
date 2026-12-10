"""Focused policy tests. No network, provider or business DB."""

import unittest
from dataclasses import replace
from decimal import Decimal

from pm_commands.task_policy import (
    TaskPolicy,
    TaskPolicyRegistry,
    RunQuota,
    PolicyError,
    default_r1_policy,
    r1_reservation_usd,
)


class TaskPolicyTests(unittest.TestCase):

    def setUp(self):
        self.registry = TaskPolicyRegistry()
        self.policy = self.registry.select("analyze_inquiry")

    def test_supported_task_selection(self):
        for task in ("analyze_inquiry", "prepare_client_questions"):
            policy = self.registry.select(task)
            self.assertEqual(policy.task_id, task)
            self.assertEqual(policy.max_generations, 1)
            self.assertEqual(policy.max_sdk_operations, 3)
            self.assertEqual(policy.max_retries, 0)
            self.assertTrue(policy.human_review_required)

        with self.assertRaisesRegex(PolicyError, "TASK_NOT_CONNECTED"):
            self.registry.select("prepare_invoice")

    def test_invalid_policy_values(self):
        changes = [
            {"max_generations": True},
            {"max_input_tokens": -1},
            {"max_retries": 1},
            {"human_review_required": False},
            {"allowed_tools": ["send_email"]},
            {"max_run_cost_usd": "NaN"},
        ]

        for change in changes:
            with self.subTest(change=change):
                data = self.policy.snapshot()
                data.update(change)
                with self.assertRaises(PolicyError):
                    TaskPolicy.from_mapping(data)

    def test_missing_policy_fields(self):
        data = self.policy.snapshot()
        del data["policy_version"]

        with self.assertRaisesRegex(PolicyError, "INVALID_POLICY_FIELDS"):
            TaskPolicy.from_mapping(data)

    def test_registry_blocks_unimplemented_generation(self):
        config = {
            task: default_r1_policy(task).snapshot()
            for task in (
                "analyze_inquiry", "prepare_client_questions"
            )
        }

        config["analyze_inquiry"]["max_generations"] = 2

        with self.assertRaisesRegex(PolicyError, "UNSUPPORTED_R1_POLICY"):
            TaskPolicyRegistry(config)

        config["analyze_inquiry"]["max_generations"] = 1
        config["analyze_inquiry"]["enabled"] = False

        with self.assertRaisesRegex(PolicyError, "TASK_DISABLED"):
            TaskPolicyRegistry(config).select("analyze_inquiry")

    def test_r1_cost_reservation(self):
        rates = (Decimal("0.000001"), Decimal("0.000005"))

        self.assertEqual(
            r1_reservation_usd(self.policy, *rates),
            Decimal("0.036480")
        )

        limited = replace(
            self.policy, max_run_cost_usd=Decimal("0.010000")
        )

        with self.assertRaisesRegex(
            PolicyError, "RUN_COST_LIMIT_EXCEEDED"
        ):
            r1_reservation_usd(limited, *rates)

    def test_independent_run_quotas(self):
        first = RunQuota(self.policy)
        second = RunQuota(self.policy)

        first.before_sdk_operation()
        first.before_sdk_operation()
        first.before_generation(1987, 2048)
        first.record_usage(1987, 725)
        first.finish()

        self.assertEqual(first.sdk_operations, 3)
        self.assertEqual(first.generation_requests, 1)
        self.assertEqual(second.sdk_operations, 0)
        self.assertEqual(second.generation_requests, 0)
        self.assertFalse(second.halted)

    def test_generation_limit(self):
        quota = RunQuota(self.policy)
        quota.before_generation(1000, 500)
        quota.record_usage(1000, 200)

        with self.assertRaisesRegex(PolicyError, "GENERATION_LIMIT"):
            quota.before_generation(1000, 500)

    def test_sdk_operation_limit(self):
        quota = RunQuota(self.policy)

        for _ in range(3):
            quota.before_sdk_operation()

        with self.assertRaisesRegex(PolicyError, "SDK_OPERATION_LIMIT"):
            quota.before_sdk_operation()

    def test_individual_token_limits(self):
        cases = [
            (8001, 100, "INPUT_TOKEN_LIMIT"),
            (100, 2049, "OUTPUT_TOKEN_LIMIT"),
        ]

        for input_count, output_bound, expected in cases:
            quota = RunQuota(self.policy)

            with self.assertRaisesRegex(PolicyError, expected):
                quota.before_generation(input_count, output_bound)

            self.assertEqual(quota.generation_requests, 0)

    def test_cumulative_tokens_offline_only(self):
        # Synthetic multi-generation policy, not registered in Office.
        policy = replace(
            self.policy,
            task_id="offline_policy_probe",
            max_generations=2,
            max_sdk_operations=6,
            max_total_input_tokens=9000,
            max_total_output_tokens=3000,
        )

        for input_count, output_bound, expected in [
            (5000, 1000, "TOTAL_INPUT_TOKEN_LIMIT"),
            (1000, 2000, "TOTAL_OUTPUT_TOKEN_LIMIT"),
        ]:
            quota = RunQuota(policy)
            quota.before_generation(5000, 2000)
            quota.record_usage(5000, 1500)

            with self.assertRaisesRegex(PolicyError, expected):
                quota.before_generation(input_count, output_bound)

    def test_completed_run_cannot_continue(self):
        quota = RunQuota(self.policy)
        quota.before_generation(1000, 500)
        quota.record_usage(1000, 200)
        quota.finish()

        with self.assertRaisesRegex(PolicyError, "RUN_ALREADY_CLOSED"):
            quota.before_sdk_operation()

    def test_timeout_and_unknown_outcome(self):
        time = [0]
        quota = RunQuota(self.policy, clock=lambda: time[0])
        time[0] = 61

        with self.assertRaisesRegex(PolicyError, "RUN_TIMEOUT"):
            quota.before_sdk_operation()

        quota = RunQuota(self.policy)
        quota.before_generation(1000, 500)

        with self.assertRaisesRegex(
            PolicyError, "GENERATION_OUTCOME_PENDING"
        ):
            quota.before_generation(1000, 500)

        self.assertTrue(quota.halted)

    def test_snapshot_contains_no_shared_mutable_state(self):
        snapshot = self.policy.snapshot()
        snapshot["allowed_tools"].append("send_email")

        self.assertNotIn("send_email", self.policy.allowed_tools)
        self.assertEqual(
            snapshot["max_run_cost_usd"], "0.036480"
        )


if __name__ == "__main__":
    unittest.main()
