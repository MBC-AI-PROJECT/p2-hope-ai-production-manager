"""Focused SDK Mock integration, never an actual paid call."""

import hashlib
import json
import tempfile
import unittest

from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import httpx2

from agent_runtime import ServiceError
from integration.native import NativeAdapter

from pm_commands.office_app import create_office_mock_app
from pm_commands.task_policy import default_r1_policy, PolicyError
from pm_commands.usage_ledger import UsageLedger, LedgerError
from pm_commands.multi_run_runtime import new_run_executor


class MultiRunRuntimeTests(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        root = Path(".release-local/r1-results").resolve()
        self.temp = tempfile.TemporaryDirectory(
            prefix="mr-runtime-test-", dir=root
        )
        self.addCleanup(self.temp.cleanup)

        self.ledger = self.make_ledger("usage.sqlite3", "4.00")

        app = create_office_mock_app("a"*48, b"b"*48)

        try:
            _, self.inputs = await app.router.context.build(
                "OFFICE-PRJ-001", 3,
                message_id="OFFICE-MSG-002"
            )
        finally:
            await app.close()

        native = await NativeAdapter("communication").communication(
            {"input": self.inputs, "key": "fixture"}
        )

        self.output = native["snapshot"]["data"]["communication_result"]

        self.calls = []
        self.count = 2000
        self.output_tokens = 600
        self.provider_status = 200
        self.max_output_seen = None

    def make_ledger(self, name, budget, mode="openai_sdk_mock"):
        return UsageLedger.provision(
            Path(self.temp.name) / name,
            ledger_id="test_runtime",
            budget_usd=budget,
            opening_usage_usd="0",
            opening_pending_usd="0",
            reconciliation_sha256="a"*64,
            execution_mode=mode
        )

    def admit(self, n, policy=None, ledger=None):
        ledger = ledger or self.ledger

        return ledger.reserve(
            run_id=f"pmhttp_{n:032x}",
            owner_id="admin-test",
            instruction_id=f"instruction-{n}",
            idempotency_key=f"key-{n}",
            request_digest=hashlib.sha256(str(n).encode()).hexdigest(),
            project_id="OFFICE-PRJ-001",
            message_id="OFFICE-MSG-002",
            project_revision=3,
            policy=policy or default_r1_policy("analyze_inquiry"),
            model_id="gpt-6.1-terra",
            input_rate=Decimal("0.000001"),
            output_rate=Decimal("0.000005")
        )

    def provider(self, request):
        self.calls.append(request.url.path)

        if self.provider_status != 200:
            return httpx2.Response(
                self.provider_status,
                json={"error": {
                    "message": "synthetic failure",
                    "type": "server_error"
                }}
            )

        if request.url.path.startswith("/v1/models/"):
            return httpx2.Response(200, json={
                "id": "gpt-6.1-terra",
                "object": "model",
                "created": 0,
                "owned_by": "synthetic"
            })

        if request.url.path.endswith("/input_tokens"):
            return httpx2.Response(200, json={
                "object": "response.input_tokens",
                "input_tokens": self.count
            })

        data = json.loads(request.content)
        self.max_output_seen = data["max_output_tokens"]

        return httpx2.Response(200, json={
            "id": "resp_mock",
            "object": "response",
            "created_at": 0,
            "model": "gpt-6.1-terra",
            "status": "completed",
            "service_tier": "default",
            "output": [{
                "type": "message",
                "id": "msg",
                "role": "assistant",
                "status": "completed",
                "content": [{
                    "type": "output_text",
                    "text": json.dumps(self.output),
                    "annotations": []
                }]
            }],
            "usage": {
                "input_tokens": self.count,
                "output_tokens": self.output_tokens,
                "total_tokens": self.count + self.output_tokens,
                "input_tokens_details": {
                    "cached_tokens": 0,
                    "cache_write_tokens": 0
                },
                "output_tokens_details": {
                    "reasoning_tokens": 0
                }
            }
        })

    def executor(self, admission, ledger=None):
        return new_run_executor(
            ledger or self.ledger,
            admission,
            transport=httpx2.MockTransport(self.provider)
        )

    async def execute(self, executor):
        return await executor({
            "input": self.inputs,
            "key": "test-execution"
        })

    def finish_ok(self, ledger, admission, gate):
        self.assertEqual(
            gate.workflow_status, "REVIEW_REQUIRED"
        )

        gate.quota.finish()

        ledger.finish(
            admission.run_id,
            status="REVIEW_REQUIRED",
            validation_result="PASS"
        )

    async def test_two_independent_sdk_mock_runs(self):
        a = self.admit(1)
        b = self.admit(2)

        first, gate_a = self.executor(a)
        second, gate_b = self.executor(b)

        self.assertIsNot(first.budget, second.budget)
        self.assertIsNot(gate_a.quota, gate_b.quota)

        result_a = await self.execute(first)
        self.finish_ok(self.ledger, a, gate_a)

        old_row = self.ledger.get(a.run_id)

        result_b = await self.execute(second)
        self.finish_ok(self.ledger, b, gate_b)

        self.assertEqual(len(self.calls), 6)
        self.assertEqual(self.ledger.get(a.run_id), old_row)

        self.assertNotEqual(
            result_a["snapshot"]["data"]["run_id"],
            result_b["snapshot"]["data"]["run_id"]
        )

        for run in (a, b):
            row = self.ledger.get(run.run_id)
            self.assertEqual(row["generation_requests"], 1)
            self.assertEqual(row["sdk_operations"], 3)
            self.assertEqual(row["status"], "REVIEW_REQUIRED")

    async def test_duplicate_executor_claim_blocked(self):
        a = self.admit(1)

        self.executor(a)

        with self.assertRaisesRegex(
            LedgerError, "RUN_ALREADY_CLAIMED"
        ):
            self.executor(a)

        replay = self.admit(1)

        self.assertFalse(replay.created)

        with self.assertRaisesRegex(
            LedgerError, "EXISTING_RUN_MUST_NOT_REEXECUTE"
        ):
            self.executor(replay)

        self.assertEqual(self.calls, [])

    async def test_input_limit_before_generation(self):
        a = self.admit(1)
        executor, gate = self.executor(a)
        self.count = 8001

        with self.assertRaises(ServiceError) as error:
            await self.execute(executor)

        self.assertEqual(error.exception.code, "INPUT_TOKEN_LIMIT")
        self.assertTrue(gate.quota.halted)
        self.assertEqual(len(self.calls), 2)

        row = self.ledger.get(a.run_id)

        self.assertEqual(row["generation_requests"], 0)
        self.assertEqual(row["unresolved_micros"], 36480)

    async def test_model_access_401_is_classified_without_generation(self):
        admission = self.admit(1)
        executor, gate = self.executor(admission)
        self.provider_status = 401
        with self.assertLogs("pm_commands.multi_run_runtime", level="WARNING") as logs:
            with self.assertRaises(ServiceError) as error:
                await self.execute(executor)
        self.assertEqual(error.exception.code, "MODEL_AUTHENTICATION_FAILED")
        self.assertTrue(gate.budget.halted)
        self.assertEqual(len(self.calls), 1)
        self.assertIn('"stage": "model_access"', logs.output[0])
        self.assertIn('"http_status": 401', logs.output[0])
        row = self.ledger.get(admission.run_id)
        self.assertEqual(row["sdk_operations"], 1)
        self.assertEqual(row["generation_requests"], 0)
        self.assertEqual(row["accounted_micros"], 0)
        self.assertEqual(row["unresolved_micros"], row["reserved_micros"])

    async def test_provider_failure_does_not_poison_next_run(self):
        a = self.admit(1)
        first, gate_a = self.executor(a)

        self.provider_status = 403

        with self.assertRaises(ServiceError):
            await self.execute(first)

        self.assertEqual(len(self.calls), 1)
        self.assertTrue(gate_a.budget.halted)

        self.ledger.finish(
            a.run_id,
            status="BLOCKED",
            validation_result="NOT_TESTED",
            failure_category="PROVIDER"
        )

        self.provider_status = 200

        b = self.admit(2)
        second, gate_b = self.executor(b)

        self.assertFalse(gate_b.budget.halted)

        await self.execute(second)
        self.finish_ok(self.ledger, b, gate_b)

        self.assertEqual(len(self.calls), 4)
        self.assertEqual(
            self.ledger.get(a.run_id)["status"], "BLOCKED"
        )

    async def test_invalid_output_still_blocked_and_cost_preserved(self):
        a = self.admit(1)
        executor, gate = self.executor(a)

        self.output = {
            "approval": "APPROVED",
            "customer_delivery": "SENT"
        }

        with self.assertRaises(ServiceError) as error:
            await self.execute(executor)

        self.assertEqual(error.exception.code, "OUTPUT_INVALID")
        self.assertEqual(gate.workflow_status, "STOPPED")

        row = self.ledger.get(a.run_id)
        self.assertEqual(row["estimated_micros"], 5000)
        self.assertEqual(row["generation_requests"], 1)

        self.ledger.finish(
            a.run_id,
            status="BLOCKED",
            validation_result="FAIL",
            failure_category="VALIDATION"
        )

    async def test_lower_task_policy_applied_to_sdk(self):
        policy = replace(
            default_r1_policy("analyze_inquiry"),
            max_input_tokens=1000,
            max_total_input_tokens=1000,
            max_output_tokens=500,
            max_total_output_tokens=500,
            max_run_cost_usd=Decimal("0.007000")
        )

        self.count = 800
        self.output_tokens = 200

        a = self.admit(1,policy=policy)
        executor, gate = self.executor(a)

        await self.execute(executor)
        self.finish_ok(self.ledger, a, gate)

        self.assertEqual(self.max_output_seen, 500)
        self.assertEqual(
            self.ledger.get(a.run_id)["reserved_micros"],
            7000
        )

    async def test_overdrawn_budget_blocks_pre_reserved_run(self):
        ledger = self.make_ledger("limited.sqlite3", "0.072960")

        a = self.admit(1,ledger=ledger)
        b = self.admit(2,ledger=ledger)

        ledger.before_operation(
            a.run_id, generation=True,
            counted_input=1000, output_bound=500
        )

        with self.assertRaisesRegex(
            LedgerError, "USAGE_BOUND_EXCEEDED"
        ):
            ledger.record_usage(a.run_id,100000,0)

        self.assertLess(
            ledger.summary()["remaining_micros"], 0
        )

        executor, gate = self.executor(b,ledger=ledger)

        with self.assertRaises(ServiceError) as error:
            await self.execute(executor)

        self.assertEqual(
            error.exception.code,
            "CUMULATIVE_BUDGET_LIMIT"
        )
        self.assertEqual(self.calls, [])

    async def test_live_requires_explicit_approval(self):
        ledger = self.make_ledger(
            "live-labelled-test.sqlite3", "4.00",
            mode="openai_live"
        )

        a = self.admit(1,ledger=ledger)

        with self.assertRaisesRegex(
            PolicyError,"LIVE_NOT_APPROVED"
        ):
            new_run_executor(ledger,a)

        self.assertEqual(
            ledger.get(a.run_id)["status"],"RESERVED"
        )

        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
