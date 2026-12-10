"""Isolated SQLite tests. No production ledger or provider calls."""

import hashlib
import json
import tempfile
import unittest

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path

from pm_commands.task_policy import default_r1_policy
from pm_commands.usage_ledger import UsageLedger, LedgerError


class UsageLedgerTests(unittest.TestCase):

    def setUp(self):
        root = Path(".release-local/r1-results").resolve()
        self.temp = tempfile.TemporaryDirectory(
            prefix="mr-ledger-test-",
            dir=root
        )
        self.addCleanup(self.temp.cleanup)

        self.path = Path(self.temp.name) / "usage.sqlite3"

        self.settings = {
            "ledger_id": "ledger_test",
            "budget_usd": "4.00",
            "reconciliation_sha256": "a" * 64,
            "execution_mode": "openai_sdk_mock",
        }

        self.ledger = UsageLedger.provision(
            self.path,
            **self.settings,
            opening_usage_usd="0.010000",
            opening_pending_usd="0.020000"
        )

    def reserve(
        self, n, *, ledger=None, key=None, instruction=None,
        project="PRJ-A", message="MSG-A"
    ):
        ledger = ledger or self.ledger
        instruction = instruction or f"instruction-{n}"
        key = key or f"key-{n}"

        request_digest = hashlib.sha256(
            json.dumps([instruction,project,message]).encode()
        ).hexdigest()

        return ledger.reserve(
            run_id=f"pmhttp_{n:032x}",
            owner_id="admin-test",
            instruction_id=instruction,
            idempotency_key=key,
            request_digest=request_digest,
            project_id=project,
            message_id=message,
            project_revision=1,
            policy=default_r1_policy("analyze_inquiry"),
            model_id="gpt-6.1-terra",
            input_rate=Decimal("0.000001"),
            output_rate=Decimal("0.000005")
        )

    def limited(self, name):
        settings = dict(self.settings)
        settings["budget_usd"] = "0.036480"

        return UsageLedger.provision(
            Path(self.temp.name) / name,
            **settings,
            opening_usage_usd="0",
            opening_pending_usd="0"
        )

    def test_opening_balances_and_independent_runs(self):
        a = self.reserve(1)
        b = self.reserve(2)

        self.assertTrue(a.created and b.created)
        self.assertNotEqual(a.run_id,b.run_id)

        self.assertEqual(
            self.ledger.summary()["remaining_micros"],
            3897040
        )

    def test_duplicate_and_conflicting_request(self):
        a = self.reserve(1)
        before = self.ledger.summary()

        b = self.reserve(
            2,key="key-1",instruction="instruction-1"
        )

        self.assertFalse(b.created)
        self.assertEqual(a.run_id,b.run_id)
        self.assertEqual(before,self.ledger.summary())

        with self.assertRaisesRegex(
            LedgerError,"IDEMPOTENCY_CONFLICT"
        ):
            self.reserve(
                3,key="key-1",instruction="instruction-1",
                message="MSG-B"
            )

    def test_instruction_alias_binding(self):
        first = self.reserve(1)

        alias = self.reserve(
            2,key="alias",instruction="instruction-1"
        )

        self.assertFalse(alias.created)
        self.assertEqual(first.run_id,alias.run_id)

        with self.assertRaisesRegex(
            LedgerError,"IDEMPOTENCY_CONFLICT"
        ):
            self.reserve(3,key="alias")

    def test_budget_limit_before_admission(self):
        ledger = self.limited("limited.sqlite3")

        self.reserve(1,ledger=ledger)

        with self.assertRaisesRegex(
            LedgerError,"CUMULATIVE_BUDGET_LIMIT"
        ):
            self.reserve(2,ledger=ledger)

        self.assertEqual(
            ledger.summary()["remaining_micros"],0
        )

    def test_concurrent_atomic_reservation(self):
        ledger = self.limited("concurrent.sqlite3")

        def attempt(n):
            try:
                return self.reserve(n,ledger=ledger).created
            except LedgerError as exc:
                if str(exc) != "CUMULATIVE_BUDGET_LIMIT":
                    raise
                return False

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(attempt,range(1,5)))

        self.assertEqual(sum(results),1)
        self.assertEqual(
            ledger.summary()["remaining_micros"],0
        )

    def test_usage_and_settlement_without_double_charge(self):
        run = self.reserve(1).run_id
        self.ledger.before_operation(run)
        self.ledger.before_operation(run)
        self.ledger.before_operation(
            run,generation=True,
            counted_input=1987,output_bound=2048
        )

        self.ledger.record_usage(run,1987,725)

        row = self.ledger.get(run)

        self.assertEqual(row["estimated_micros"],5612)
        self.assertEqual(row["unresolved_micros"],30868)
        self.assertEqual(row["sdk_operations"],3)

        self.ledger.finish(
            run,status="REVIEW_REQUIRED",
            validation_result="PASS"
        )

        held = self.ledger.summary()

        self.ledger.reconcile_cost(
            run,confirmed_total_usd="0.005612",
            evidence_sha256="b"*64
        )

        after = self.ledger.summary()

        self.assertEqual(after["confirmed_usage_micros"],15612)
        self.assertEqual(after["unresolved_micros"],20000)

        self.assertEqual(
            after["remaining_micros"] - held["remaining_micros"],
            30868
        )

    def test_restart_preserves_unknown_execution(self):
        run = self.reserve(1).run_id

        self.ledger.before_operation(
            run,generation=True,
            counted_input=1000,output_bound=500
        )

        before = self.ledger.summary()

        reopened = UsageLedger(
            self.path,**self.settings
        )

        self.assertEqual(reopened.recover_interrupted(),1)

        self.assertEqual(
            reopened.get(run)["status"],"OUTCOME_UNKNOWN"
        )

        self.assertEqual(before,reopened.summary())

        replay = self.reserve(
            2,ledger=reopened,
            key="key-1",instruction="instruction-1"
        )

        self.assertFalse(replay.created)
        self.assertEqual(replay.run_id,run)

        with self.assertRaisesRegex(
            LedgerError,"RUN_NOT_ACTIVE"
        ):
            reopened.before_operation(run)

    def test_missing_or_changed_ledger_fails_closed(self):

        missing = Path(self.temp.name) / "missing.sqlite3"

        with self.assertRaisesRegex(LedgerError,"LEDGER_MISSING"):
            UsageLedger(missing,**self.settings)

        self.assertFalse(missing.exists())

        changed = dict(self.settings)
        changed["budget_usd"] = "5.00"

        with self.assertRaisesRegex(
            LedgerError,"LEDGER_CONFIGURATION_MISMATCH"
        ):
            UsageLedger(self.path,**changed)

        with self.assertRaisesRegex(
            LedgerError,"LEDGER_ALREADY_EXISTS"
        ):
            UsageLedger.provision(
                self.path,**self.settings,
                opening_usage_usd="0",
                opening_pending_usd="0"
            )

    def test_operation_limit_and_terminal_protection(self):
        run = self.reserve(1).run_id

        self.ledger.before_operation(run)
        self.ledger.before_operation(run)
        self.ledger.before_operation(
            run,generation=True,
            counted_input=1000,output_bound=500
        )

        self.ledger.record_usage(run,1000,200)

        with self.assertRaisesRegex(
            LedgerError,"SDK_OPERATION_LIMIT"
        ):
            self.ledger.before_operation(run)

        self.ledger.finish(
            run,status="REVIEW_REQUIRED",
            validation_result="PASS"
        )

        with self.assertRaisesRegex(
            LedgerError,"RUN_NOT_ACTIVE"
        ):
            self.ledger.finish(
                run,status="BLOCKED",
                validation_result="FAIL",
                failure_category="VALIDATION"
            )

    def test_bound_violation_keeps_observed_cost(self):
        run = self.reserve(1).run_id

        self.ledger.before_operation(
            run,generation=True,
            counted_input=1000,output_bound=500
        )

        with self.assertRaisesRegex(
            LedgerError,"USAGE_BOUND_EXCEEDED"
        ):
            self.ledger.record_usage(run,1001,200)

        row = self.ledger.get(run)

        self.assertEqual(row["status"],"BLOCKED")
        self.assertEqual(row["estimated_micros"],2001)
        self.assertEqual(row["failure_category"],"LIMIT")

    def test_raw_idempotency_key_not_persisted(self):
        marker = "private-test-key-72914"

        run = self.reserve(1,key=marker).run_id

        self.assertNotIn(
            marker,json.dumps(self.ledger.get(run))
        )

        self.assertNotIn(
            marker.encode(),self.path.read_bytes()
        )


if __name__ == "__main__":
    unittest.main()
