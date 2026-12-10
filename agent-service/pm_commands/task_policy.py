"""Server-controlled task policies and independent per-run quotas.

No provider calls, business writes, approval or delivery.
Persistent cost enforcement is supplied by the execution ledger.
"""

from dataclasses import dataclass, asdict, fields
from decimal import Decimal, ROUND_CEILING
from types import MappingProxyType
from time import monotonic
import re


SUPPORTED_TASKS = frozenset({
    "analyze_inquiry",
    "prepare_client_questions",
})

READ_TOOLS = ("get_project", "get_project_emails")
MICRO_USD = Decimal("0.000001")


class PolicyError(ValueError):
    pass


def require(condition, code):
    if not condition:
        raise PolicyError(code)


@dataclass(frozen=True)
class TaskPolicy:
    task_id: str
    enabled: bool
    max_generations: int
    max_sdk_operations: int
    max_input_tokens: int
    max_output_tokens: int
    max_total_input_tokens: int
    max_total_output_tokens: int
    max_run_duration: int
    max_run_cost_usd: Decimal
    max_retries: int
    allowed_tools: tuple[str, ...]
    human_review_required: bool
    policy_version: str

    def __post_init__(self):
        require(
            isinstance(self.task_id, str)
            and re.fullmatch(r"[a-z][a-z0-9_]{0,63}", self.task_id),
            "INVALID_TASK_ID"
        )

        require(type(self.enabled) is bool, "INVALID_ENABLED")

        bounds = {
            "max_generations": (1, 10),
            "max_sdk_operations": (1, 30),
            "max_input_tokens": (1, 8000),
            "max_output_tokens": (1, 2048),
            "max_total_input_tokens": (1, 80000),
            "max_total_output_tokens": (1, 20480),
            "max_run_duration": (1, 60),
            "max_retries": (0, 0),
        }

        for name, (lower, upper) in bounds.items():
            value = getattr(self, name)
            require(
                type(value) is int and lower <= value <= upper,
                "INVALID_POLICY_LIMIT"
            )

        require(
            self.max_input_tokens <= self.max_total_input_tokens
            <= self.max_input_tokens * self.max_generations,
            "INVALID_TOTAL_INPUT_LIMIT"
        )

        require(
            self.max_output_tokens <= self.max_total_output_tokens
            <= self.max_output_tokens * self.max_generations,
            "INVALID_TOTAL_OUTPUT_LIMIT"
        )

        cost = self.max_run_cost_usd

        require(
            isinstance(cost, Decimal)
            and cost.is_finite()
            and cost > 0
            and cost.as_tuple().exponent >= -6,
            "INVALID_RUN_COST_LIMIT"
        )

        require(
            type(self.allowed_tools) is tuple
            and all(isinstance(tool, str) for tool in self.allowed_tools)
            and len(set(self.allowed_tools)) == len(self.allowed_tools)
            and set(self.allowed_tools) <= set(READ_TOOLS),
            "INVALID_TOOL_ALLOWLIST"
        )

        require(
            self.human_review_required is True,
            "HUMAN_REVIEW_REQUIRED"
        )

        require(
            isinstance(self.policy_version, str)
            and re.fullmatch(
                r"[A-Za-z0-9_.-]{1,40}", self.policy_version
            ),
            "INVALID_POLICY_VERSION"
        )

    @classmethod
    def from_mapping(cls, data):
        names = {field.name for field in fields(cls)}

        require(
            type(data) is dict and set(data) == names,
            "INVALID_POLICY_FIELDS"
        )

        values = dict(data)
        cost = values["max_run_cost_usd"]

        require(
            isinstance(cost, str)
            and re.fullmatch(r"[0-9]{1,9}(\.[0-9]{1,6})?", cost),
            "INVALID_RUN_COST_LIMIT"
        )

        require(
            type(values["allowed_tools"]) is list,
            "INVALID_TOOL_ALLOWLIST"
        )

        values["max_run_cost_usd"] = Decimal(cost)
        values["allowed_tools"] = tuple(values["allowed_tools"])

        return cls(**values)

    def snapshot(self):
        data = asdict(self)
        data["max_run_cost_usd"] = format(
            self.max_run_cost_usd, "f"
        )
        data["allowed_tools"] = list(self.allowed_tools)
        return data


def default_r1_policy(task_id):
    return TaskPolicy(
        task_id=task_id,
        enabled=True,
        max_generations=1,
        max_sdk_operations=3,
        max_input_tokens=8000,
        max_output_tokens=2048,
        max_total_input_tokens=8000,
        max_total_output_tokens=2048,
        max_run_duration=60,
        max_run_cost_usd=Decimal("0.036480"),
        max_retries=0,
        allowed_tools=READ_TOOLS,
        human_review_required=True,
        policy_version="r1-multirun-0.1",
    )


