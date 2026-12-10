"""Focused multi-run Office HTTP integration. No paid calls."""

import asyncio
import json
import tempfile
import unittest

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import httpx2

import test_pm_office_http_reader as reader_tests
import test_pm_multi_run_runtime as runtime_tests

from integration.native import NativeAdapter
from pm_commands.office_adapter import (
    OfficeMessageReader, OfficeContextBuilder
)
from pm_commands.office_app import fixture
from pm_commands.office_http_app import create_office_http_app
from pm_commands.office_response import validate_response
from pm_commands.task_policy import (
    TaskPolicyRegistry, default_r1_policy
)
from pm_commands.usage_ledger import UsageLedger


class MultiRunHTTPTests(unittest.IsolatedAsyncioTestCase):

    backend = reader_tests.HTTPReaderTests.backend
    headers = reader_tests.HTTPReaderTests.headers
    post = reader_tests.HTTPReaderTests.post

    async def asyncSetUp(self):

        await reader_tests.HTTPReaderTests.asyncSetUp(self)

        root = Path(".release-local/r1-results").resolve()

        self.temp = tempfile.TemporaryDirectory(
            prefix="mr-http-test-", dir=root
        )

        self.addCleanup(self.temp.cleanup)

        self.settings = {
            "ledger_id": "http_test",
            "budget_usd": "4.00",
            "reconciliation_sha256": "a"*64,
            "execution_mode": "openai_sdk_mock"
        }

        self.ledger = UsageLedger.provision(
            Path(self.temp.name) / "usage.sqlite3",
            **self.settings,
            opening_usage_usd="0",
            opening_pending_usd="0"
        )

        self.outputs = {}

        self.provider_state = SimpleNamespace(
            calls=[],
            count=2000,
            output_tokens=600,
            provider_status=200,
            output=None,
            max_output_seen=None
        )

        await self.prepare_output(
            self.body["project_id"],
            self.body["message_id"]
        )

        await self.rebuild()

    async def asyncTearDown(self):
        await self.app.close()
        await self.client.aclose()

    async def prepare_output(self, pid, mid):

        data = self.data[pid]

        authors = {
            message["author"]
            for message in data["messages"]
        }

        reader = OfficeMessageReader(
            transport=httpx2.MockTransport(
                lambda req: httpx2.Response(
                    200, json=deepcopy(
                        {"items": data["messages"]}
                        if req.url.path.endswith("/messages")
                        else data["project"]
                    )
                )
            ),
            project_ids={pid},
            client_authors={pid: authors}
        )

        try:
            _, inputs = await OfficeContextBuilder(reader).build(
                pid, data["project"]["revision"],
                message_id=mid
            )
        finally:
            await reader.close()

        native = await NativeAdapter("communication").communication(
            {"input": inputs, "key": "sdk-fixture"}
        )

        self.outputs[pid] = native[
            "snapshot"
        ]["data"]["communication_result"]

    def provider(self, request):

        path = request.url.path

        if (
            self.provider_state.provider_status == 200
            and not path.startswith("/v1/models/")
            and not path.endswith("/input_tokens")
        ):
            data = json.loads(request.content)
            info = json.loads(data["input"][0]["content"])
            pid = info["request"]["project_id"]
            self.provider_state.output = self.outputs[pid]

        return runtime_tests.MultiRunRuntimeTests.provider(
            self.provider_state, request
        )

    async def rebuild(
        self, *, registry=None, provider=None
    ):
        await self.app.close()
        await self.client.aclose()

        self.app = create_office_http_app(
            self.token, self.key, self.reader_token,
            transport=httpx2.MockTransport(self.backend),
            clock=lambda: self.now,
            multi_run_ledger=self.ledger,
            policy_registry=registry,
            provider_transport=httpx2.MockTransport(
                provider or self.provider
            )
        )

        self.client = httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=self.app),
            base_url="http://agent.test",
            trust_env=False
        )

    async def poll(self, accepted, body=None):

        self.assertEqual(accepted.status_code, 202, accepted.text)

        validate_response(
            accepted.json(), "POST", "openai_sdk_mock"
        )

        await asyncio.gather(*list(self.app.tasks))

        path = accepted.json()["data"]["poll_path"]

        response = await self.client.get(
            path,
            headers=self.headers(
                body, method="GET", path=path
            )
        )

        self.assertEqual(response.status_code, 200)

        validate_response(
            response.json(), "GET", "openai_sdk_mock"
        )

        return response.json()["data"]

    async def reopen(self):

        await self.app.close()
        await self.client.aclose()

        self.ledger = UsageLedger(
            self.ledger.path, **self.settings
        )

        self.ledger.recover_interrupted()

        await self.rebuild()

    async def test_concurrent_replay_and_explicit_new_run(self):

        other = {
            **self.body,
            "instruction_id": "read-2"
        }

        a, duplicate, b = await asyncio.gather(
            self.post(),
            self.post(),
            self.post(other)
        )

        self.assertEqual(
            a.json()["data"]["run_id"],
            duplicate.json()["data"]["run_id"]
        )

        first = await self.poll(a)
        second = await self.poll(b, other)

        self.assertEqual(first["status"], "REVIEW_REQUIRED")
        self.assertEqual(second["status"], "REVIEW_REQUIRED")
        self.assertNotEqual(first["run_id"], second["run_id"])

        self.assertEqual(len(self.provider_state.calls), 6)

        again = await self.poll(await self.post())

        self.assertEqual(again, first)
        self.assertEqual(len(self.provider_state.calls), 6)

        for report in (first, second):
            self.assertEqual(
                report["report"]["approval"], "NOT_REQUESTED"
            )
            self.assertEqual(
                report["report"]["customer_delivery"], "NOT_REQUESTED"
            )
            self.assertEqual(
                self.ledger.get(report["run_id"])["status"],
                "REVIEW_REQUIRED"
            )

    async def test_other_customer_and_task_policy(self):

        data = fixture()

        data["project"]["project_id"] = "SECOND"
        data["messages"] = data["messages"][1:]

        data["messages"][0].update(
            project_id="SECOND",
            message_id="SECOND-MSG",
            author="client-b"
        )

        self.data["SECOND"] = data

        await self.prepare_output("SECOND", "SECOND-MSG")

        config = {
            task: default_r1_policy(task).snapshot()
            for task in (
                "analyze_inquiry", "prepare_client_questions"
            )
        }

        config["prepare_client_questions"].update(
            max_output_tokens=700,
            max_total_output_tokens=700
        )

        await self.rebuild(
            registry=TaskPolicyRegistry(config)
        )

        first = await self.poll(await self.post())

        body = {
            **self.body,
            "project_id": "SECOND",
            "message_id": "SECOND-MSG",
            "instruction_id": "second-client",
            "command": "prepare_client_questions"
        }

        headers = self.headers(
            body,
            reader_changes={"client_authors": ["client-b"]}
        )

        second = await self.poll(
            await self.post(body, headers), body
        )

        self.assertEqual(first["status"], "REVIEW_REQUIRED")
        self.assertEqual(second["status"], "REVIEW_REQUIRED")
        self.assertEqual(second["report"]["message_ids"], ["SECOND-MSG"])
        self.assertEqual(
            second["report"]["task_type"],
            "prepare_client_questions"
        )

        self.assertEqual(
            self.provider_state.max_output_seen, 700
        )

        row = self.ledger.get(second["run_id"])

        self.assertEqual(row["task_id"], "prepare_client_questions")
        self.assertEqual(row["reserved_micros"], 23000)

    async def test_restart_replay_does_not_regenerate(self):

        first = await self.poll(await self.post())

        old = self.ledger.get(first["run_id"])

        await self.reopen()

        replay = await self.poll(await self.post())

        self.assertEqual(replay["run_id"], first["run_id"])
        self.assertEqual(replay["status"], "OUTCOME_UNKNOWN")
        self.assertIsNone(replay["report"])

        self.assertEqual(len(self.provider_state.calls), 3)
        self.assertEqual(self.ledger.get(first["run_id"]), old)

        changed = {
            **self.body,
            "command": "prepare_client_questions"
        }

        response = await self.post(changed)
        self.assertEqual(response.status_code, 409)

        new = {**self.body, "instruction_id": "fresh-after-restart"}
        result = await self.poll(await self.post(new), new)

        self.assertEqual(result["status"], "REVIEW_REQUIRED")
        self.assertNotEqual(result["run_id"], first["run_id"])
        self.assertEqual(len(self.provider_state.calls), 6)

    async def test_budget_denial_is_durable_and_cost_free(self):

        self.settings = {
            **self.settings,
            "budget_usd": "0.036480"
        }

        self.ledger = UsageLedger.provision(
            Path(self.temp.name) / "limited.sqlite3",
            **self.settings,
            opening_usage_usd="0",
            opening_pending_usd="0"
        )

        await self.rebuild()

        first = await self.poll(await self.post())
        self.assertEqual(first["status"], "REVIEW_REQUIRED")

        body = {**self.body, "instruction_id": "over-budget"}

        denied = await self.poll(
            await self.post(body), body
        )

        self.assertEqual(denied["status"], "BLOCKED")
        self.assertEqual(
            denied["report"]["errors"],
            ["CUMULATIVE_BUDGET_LIMIT"]
        )

        row = self.ledger.get(denied["run_id"])

        self.assertEqual(row["reserved_micros"], 0)
        self.assertEqual(row["generation_requests"], 0)
        self.assertEqual(
            self.ledger.summary()["remaining_micros"], 0
        )

        await self.reopen()

        replay = await self.poll(
            await self.post(body), body
        )

        self.assertEqual(replay, denied)
        self.assertEqual(len(self.provider_state.calls), 3)

    async def test_unsupported_and_disabled_tasks(self):

        config = {
            task: default_r1_policy(task).snapshot()
            for task in (
                "analyze_inquiry", "prepare_client_questions"
            )
        }

        config["prepare_client_questions"]["enabled"] = False

        await self.rebuild(
            registry=TaskPolicyRegistry(config)
        )

        for n, command, code in (
            (1, "prepare_invoice", "TASK_NOT_ALLOWED"),
            (2, "prepare_client_questions", "TASK_DISABLED"),
            (3, "unsupported command", "AMBIGUOUS_COMMAND")
        ):
            body = {
                **self.body,
                "instruction_id": f"deny-{n}",
                "command": command
            }

            result = await self.poll(
                await self.post(body), body
            )

            self.assertEqual(result["status"], "BLOCKED")
            self.assertEqual(result["report"]["errors"], [code])

            row = self.ledger.get(result["run_id"])
            self.assertEqual(row["reserved_micros"], 0)
            self.assertEqual(row["failure_code"], code)

        self.assertEqual(self.provider_state.calls, [])
        self.assertEqual(self.calls, [])

    async def test_validation_and_provider_failures_are_isolated(self):

        pid = self.body["project_id"]
        valid = deepcopy(self.outputs[pid])

        self.outputs[pid] = {
            "approval": "APPROVED",
            "customer_delivery": "SENT"
        }

        bad = await self.poll(await self.post())

        self.assertEqual(bad["status"], "BLOCKED")
        self.assertEqual(
            bad["report"]["errors"], ["OUTPUT_INVALID"]
        )

        row = self.ledger.get(bad["run_id"])

        self.assertEqual(row["failure_category"], "VALIDATION")
        self.assertEqual(row["validation_result"], "FAIL")
        self.assertEqual(row["estimated_micros"], 5000)

        self.outputs[pid] = valid
        self.provider_state.provider_status = 403

        failed_body = {
            **self.body,
            "instruction_id": "provider-failure"
        }

        failed = await self.poll(
            await self.post(failed_body), failed_body
        )

        self.assertEqual(failed["status"], "BLOCKED")
        self.assertEqual(failed["source"], "openai_sdk_mock")

        self.provider_state.provider_status = 200

        success_body = {
            **self.body,
            "instruction_id": "independent-next"
        }

        success = await self.poll(
            await self.post(success_body), success_body
        )

        self.assertEqual(success["status"], "REVIEW_REQUIRED")
        self.assertEqual(len(self.provider_state.calls), 7)

    async def test_final_context_validation_still_required(self):

        def changing(req):

            if len(self.calls) == 3:
                self.data[self.body["project_id"]][
                    "messages"
                ][1]["body"] = "Changed after initial read"

            return self.backend(req)

        self.app.router.transport = httpx2.MockTransport(changing)

        result = await self.poll(await self.post())

        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(
            result["report"]["errors"], ["CONTEXT_CHANGED"]
        )

        row = self.ledger.get(result["run_id"])

        self.assertEqual(row["status"], "BLOCKED")
        self.assertEqual(row["failure_category"], "CONTEXT")
        self.assertEqual(row["generation_requests"], 1)

    async def test_cancelled_generation_preserves_unknown_cost(self):

        entered = asyncio.Event()

        async def hold(request):

            path = request.url.path

            if (
                not path.startswith("/v1/models/")
                and not path.endswith("/input_tokens")
            ):
                self.provider_state.calls.append(path)
                entered.set()
                await asyncio.Event().wait()

            return self.provider(request)

        await self.rebuild(provider=hold)

        accepted = await self.post()

        self.assertEqual(accepted.status_code, 202)

        await asyncio.wait_for(entered.wait(), timeout=10)

        rid = accepted.json()["data"]["run_id"]

        await self.app.close()

        row = self.ledger.get(rid)

        self.assertEqual(row["status"], "OUTCOME_UNKNOWN")
        self.assertEqual(row["generation_requests"], 1)
        self.assertEqual(row["unresolved_micros"], 36480)

        await self.reopen()

        replay = await self.poll(await self.post())

        self.assertEqual(replay["run_id"], rid)
        self.assertEqual(replay["status"], "OUTCOME_UNKNOWN")
        self.assertEqual(len(self.provider_state.calls), 3)

    async def test_authentication_and_run_ownership(self):

        client = await self.post(
            headers=self.headers(
                actor_changes={"role": "CLIENT"}
            )
        )

        self.assertEqual(client.status_code, 403)

        forged = await self.post(
            headers=self.headers(
                reader_changes={"message_id": "OTHER"}
            )
        )

        self.assertEqual(forged.status_code, 403)

        self.assertEqual(self.provider_state.calls, [])
        self.assertEqual(self.calls, [])

        self.assertEqual(
            self.ledger.summary()["remaining_micros"],
            4000000
        )

        accepted = await self.post()
        result = await self.poll(accepted)

        path = result["poll_path"]

        forbidden = await self.client.get(
            path,
            headers=self.headers(
                method="GET", path=path,
                actor_changes={"sub": "other-admin"}
            )
        )

        self.assertEqual(forbidden.status_code, 403)



    async def test_response_model_mismatch_preserves_usage(self):

        original = self.provider

        def mismatched(request):
            response = original(request)

            if request.url.path.endswith("/responses"):
                data = response.json()
                data["model"] = "unexpected-model"
                return httpx2.Response(200, json=data)

            return response

        await self.rebuild(provider=mismatched)

        result = await self.poll(await self.post())

        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(
            result["report"]["errors"],
            ["MODEL_RESPONSE_MISMATCH"]
        )

        row = self.ledger.get(result["run_id"])

        self.assertEqual(row["failure_category"], "PROVIDER")
        self.assertEqual(row["generation_requests"], 1)
        self.assertEqual(row["estimated_micros"], 5000)
        self.assertEqual(row["unresolved_micros"], 31480)
        self.assertEqual(len(self.provider_state.calls), 3)


if __name__ == "__main__":
    unittest.main()
