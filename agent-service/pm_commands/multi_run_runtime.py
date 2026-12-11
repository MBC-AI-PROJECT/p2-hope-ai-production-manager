"""Independent per-run R1 execution.

The durable ledger reserves cost before SDK calls.
HTTP ownership and terminal report finalization are handled by the host.
"""

import asyncio
import json
import logging
from decimal import Decimal

import httpx2

from communication_harness import Limits

from .communication import CommunicationExecutor
from .task_policy import (
    TaskPolicy, TaskPolicyRegistry,
    RunQuota, PolicyError,
    SUPPORTED_TASKS, default_r1_policy,
)
from .usage_ledger import LedgerError, micros
from .providers.openai_candidate import (
    ExperimentBudget, OpenAIError, MODEL_ID,
    INPUT_USD, OUTPUT_USD, safe_error_diagnostics,
)


logger = logging.getLogger(__name__)


class RunExecutionGate:

    def __init__(self, ledger, row):
        self.ledger = ledger
        self.run_id = row["run_id"]

        policy = TaskPolicy.from_mapping(
            json.loads(row["policy_json"])
        )

        config = {
            task: default_r1_policy(task).snapshot()
            for task in SUPPORTED_TASKS
        }
        config[policy.task_id] = policy.snapshot()

        self.policy = TaskPolicyRegistry(config).select(row["task_id"])

        if (
            self.policy != policy
            or row["policy_version"] != policy.policy_version
            or row["model_id"] != MODEL_ID
            or row["execution_mode"] != ledger.mode
            or row["input_rate_micros"] != micros(INPUT_USD)
            or row["output_rate_micros"] != micros(OUTPUT_USD)
        ):
            raise PolicyError("RUN_POLICY_MISMATCH")

        self.reserved_usd = (
            Decimal(row["reserved_micros"]) / Decimal(1000000)
        )

        self.quota = RunQuota(policy)
        self.budget = ExperimentBudget(
            max_requests=policy.max_sdk_operations,
            max_usd=float(policy.max_run_cost_usd)
        )

        self.used = False
        self.workflow_status = "NOT_STARTED"

    def stop(self):
        self.quota.abort()
        self.budget.halted = True

    def operation(self):
        self.quota.before_sdk_operation()
        self.ledger.before_operation(self.run_id)

    async def __call__(self, client, request):
        stage = "request_preflight"
        try:
            if self.used:
                raise OpenAIError("GENERATION_LIMIT")

            self.used = True

            tools = request.get("tools", [])

            if (
                request.get("model") != MODEL_ID
                or request.get("tool_choice") != "none"
                or request.get("parallel_tool_calls") is not False
                or request.get("store") is not False
                or request.get("stream") is not False
                or request.get("background") is not False
                or type(request.get("max_output_tokens")) is not int
                or not 0 < request["max_output_tokens"]
                    <= self.policy.max_output_tokens
                or len(tools) != len(self.policy.allowed_tools)
                or {tool["name"] for tool in tools}
                    != set(self.policy.allowed_tools)
            ):
                raise OpenAIError("LIVE_REQUEST_SCOPE_INVALID")

            # Retain the existing conservative counting allowance.
            reservation = self.budget.reserve(
                self.policy.max_input_tokens,
                self.policy.max_output_tokens
            )

            self.budget.reserve(
                self.policy.max_input_tokens,
                self.policy.max_output_tokens
            )

            if self.budget.reserved_usd != self.reserved_usd:
                raise OpenAIError("RUN_RESERVATION_MISMATCH")

            # SDK operation 1: model access.
            stage = "model_access"
            self.operation()

            model = await client.models.retrieve(MODEL_ID)

            if model.id != MODEL_ID:
                raise OpenAIError("MODEL_ACCESS_MISMATCH")

            # SDK operation 2: exact input token count.
            count_fields = (
                "model", "input", "instructions", "tools",
                "tool_choice", "parallel_tool_calls",
                "reasoning", "text"
            )

            stage = "input_token_count"
            self.operation()

            count = await client.responses.input_tokens.count(
                **{key: request[key] for key in count_fields},
                truncation="disabled"
            )

            # SDK operation 3: reserve generation before transport.
            stage = "generation_reservation"
            self.quota.before_generation(
                count.input_tokens,
                request["max_output_tokens"]
            )

            self.ledger.before_operation(
                self.run_id,
                generation=True,
                counted_input=count.input_tokens,
                output_bound=request["max_output_tokens"]
            )

            return reservation

        except (PolicyError, LedgerError) as exc:
            self.stop()
            raise OpenAIError(str(exc)) from None

        except (asyncio.CancelledError, OpenAIError):
            self.stop()
            raise

        except Exception as exc:
            self.stop()
            diagnostics = safe_error_diagnostics(exc)
            logger.warning("PM_PROVIDER_FAILURE %s", json.dumps({
                "run_id": self.run_id, "stage": stage, **diagnostics,
            }))
            if diagnostics["http_status"] == 401:
                raise OpenAIError("MODEL_AUTHENTICATION_FAILED") from None
            raise OpenAIError("MODEL_TRANSPORT_ERROR") from None

    def record_usage(self, usage, metadata):
        try:
            # Record observed cost even if it violates a limit.
            self.ledger.record_usage(
                self.run_id,
                usage["input_tokens"],
                usage["output_tokens"]
            )

            self.quota.record_usage(
                usage["input_tokens"],
                usage["output_tokens"]
            )

            if metadata.get("response_model") != MODEL_ID:
                self.stop()
                raise OpenAIError("MODEL_RESPONSE_MISMATCH")

        except (LedgerError, PolicyError) as exc:
            self.stop()
            raise OpenAIError(str(exc)) from None

        except (KeyError, TypeError, ValueError):
            self.stop()
            raise OpenAIError("USAGE_UNAVAILABLE") from None

    def record_outcome(self, execution):
        # Do not mark the complete Office report successful here.
        # The outer host still has to verify the final context/report.
        self.workflow_status = (
            "REVIEW_REQUIRED"
            if execution.get("workflow_status") == "REVIEW_REQUIRED"
            else "STOPPED"
        )

        if self.workflow_status != "REVIEW_REQUIRED":
            self.stop()


