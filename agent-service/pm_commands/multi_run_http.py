"""Opt-in Office HTTP multi-run host.

Existing authentication, signed Reader grants and response schema remain
unchanged. Reports remain process-local. Admission and costs are durable.
"""

import asyncio
from copy import deepcopy
from uuid import uuid4

import httpx2
from jsonschema import Draft202012Validator

from agent_runtime import ServiceError, canonical_hash

from .http_api import PMHTTPApp
from .office_reader_http import ReaderGrant
from .office_response import validate_response
from .router import resolve_command
from .task_policy import (
    TaskPolicyRegistry, SUPPORTED_TASKS, PolicyError
)
from .usage_ledger import (
    UsageLedger, LedgerError, ACTIVE, DENIAL_CATEGORIES
)
from .multi_run_runtime import new_run_executor
from .providers.openai_candidate import (
    MODEL_ID, INPUT_USD, OUTPUT_USD
)


class UnboundRun:
    """Never use a fake or shared executor in the multi-run host."""

    def __init__(self, source):
        self.source = source

    async def __call__(self, payload):
        raise ServiceError("RUN_EXECUTOR_NOT_BOUND", 409)


def blocked_report(record, task, code):
    return {
        "project_id": record["project_id"],
        "instruction_id": record["instruction_id"],
        "run_id": record["run_id"],
        "task_type": task,
        "status": "BLOCKED",
        "source": "not_executed",
        "human_review_required": True,
        "customer_delivery": "NOT_REQUESTED",
        "approval": "NOT_REQUESTED",
        "writes_performed": False,
        "errors": [code],
        "message_ids": [],
        "source_message_ids": [],
        "document_refs": [],
        "source_evidence": [],
        "inquiry_summary": None,
        "confirmed_conditions": {},
        "missing_information": [],
        "client_questions_draft": None,
        "next_task_suggestions": [],
        "message_id": record["message_id"],
        "project_revision": record["project_revision"],
        "input_source": "office_message",
        "visibility": "ADMIN_INTERNAL",
        "stop_reason": code
    }


def failure_category(report):
    errors = set(report.get("errors", []))

    if "OUTPUT_INVALID" in errors:
        return "VALIDATION", "FAIL"

    if errors & {
        "CONTEXT_CHANGED", "STALE_VERSION",
        "MESSAGE_PROJECT_MISMATCH", "PROJECT_MISMATCH",
        "MESSAGE_REVISION_INVALID", "AGENT_CONTEXT_MISMATCH",
        "MESSAGE_NOT_FOUND", "CONTEXT_INCOMPLETE"
    }:
        return "CONTEXT", "FAIL"

    if errors & {
        "FORBIDDEN", "UNAUTHENTICATED",
        "MESSAGE_AUTHOR_FORBIDDEN"
    }:
        return "AUTHORIZATION", "NOT_TESTED"

    if errors & {
        "CUMULATIVE_BUDGET_LIMIT",
        "RUN_COST_LIMIT_EXCEEDED", "COST_OR_CALL_LIMIT"
    }:
        return "BUDGET", "NOT_TESTED"

    if errors & {
        "INPUT_TOKEN_LIMIT", "OUTPUT_TOKEN_LIMIT",
        "TOTAL_INPUT_TOKEN_LIMIT", "TOTAL_OUTPUT_TOKEN_LIMIT",
        "SDK_OPERATION_LIMIT", "GENERATION_LIMIT",
        "USAGE_BOUND_EXCEEDED"
    }:
        return "LIMIT", "NOT_TESTED"

    if errors & {"TIME_LIMIT", "RUN_TIMEOUT"}:
        return "TIMEOUT", "NOT_TESTED"

    if errors & {
        "MODEL_TRANSPORT_ERROR", "MODEL_AUTHENTICATION_FAILED", "MODEL_INCOMPLETE",
        "MODEL_REFUSAL", "MODEL_ACCESS_MISMATCH",
        "MODEL_RESPONSE_MISMATCH", "USAGE_UNAVAILABLE",
        "CACHE_POLICY_INVALID", "SERVICE_TIER_INVALID"
    }:
        return "PROVIDER", "NOT_TESTED"

    return "INTERNAL", "NOT_TESTED"