class TaskPolicyRegistry:
    """Accepts configuration from a trusted server host only."""

    def __init__(self, config=None):
        if config is None:
            config = {
                task: default_r1_policy(task).snapshot()
                for task in SUPPORTED_TASKS
            }

        require(
            type(config) is dict
            and set(config) == SUPPORTED_TASKS,
            "INVALID_POLICY_REGISTRY"
        )

        policies = {}

        for task, data in config.items():
            policy = TaskPolicy.from_mapping(data)

            require(policy.task_id == task, "TASK_ID_MISMATCH")

            # Current Office R1 supports one generation only.
            # Future task support requires a separate implementation.
            require(
                policy.max_generations == 1
                and policy.max_sdk_operations == 3
                and set(policy.allowed_tools) == set(READ_TOOLS)
                and policy.max_run_cost_usd <= Decimal("0.036480"),
                "UNSUPPORTED_R1_POLICY"
            )

            policies[task] = policy

        self._policies = MappingProxyType(policies)

    def select(self, task_id):
        require(
            isinstance(task_id, str)
            and task_id in self._policies,
            "TASK_NOT_CONNECTED"
        )

        policy = self._policies[task_id]

        require(policy.enabled, "TASK_DISABLED")

        return policy


def r1_reservation_usd(policy, input_rate, output_rate):
    """R1 reservation: token-count allowance plus generation.

    Rates are supplied by the existing validated pricing policy.
    """

    require(
        policy.enabled and policy.max_generations == 1,
        "UNSUPPORTED_RESERVATION_POLICY"
    )

    for rate in (input_rate, output_rate):
        require(
            isinstance(rate, Decimal)
            and rate.is_finite()
            and rate > 0,
            "INVALID_PRICING"
        )

    reservation = (
        Decimal(2) * (
            Decimal(policy.max_total_input_tokens) * input_rate
            + Decimal(policy.max_total_output_tokens) * output_rate
        )
    ).quantize(MICRO_USD, rounding=ROUND_CEILING)

    require(
        reservation <= policy.max_run_cost_usd,
        "RUN_COST_LIMIT_EXCEEDED"
    )

    return reservation


class RunQuota:
    """Independent in-memory execution limits for one run.

    All SDK calls must pass the applicable gate before execution.
    This class does not replace persistent monetary reservations.
    """

    def __init__(self, policy, clock=monotonic):
        require(policy.enabled, "TASK_DISABLED")

        self.policy = policy
        self.clock = clock
        self.deadline = clock() + policy.max_run_duration
        self.sdk_operations = 0
        self.generation_requests = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.pending = None
        self.halted = False
        self.completed = False

    def _fail(self, code):
        self.halted = True
        raise PolicyError(code)

    def _check_open(self):
        if self.halted or self.completed:
            raise PolicyError("RUN_ALREADY_CLOSED")

        if self.clock() >= self.deadline:
            self._fail("RUN_TIMEOUT")

    def _consume_sdk_operation(self):
        self._check_open()

        if self.sdk_operations >= self.policy.max_sdk_operations:
            self._fail("SDK_OPERATION_LIMIT")

        self.sdk_operations += 1

    def before_sdk_operation(self):
        self._check_open()

        if self.pending is not None:
            self._fail("GENERATION_OUTCOME_PENDING")

        self._consume_sdk_operation()

    def before_generation(self, counted_input, output_bound):
        self._check_open()

        if self.pending is not None:
            self._fail("GENERATION_OUTCOME_PENDING")

        if self.generation_requests >= self.policy.max_generations:
            self._fail("GENERATION_LIMIT")

        if (
            type(counted_input) is not int
            or not 0 < counted_input <= self.policy.max_input_tokens
        ):
            self._fail("INPUT_TOKEN_LIMIT")

        if (
            type(output_bound) is not int
            or not 0 < output_bound <= self.policy.max_output_tokens
        ):
            self._fail("OUTPUT_TOKEN_LIMIT")

        if (
            self.input_tokens + counted_input
            > self.policy.max_total_input_tokens
        ):
            self._fail("TOTAL_INPUT_TOKEN_LIMIT")

        if (
            self.output_tokens + output_bound
            > self.policy.max_total_output_tokens
        ):
            self._fail("TOTAL_OUTPUT_TOKEN_LIMIT")

        self._consume_sdk_operation()

        self.generation_requests += 1
        self.pending = (counted_input, output_bound)

    def record_usage(self, input_tokens, output_tokens):
        if self.pending is None:
            self._fail("UNEXPECTED_USAGE")

        input_bound, output_bound = self.pending

        if (
            type(input_tokens) is not int
            or type(output_tokens) is not int
            or not 0 < input_tokens <= input_bound
            or not 0 <= output_tokens <= output_bound
        ):
            self._fail("USAGE_BOUND_EXCEEDED")

        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        self.pending = None

    def finish(self):
        self._check_open()

        if self.pending is not None or self.generation_requests == 0:
            self._fail("RUN_OUTCOME_NOT_CONFIRMED")

        self.completed = True

    def abort(self):
        self.halted = True