def new_run_executor(ledger, admission, *, transport=None, approved=False):
    """Create one independent executor for a newly admitted run."""

    if not admission.created:
        raise LedgerError("EXISTING_RUN_MUST_NOT_REEXECUTE")

    if ledger.mode == "openai_sdk_mock":
        if type(transport) is not httpx2.MockTransport:
            raise PolicyError("MOCK_TRANSPORT_REQUIRED")

        if approved is not False:
            raise PolicyError("MOCK_APPROVAL_MISMATCH")

    elif ledger.mode == "openai_live":
        if approved is not True:
            raise PolicyError("LIVE_NOT_APPROVED")

        if transport is not None:
            raise PolicyError("LIVE_TRANSPORT_MISMATCH")

    else:
        raise PolicyError("INVALID_EXECUTION_MODE")

    row = ledger.get(admission.run_id)
    gate = RunExecutionGate(ledger, row)
    policy = gate.policy

    executor = CommunicationExecutor(
        mode="openai_live",
        approved=approved,
        transport=transport,
        prefetch=True,
        local_file=None,
        request_gate=gate,
        limits=Limits(
            max_model_calls=3,
            max_tool_calls=len(policy.allowed_tools),
            max_output_tokens=policy.max_output_tokens,
            total_seconds=policy.max_run_duration,
            call_seconds=min(15, policy.max_run_duration)
        )
    )

    executor.budget = gate.budget

    # Atomic claim prevents another executor from starting the same run.
    ledger.claim_run(admission.run_id)

    return executor, gate