class MultiRunHTTPApp(PMHTTPApp):

    def __init__(
        self, router, *, authorize, ledger,
        policy_registry=None, provider_transport=None,
        allow_live=False
    ):
        if type(ledger) is not UsageLedger:
            raise ValueError("LEDGER_REQUIRED")

        if policy_registry is not None and (
            type(policy_registry) is not TaskPolicyRegistry
        ):
            raise ValueError("INVALID_POLICY_REGISTRY")

        if ledger.mode == "openai_sdk_mock":
            if (
                type(provider_transport) is not httpx2.MockTransport
                or allow_live is not False
                or type(router.transport) not in (
                    httpx2.MockTransport, httpx2.ASGITransport
                )
            ):
                raise ValueError("MOCK_TRANSPORT_REQUIRED")

        elif ledger.mode == "openai_live":
            if allow_live is not True or provider_transport is not None:
                raise ValueError("LIVE_NOT_APPROVED")

        else:
            raise ValueError("INVALID_EXECUTION_MODE")

        super().__init__(
            router, authorize=authorize,
            allow_live=allow_live
        )

        self.ledger = ledger
        self.registry = policy_registry or TaskPolicyRegistry()
        self.provider_transport = provider_transport
        self.allow_live = allow_live

        self.execution_lock = asyncio.Lock()
        self.admitted_runs = set()
        self.ledger_failed = False

    def wire_check(self, record):
        data = self._accepted(record)["data"]

        data.update(
            report=deepcopy(record["report"]),
            error=record.get("error")
        )

        validate_response(
            {"data": data}, "GET", self.ledger.mode
        )

    def admission(self, request, principal, key, digest):

        common = {
            "run_id": "pmhttp_" + uuid4().hex,
            "owner_id": principal.principal_id,
            "instruction_id": request["instruction_id"],
            "idempotency_key": key,
            "request_digest": digest,
            "project_id": request["project_id"],
            "message_id": request["message_id"],
            "project_revision": request["expected_project_revision"],
            "model_id": MODEL_ID,
            "input_rate": INPUT_USD,
            "output_rate": OUTPUT_USD
        }

        task = resolve_command(request["command"])

        if task is None:
            return self.ledger.deny(
                **common, task_id="unresolved",
                code="AMBIGUOUS_COMMAND"
            )

        if task not in SUPPORTED_TASKS:
            return self.ledger.deny(
                **common, task_id=task,
                code="TASK_NOT_ALLOWED"
            )

        try:
            policy = self.registry.select(task)
        except PolicyError as exc:
            if str(exc) != "TASK_DISABLED":
                raise
            return self.ledger.deny(
                **common, task_id=task,
                code="TASK_DISABLED"
            )

        try:
            return self.ledger.reserve(
                **common, policy=policy
            )

        except (LedgerError, PolicyError) as exc:
            code = str(exc)

            if code not in {
                "CUMULATIVE_BUDGET_LIMIT",
                "RUN_COST_LIMIT_EXCEEDED"
            }:
                raise

            return self.ledger.deny(
                **common, task_id=task,
                code=code, policy=policy
            )

    async def _submit(
        self, request, principal, key,
        execution_context=None
    ):
        if (
            not Draft202012Validator(
                self.router.request_schema
            ).is_valid(request)
            or type(request["expected_project_revision"]) is not int
        ):
            raise ServiceError("INVALID_INPUT", 422)

        for permission in ("pm:command", "read", "run"):
            principal.require(
                request["project_id"], permission
            )

        if type(execution_context) is not ReaderGrant:
            raise ServiceError("UNAUTHENTICATED", 401)

        digest = canonical_hash(request)
        identity = (principal.principal_id, key)
        instruction = (
            principal.principal_id,
            request["instruction_id"]
        )

        async with self.lock:

            if self.closing:
                raise ServiceError("SERVICE_STOPPING", 503)

            if self.ledger_failed:
                raise ServiceError("INTERNAL_ERROR", 503)

            previous_key = self.keys.get(identity)
            previous_instruction = self.instructions.get(instruction)

            if (
                previous_key and previous_instruction
                and previous_key != previous_instruction
            ):
                raise ServiceError("IDEMPOTENCY_CONFLICT", 409)

            previous = previous_key or previous_instruction

            if previous and self.jobs[previous]["digest"] != digest:
                raise ServiceError("IDEMPOTENCY_CONFLICT", 409)

            if identity not in self.keys and len(self.keys) >= 1000:
                raise ServiceError("RUN_CAPACITY_EXCEEDED", 503)

            try:
                admission = self.ledger.replay(
                    owner_id=principal.principal_id,
                    instruction_id=request["instruction_id"],
                    idempotency_key=key,
                    request_digest=digest
                )

                if previous and (
                    admission is None
                    or admission.run_id != previous
                ):
                    raise LedgerError("DURABLE_BINDING_MISMATCH")

                if admission is not None:
                    old = self.jobs.get(admission.run_id)

                    if old is not None:
                        if (
                            old["owner"] != principal.principal_id
                            or old["digest"] != digest
                        ):
                            raise LedgerError("DURABLE_BINDING_MISMATCH")

                        self.keys[identity] = admission.run_id
                        self.instructions[instruction] = admission.run_id

                        return self._accepted(old), 202

                if len(self.jobs) >= self.capacity:
                    raise ServiceError("RUN_CAPACITY_EXCEEDED", 503)

                if admission is None:
                    admission = self.admission(
                        request, principal, key, digest
                    )

                row = self.ledger.get(admission.run_id)

            except (LedgerError, PolicyError) as exc:

                if str(exc) == "IDEMPOTENCY_CONFLICT":
                    raise ServiceError(
                        "IDEMPOTENCY_CONFLICT", 409
                    ) from None

                self.ledger_failed = True
                raise ServiceError("INTERNAL_ERROR", 503) from None

            rid = admission.run_id

            record = {
                "run_id": rid,
                "project_id": request["project_id"],
                "message_id": request["message_id"],
                "project_revision": request["expected_project_revision"],
                "instruction_id": request["instruction_id"],
                "status": "QUEUED",
                "source": self.ledger.mode,
                "owner": principal.principal_id,
                "digest": digest,
                "report": None,
                "durability": "PROCESS_LOCAL_ONLY"
            }

            if row["status"] == "BLOCKED" and row["reserved_micros"] == 0:

                code = row["failure_code"]

                if code not in DENIAL_CATEGORIES:
                    self.ledger_failed = True
                    raise ServiceError("INTERNAL_ERROR", 503)

                task = (
                    None if row["task_id"] == "unresolved"
                    else row["task_id"]
                )

                record.update(
                    status="BLOCKED",
                    source="not_executed",
                    report=blocked_report(record, task, code)
                )

                self.wire_check(record)

            elif not admission.created:

                # The original cost/run record remains intact.
                # A missing process-local report cannot be regenerated
                # merely because an old HTTP request was replayed.
                record.update(
                    status="OUTCOME_UNKNOWN",
                    error="EXECUTION_INTERRUPTED"
                )

            else:
                if row["status"] != "RESERVED":
                    self.ledger_failed = True
                    raise ServiceError("INTERNAL_ERROR", 503)

                self.admitted_runs.add(rid)

            self.jobs[rid] = record
            self.keys[identity] = rid
            self.instructions[instruction] = rid

            if record["status"] == "QUEUED":
                task = asyncio.create_task(
                    self._run_admitted(
                        rid, deepcopy(request), principal,
                        execution_context, admission
                    )
                )

                self.tasks.add(task)
                task.add_done_callback(self.tasks.discard)

            return self._accepted(record), 202

    async def execute_bound(
        self, request, principal, grant, admission
    ):
        # Serialize model execution initially, while admission and
        # durable cost reservation support concurrent requests.
        async with self.execution_lock:

            if self.ledger_failed:
                raise LedgerError("LEDGER_UNAVAILABLE")

            executor, gate = new_run_executor(
                self.ledger,
                admission,
                transport=self.provider_transport,
                approved=self.allow_live
            )

            report = await asyncio.wait_for(
                self.router.execute_scoped(
                    request, principal, grant,
                    communication=executor
                ),
                timeout=gate.policy.max_run_duration
            )

            return report, gate

    def unknown(self, rid, category="INTERRUPTED"):

        try:
            row = self.ledger.get(rid)

            if row["status"] in ACTIVE:
                self.ledger.finish(
                    rid,
                    status="OUTCOME_UNKNOWN",
                    validation_result="NOT_TESTED",
                    failure_category=category
                )

        except LedgerError:
            self.ledger_failed = True

        self.jobs[rid].update(
            status="OUTCOME_UNKNOWN",
            source=self.ledger.mode,
            report=None,
            error="EXECUTION_INTERRUPTED"
        )

    async def _run_admitted(
        self, rid, request, principal, grant, admission
    ):
        record = self.jobs[rid]
        record["status"] = "RUNNING"

        try:
            report, gate = await asyncio.wait_for(
                self.execute_bound(
                    request, principal, grant, admission
                ),
                timeout=self.job_timeout
            )

            report["execution_run_id"] = report["run_id"]
            report["run_id"] = rid

            candidate = {
                **record,
                "status": report["status"],
                "source": report["source"],
                "report": report,
                "error": None
            }

            self.wire_check(candidate)

            row = self.ledger.get(rid)

            if row["pending_input"] is not None:
                self.unknown(rid, "PROVIDER")
                return

            if report["status"] == "OUTCOME_UNKNOWN":
                self.unknown(rid)
                return

            if report["status"] == "REVIEW_REQUIRED":

                if gate.workflow_status != "REVIEW_REQUIRED":
                    raise LedgerError("WORKFLOW_STATE_MISMATCH")

                gate.quota.finish()

                self.ledger.finish(
                    rid,
                    status="REVIEW_REQUIRED",
                    validation_result="PASS"
                )

            elif row["status"] in ACTIVE:

                category, validation = failure_category(report)

                self.ledger.finish(
                    rid,
                    status=report["status"],
                    validation_result=validation,
                    failure_category=category
                )

            elif not (
                row["status"] == "BLOCKED"
                and report["status"] == "BLOCKED"
            ):
                raise LedgerError("TERMINAL_STATE_MISMATCH")

            # Publish only after final validation and ledger update.
            record.update(candidate)

        except asyncio.CancelledError:
            self.unknown(rid)

        except asyncio.TimeoutError:
            self.unknown(rid, "TIMEOUT")

        except LedgerError:
            self.ledger_failed = True
            self.unknown(rid, "INTERNAL")

        except Exception:
            self.unknown(rid, "INTERNAL")

    async def close(self):
        if getattr(self, "_fully_closed", False):
            return

        self._fully_closed = True

        try:
            await super().close()

            for rid in tuple(self.admitted_runs):
                try:
                    if self.ledger.get(rid)["status"] in ACTIVE:
                        self.unknown(rid)
                except LedgerError:
                    self.ledger_failed = True

        finally:
            owner = getattr(self, "startup_owner", None)

            if owner is not None:
                self.startup_owner = None
                owner.close()
