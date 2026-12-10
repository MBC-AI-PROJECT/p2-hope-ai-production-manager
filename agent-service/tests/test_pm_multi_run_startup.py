"""Startup, evidence and ownership tests. No real server or provider."""

import hashlib
import json
import os
import shutil
import socket
import tempfile
import unittest

from copy import deepcopy
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from pm_commands import multi_run_startup as startup
from pm_commands.office_http_app import from_env
from pm_commands.multi_run_http import MultiRunHTTPApp
from pm_commands.task_policy import default_r1_policy
from pm_commands.usage_ledger import LedgerError


class MultiRunStartupTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):

        root = Path(".release-local/r1-results").resolve()

        self.temp = tempfile.TemporaryDirectory(
            prefix="mr-startup-test-", dir=root
        )

        self.addCleanup(self.temp.cleanup)

        self.directory = Path(self.temp.name).resolve()
        self.path = self.directory / startup.LEDGER

        self.manifest = {
            "schema_version": 1,
            "ledger_id": "approved_test_ledger",
            "execution_host": socket.gethostname(),
            "ledger_path": str(self.path),
            "budget_usd": "4.00",
            "legacy_runs": [],
            "policies": {
                task: default_r1_policy(task).snapshot()
                for task in (
                    "analyze_inquiry",
                    "prepare_client_questions"
                )
            }
        }

        for kind, accounted, pending in (
            ("initial_r1", "0.005612", "0.030868"),
            ("pr18_hotfix", "0.006000", "0.030480")
        ):
            name = kind + ".json"

            raw = json.dumps({
                "model": "gpt-6.1-terra",
                "status": "RESPONSE_RECEIVED",
                "http_operations": 3,
                "generation_requests": 1,
                "reserved_usd": "0.036480",
                "actual_estimate_usd": accounted
            }).encode()

            (self.directory / name).write_bytes(raw)

            self.manifest["legacy_runs"].append({
                "kind": kind,
                "file": name,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "accounted_usd": accounted,
                "unresolved_usd": pending,
                "settlement_evidence": None
            })

        self.write_manifest()

    def write_manifest(self):

        raw = json.dumps(
            self.manifest, sort_keys=True
        ).encode()

        (self.directory / startup.APPROVAL).write_bytes(raw)

        self.approval = hashlib.sha256(raw).hexdigest()

    def provision(self):
        return startup.provision_approved_ledger(
            self.directory, self.approval
        )

    def open_runtime(self):
        return startup.open_for_runtime(
            self.directory, self.approval
        )

    def load(self):
        return startup.load_manifest(
            self.directory, self.approval
        )

    def test_opening_balances_and_legacy_protection(self):

        old = {
            item["file"]:
                (self.directory / item["file"]).read_bytes()
            for item in self.manifest["legacy_runs"]
        }

        self.provision()

        owner, ledger, registry = self.open_runtime()

        try:
            totals = ledger.summary()

            self.assertEqual(
                totals["confirmed_usage_micros"], 11612
            )
            self.assertEqual(
                totals["unresolved_micros"], 61348
            )
            self.assertEqual(
                totals["remaining_micros"], 3927040
            )
            self.assertEqual(
                registry.select("analyze_inquiry").max_generations,
                1
            )
        finally:
            owner.close()

        for name, raw in old.items():
            self.assertEqual(
                (self.directory / name).read_bytes(), raw
            )

    def test_hash_and_modified_evidence_blocked(self):

        with self.assertRaisesRegex(
            LedgerError, "APPROVAL_HASH_MISMATCH"
        ):
            startup.load_manifest(self.directory, "b"*64)

        self.provision()

        path = self.directory / "initial_r1.json"
        path.write_bytes(path.read_bytes() + b" ")

        with self.assertRaisesRegex(
            LedgerError, "LEGACY_EVIDENCE_HASH_MISMATCH"
        ):
            self.open_runtime()

    def test_missing_evidence_and_understated_cost(self):

        old = deepcopy(self.manifest)

        self.manifest["legacy_runs"].pop()
        self.write_manifest()

        with self.assertRaisesRegex(
            LedgerError, "REQUIRED_LEGACY_EVIDENCE_MISSING"
        ):
            self.load()

        self.manifest = old

        self.manifest["legacy_runs"][0]["accounted_usd"] = "0"
        self.write_manifest()

        with self.assertRaisesRegex(
            LedgerError, "LEGACY_USAGE_UNDERCOUNT"
        ):
            self.load()

        self.manifest["legacy_runs"][0]["accounted_usd"] = "0.005612"
        self.manifest["legacy_runs"][0]["unresolved_usd"] = "0"
        self.write_manifest()

        with self.assertRaisesRegex(
            LedgerError, "LEGACY_RESERVATION_UNDERCOUNT"
        ):
            self.load()

    def test_host_and_path_binding(self):

        self.manifest["execution_host"] += "-other"
        self.write_manifest()

        with self.assertRaisesRegex(
            LedgerError, "LEDGER_HOST_MISMATCH"
        ):
            self.load()

        self.manifest["execution_host"] = socket.gethostname()
        self.manifest["ledger_path"] = str(
            self.directory / "other.sqlite3"
        )

        self.write_manifest()

        with self.assertRaisesRegex(
            LedgerError, "LEDGER_PATH_MISMATCH"
        ):
            self.load()

    def test_no_auto_initialization_or_reprovision(self):

        with self.assertRaisesRegex(
            LedgerError, "LEDGER_NOT_PROVISIONED"
        ):
            self.open_runtime()

        self.assertFalse(self.path.exists())

        self.provision()
        self.path.unlink()

        with self.assertRaisesRegex(
            LedgerError, "LEDGER_MISSING"
        ):
            self.open_runtime()

        with self.assertRaisesRegex(
            LedgerError, "LEDGER_ALREADY_PROVISIONED"
        ):
            self.provision()

        self.assertFalse(self.path.exists())

    def test_exclusive_runtime_owner(self):

        self.provision()
        owner, _, _ = self.open_runtime()

        try:
            with self.assertRaisesRegex(
                LedgerError, "LEDGER_OWNER_BUSY"
            ):
                self.open_runtime()
        finally:
            owner.close()

        second, _, _ = self.open_runtime()
        second.close()

    def test_replaced_database_blocked(self):

        self.provision()

        copy = self.directory / "replacement.sqlite3"

        shutil.copyfile(self.path, copy)
        os.replace(copy, self.path)

        with self.assertRaisesRegex(
            LedgerError, "LEDGER_FILE_ID_MISMATCH"
        ):
            self.open_runtime()

    def test_settlement_requires_matching_evidence(self):

        item = self.manifest["legacy_runs"][0]
        item["unresolved_usd"] = "0"

        raw = b"synthetic approved settlement evidence"

        (self.directory / "settlement.txt").write_bytes(raw)

        item["settlement_evidence"] = {
            "file": "settlement.txt",
            "sha256": hashlib.sha256(raw).hexdigest()
        }

        self.write_manifest()

        self.assertEqual(
            self.load().opening_pending, 30480
        )

        (self.directory / "settlement.txt").write_bytes(
            b"changed"
        )

        with self.assertRaisesRegex(
            LedgerError, "LEGACY_EVIDENCE_HASH_MISMATCH"
        ):
            self.load()

    def test_live_approval_and_legacy_bypass_blocked(self):

        with patch.dict(os.environ, {
            "P2_PM_MODEL_MODE": "openai_live",
            "P2_PM_LIVE_EXECUTION_POLICY": "controlled_multi_run"
        }, clear=True):
            with self.assertRaisesRegex(
                ValueError, "LIVE_NOT_APPROVED"
            ):
                from_env()

        self.provision()

        with patch.object(
            startup, "runtime_directory",
            return_value=self.directory
        ), patch.dict(os.environ, {
            "P2_PM_MODEL_MODE": "openai_live"
        }, clear=True):
            with self.assertRaisesRegex(
                ValueError, "MULTI_RUN_LEDGER_ALREADY_PROVISIONED"
            ):
                from_env()

    async def test_factory_recovers_interrupted_run(self):

        ledger = self.provision()

        run = ledger.reserve(
            run_id="pmhttp_" + "a"*32,
            owner_id="admin-test",
            instruction_id="instruction-test",
            idempotency_key="key-test",
            request_digest="b"*64,
            project_id="PRJ-A",
            message_id="MSG-A",
            project_revision=1,
            policy=default_r1_policy("analyze_inquiry"),
            model_id="gpt-6.1-terra",
            input_rate=Decimal("0.000001"),
            output_rate=Decimal("0.000005")
        )

        ledger.before_operation(
            run.run_id, generation=True,
            counted_input=1000, output_bound=500
        )

        before = ledger.summary()

        env = {
            "P2_PM_MODEL_MODE": "openai_live",
            "P2_PM_LIVE_EXECUTION_POLICY": "controlled_multi_run",
            "P2_PM_LIVE_APPROVED": "1",
            "P2_PM_MULTI_RUN_APPROVED": "1",
            "OPENAI_MODEL": "gpt-6.1-terra",
            "OPENAI_API_KEY": "synthetic-placeholder",
            "P2_PM_MULTI_RUN_MANIFEST_SHA256": self.approval,
            "P2_PM_SERVICE_TOKEN": "a"*48,
            "P2_PM_ACTOR_HMAC_KEY": "b"*48,
            "P2_OFFICE_READER_SERVICE_TOKEN": "c"*48,
            "P2_OFFICE_READER_AUDIENCE": "office-backend-8003",
            "P2_OFFICE_READER_BASE_URL": "http://127.0.0.1:8003"
        }

        with patch.object(
            startup, "runtime_directory",
            return_value=self.directory
        ), patch.dict(os.environ, env, clear=True):

            app = from_env()

            try:
                self.assertIsInstance(app, MultiRunHTTPApp)

                self.assertEqual(
                    ledger.get(run.run_id)["status"],
                    "OUTCOME_UNKNOWN"
                )

                self.assertEqual(ledger.summary(), before)

                with self.assertRaisesRegex(
                    LedgerError, "LEDGER_OWNER_BUSY"
                ):
                    self.open_runtime()

            finally:
                await app.close()

        owner, _, _ = self.open_runtime()
        owner.close()

    async def test_port_failure_prevents_factory_startup(self):

        from pm_commands.serve_office_http import main

        with patch(
            "pm_commands.serve_office_http.reserve_port",
            side_effect=OSError("synthetic port occupied")
        ), patch(
            "pm_commands.serve_office_http.from_env"
        ) as factory:

            with self.assertRaises(OSError):
                await main()

            factory.assert_not_called()


if __name__ == "__main__":
    unittest.main()
