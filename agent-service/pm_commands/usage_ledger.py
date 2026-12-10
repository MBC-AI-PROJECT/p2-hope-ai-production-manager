"""Persistent single-host execution and cost ledger.

No business DB access, provider calls, automatic budget reset,
customer text, credentials or raw idempotency keys.
"""

import json
import re
import sqlite3

from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

from .task_policy import (
    TaskPolicy,
    SUPPORTED_TASKS,
    r1_reservation_usd,
)


class LedgerError(RuntimeError):
    pass


ACTIVE = {"RESERVED", "RUNNING"}

TERMINAL = {
    "REVIEW_REQUIRED",
    "BLOCKED",
    "OUTCOME_UNKNOWN",
    "UNSUPPORTED",
}

FAILURE_CATEGORIES = {
    "NONE", "VALIDATION", "AUTHORIZATION",
    "CONTEXT", "BUDGET", "LIMIT",
    "PROVIDER", "TIMEOUT", "INTERRUPTED",
    "INTERNAL", "POLICY",
}


DENIAL_CATEGORIES = {
    "AMBIGUOUS_COMMAND": "POLICY",
    "TASK_NOT_ALLOWED": "POLICY",
    "TASK_DISABLED": "POLICY",
    "RUN_COST_LIMIT_EXCEEDED": "BUDGET",
    "CUMULATIVE_BUDGET_LIMIT": "BUDGET",
}


def require(condition, code):
    if not condition:
        raise LedgerError(code)


def micros(value):
    if isinstance(value, str):
        require(
            re.fullmatch(r"[0-9]{1,9}(\.[0-9]{1,6})?", value),
            "INVALID_MONEY"
        )
        value = Decimal(value)

    require(
        isinstance(value, Decimal)
        and value.is_finite()
        and 0 <= value <= Decimal("1000000"),
        "INVALID_MONEY"
    )

    result = value * 1000000

    require(
        result == result.to_integral_value(),
        "INVALID_MONEY_PRECISION"
    )

    return int(result)


def identifier(value):
    require(
        isinstance(value, str)
        and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", value),
        "INVALID_IDENTIFIER"
    )
    return value


def digest(value):
    require(
        isinstance(value, str)
        and re.fullmatch(r"[a-f0-9]{64}", value),
        "INVALID_DIGEST"
    )
    return value


def reference(value):
    return sha256(identifier(value).encode("utf-8")).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def safe_path(path):
    path = Path(path).absolute()
    require(path.resolve() == path, "LEDGER_PATH_REDIRECT")
    return path


def connect(path):
    require(path.is_file(), "LEDGER_MISSING")

    db = None

    try:
        db = sqlite3.connect(
            path.as_uri() + "?mode=rw",
            uri=True,
            timeout=5,
            isolation_level=None
        )
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA synchronous=FULL")
        return db

    except sqlite3.Error:
        if db is not None:
            db.close()
        raise LedgerError("LEDGER_STORAGE_ERROR") from None


@dataclass(frozen=True)
class Admission:
    run_id: str
    created: bool
    status: str


SCHEMA = """
CREATE TABLE ledger_meta (
    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
    schema_version INTEGER NOT NULL CHECK(schema_version=1),
    ledger_id TEXT NOT NULL,
    execution_mode TEXT NOT NULL,
    approved_micros INTEGER NOT NULL CHECK(approved_micros>0),
    opening_usage_micros INTEGER NOT NULL CHECK(opening_usage_micros>=0),
    opening_pending_micros INTEGER NOT NULL CHECK(opening_pending_micros>=0),
    reconciliation_sha256 TEXT NOT NULL
);

CREATE TABLE runs (
    run_id TEXT PRIMARY KEY,
    owner_ref TEXT NOT NULL,
    instruction_id TEXT NOT NULL,
    request_digest TEXT NOT NULL,
    project_id TEXT NOT NULL,
    message_id TEXT NOT NULL,
    project_revision INTEGER NOT NULL CHECK(project_revision>0),

    task_id TEXT NOT NULL,
    policy_version TEXT NOT NULL,
    policy_json TEXT NOT NULL,
    model_id TEXT NOT NULL,
    execution_mode TEXT NOT NULL,

    input_rate_micros INTEGER NOT NULL CHECK(input_rate_micros>0),
    output_rate_micros INTEGER NOT NULL CHECK(output_rate_micros>0),

    status TEXT NOT NULL CHECK(status IN (
        'RESERVED','RUNNING','REVIEW_REQUIRED',
        'BLOCKED','OUTCOME_UNKNOWN','UNSUPPORTED'
    )),

    started_at TEXT NOT NULL,
    ended_at TEXT,

    reserved_micros INTEGER NOT NULL CHECK(reserved_micros>=0),
    estimated_micros INTEGER NOT NULL DEFAULT 0 CHECK(estimated_micros>=0),
    accounted_micros INTEGER NOT NULL DEFAULT 0 CHECK(accounted_micros>=0),
    unresolved_micros INTEGER NOT NULL CHECK(unresolved_micros>=0),

    sdk_operations INTEGER NOT NULL DEFAULT 0 CHECK(sdk_operations>=0),
    generation_requests INTEGER NOT NULL DEFAULT 0 CHECK(generation_requests>=0),
    generation_results INTEGER NOT NULL DEFAULT 0 CHECK(generation_results>=0),
    input_tokens INTEGER NOT NULL DEFAULT 0 CHECK(input_tokens>=0),
    output_tokens INTEGER NOT NULL DEFAULT 0 CHECK(output_tokens>=0),

    pending_input INTEGER,
    pending_output INTEGER,

    validation_result TEXT NOT NULL DEFAULT 'NOT_TESTED',
    failure_category TEXT NOT NULL DEFAULT 'NONE',
    failure_code TEXT,
    settlement_ref TEXT,

    UNIQUE(owner_ref,instruction_id),
    UNIQUE(owner_ref,run_id),
    CHECK(generation_results<=generation_requests),
    CHECK(reserved_micros>0 OR (
        status='BLOCKED' AND unresolved_micros=0
        AND sdk_operations=0 AND generation_requests=0
    ))
);

CREATE TABLE request_keys (
    owner_ref TEXT NOT NULL,
    key_ref TEXT NOT NULL,
    run_id TEXT NOT NULL,

    PRIMARY KEY(owner_ref,key_ref),

    FOREIGN KEY(owner_ref,run_id)
        REFERENCES runs(owner_ref,run_id)
);
"""


class UsageLedger:

    def __init__(
        self, path, *, ledger_id, budget_usd,
        reconciliation_sha256, execution_mode
    ):
        self.path = safe_path(path)
        self.ledger_id = identifier(ledger_id)
        self.budget = micros(budget_usd)
        self.reconciliation = digest(reconciliation_sha256)

        require(
            execution_mode in {"openai_live", "openai_sdk_mock"},
            "INVALID_EXECUTION_MODE"
        )
        self.mode = execution_mode

        require(self.budget > 0, "INVALID_BUDGET")

        with self.transaction() as db:
            integrity = db.execute(
                "PRAGMA integrity_check"
            ).fetchall()

            require(
                len(integrity) == 1 and integrity[0][0] == "ok",
                "LEDGER_INTEGRITY_FAILED"
            )

            require(
                not db.execute("PRAGMA foreign_key_check").fetchall(),
                "LEDGER_REFERENCE_FAILED"
            )

    @classmethod
    def provision(
        cls, path, *, ledger_id, budget_usd,
        opening_usage_usd, opening_pending_usd,
        reconciliation_sha256, execution_mode
    ):
        """Explicit initialization only. Never called by server startup."""

        path = safe_path(path)
        identifier(ledger_id)
        digest(reconciliation_sha256)

        budget = micros(budget_usd)
        used = micros(opening_usage_usd)
        pending = micros(opening_pending_usd)

        require(budget > 0, "INVALID_BUDGET")
        require(
            execution_mode in {"openai_live", "openai_sdk_mock"},
            "INVALID_EXECUTION_MODE"
        )

        try:
            with path.open("xb"):
                pass
        except FileExistsError:
            raise LedgerError("LEDGER_ALREADY_EXISTS") from None

        with closing(connect(path)) as db:
            db.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)

            db.execute(
                """
                INSERT INTO ledger_meta
                VALUES (1,1,?,?,?,?,?,?)
                """,
                (
                    ledger_id, execution_mode,
                    budget, used, pending,
                    reconciliation_sha256
                )
            )

            db.commit()

        return cls(
            path,
            ledger_id=ledger_id,
            budget_usd=budget_usd,
            reconciliation_sha256=reconciliation_sha256,
            execution_mode=execution_mode
        )

    @classmethod
    def open_runtime(
        cls, *, ledger_id, budget_usd, reconciliation_sha256
    ):
        """Production path is fixed. No auto-create or path override."""

        root = Path(__file__).resolve().parents[2]

        path = (
            root / ".release-local" / "r1-results"
            / "multi-run-usage.sqlite3"
        )

        return cls(
            path,
            ledger_id=ledger_id,
            budget_usd=budget_usd,
            reconciliation_sha256=reconciliation_sha256,
            execution_mode="openai_live"
        )

    def metadata(self, db):
        row = db.execute(
            "SELECT * FROM ledger_meta WHERE singleton=1"
        ).fetchone()

        require(
            row is not None
            and row["schema_version"] == 1
            and row["ledger_id"] == self.ledger_id
            and row["execution_mode"] == self.mode
            and row["approved_micros"] == self.budget
            and row["reconciliation_sha256"] == self.reconciliation,
            "LEDGER_CONFIGURATION_MISMATCH"
        )

        return row

    @contextmanager
    def transaction(self, write=False):
        db = connect(self.path)

        try:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            self.metadata(db)
            yield db
            db.commit()

        except sqlite3.Error:
            if db.in_transaction:
                db.rollback()
            raise LedgerError("LEDGER_STORAGE_ERROR") from None

        except BaseException:
            if db.in_transaction:
                db.rollback()
            raise

        finally:
            db.close()

    def totals(self, db):
        meta = self.metadata(db)

        current = db.execute(
            """
            SELECT
                COALESCE(SUM(accounted_micros),0),
                COALESCE(SUM(unresolved_micros),0)
            FROM runs
            """
        ).fetchone()

        used = meta["opening_usage_micros"] + current[0]
        pending = meta["opening_pending_micros"] + current[1]

        return {
            "budget_micros": self.budget,
            "confirmed_usage_micros": used,
            "unresolved_micros": pending,
            "remaining_micros": self.budget - used - pending,
        }

    def summary(self):
        with self.transaction() as db:
            return self.totals(db)

    def reserve(
        self, *, run_id, owner_id, instruction_id,
        idempotency_key, request_digest,
        project_id, message_id, project_revision,
        policy, model_id, input_rate, output_rate
    ):
        for value in (
            run_id, instruction_id, project_id,
            message_id, model_id
        ):
            identifier(value)

        require(
            re.fullmatch(r"pmhttp_[a-f0-9]{32}", run_id),
            "INVALID_RUN_ID"
        )

        require(
            type(project_revision) is int and project_revision > 0,
            "INVALID_REVISION"
        )

        require(
            type(policy) is TaskPolicy
            and policy.task_id in SUPPORTED_TASKS,
            "TASK_NOT_CONNECTED"
        )

        require(
            model_id == "gpt-6.1-terra",
            "MODEL_NOT_APPROVED"
        )

        digest(request_digest)

        owner_ref = reference(owner_id)
        key_ref = reference(idempotency_key)

        reservation = micros(
            r1_reservation_usd(
                policy, input_rate, output_rate
            )
        )

        in_rate = micros(input_rate)
        out_rate = micros(output_rate)

        require(
            in_rate > 0 and out_rate > 0,
            "INVALID_PRICING"
        )

        snapshot = json.dumps(
            policy.snapshot(),
            sort_keys=True,
            separators=(",", ":")
        )

        with self.transaction(write=True) as db:

            existing = self._existing_request(
                db, owner_ref, key_ref,
                instruction_id, request_digest
            )

            if existing is not None:
                require(
                    existing["project_id"] == project_id
                    and existing["message_id"] == message_id
                    and existing["project_revision"] == project_revision
                    and existing["task_id"] == policy.task_id,
                    "IDEMPOTENCY_CONFLICT"
                )
                return Admission(
                    existing["run_id"], False, existing["status"]
                )

            require(
                db.execute(
                    "SELECT 1 FROM runs WHERE run_id=?",
                    (run_id,)
                ).fetchone() is None,
                "RUN_ID_CONFLICT"
            )

            require(
                self.totals(db)["remaining_micros"] >= reservation,
                "CUMULATIVE_BUDGET_LIMIT"
            )

            db.execute(
                """
                INSERT INTO runs (
                    run_id,owner_ref,instruction_id,request_digest,
                    project_id,message_id,project_revision,
                    task_id,policy_version,policy_json,
                    model_id,execution_mode,
                    input_rate_micros,output_rate_micros,
                    status,started_at,reserved_micros,unresolved_micros
                )
                VALUES (
                    ?,?,?,?,?,?,?,?,?,?,?,?,?,?,'RESERVED',?,?,?
                )
                """,
                (
                    run_id,owner_ref,instruction_id,request_digest,
                    project_id,message_id,project_revision,
                    policy.task_id,policy.policy_version,snapshot,
                    model_id,self.mode,in_rate,out_rate,
                    now(),reservation,reservation
                )
            )

            db.execute(
                "INSERT INTO request_keys VALUES (?,?,?)",
                (owner_ref,key_ref,run_id)
            )

            return Admission(run_id,True,"RESERVED")


    def _existing_request(
        self, db, owner_ref, key_ref,
        instruction_id, request_digest
    ):
        by_instruction = db.execute(
            """
            SELECT * FROM runs
            WHERE owner_ref=? AND instruction_id=?
            """,
            (owner_ref, instruction_id)
        ).fetchone()

        by_key = db.execute(
            """
            SELECT r.* FROM request_keys k
            JOIN runs r ON r.run_id=k.run_id
            WHERE k.owner_ref=? AND k.key_ref=?
            """,
            (owner_ref, key_ref)
        ).fetchone()

        if by_instruction and by_key:
            require(
                by_instruction["run_id"] == by_key["run_id"],
                "IDEMPOTENCY_CONFLICT"
            )

        existing = by_instruction or by_key

        if existing is not None:
            require(
                existing["instruction_id"] == instruction_id
                and existing["request_digest"] == request_digest,
                "IDEMPOTENCY_CONFLICT"
            )

            if by_key is None:
                db.execute(
                    "INSERT INTO request_keys VALUES (?,?,?)",
                    (owner_ref, key_ref, existing["run_id"])
                )

        return existing

    def replay(
        self, *, owner_id, instruction_id,
        idempotency_key, request_digest
    ):
        identifier(instruction_id)
        digest(request_digest)

        with self.transaction(write=True) as db:
            row = self._existing_request(
                db, reference(owner_id),
                reference(idempotency_key),
                instruction_id, request_digest
            )

            if row is None:
                return None

            return Admission(
                row["run_id"], False, row["status"]
            )

    def deny(
        self, *, run_id, owner_id, instruction_id,
        idempotency_key, request_digest,
        project_id, message_id, project_revision,
        task_id, model_id, input_rate, output_rate,
        code, policy=None
    ):
        """Persist an accepted but non-executed request without reserving cost."""

        for value in (
            run_id, instruction_id, project_id,
            message_id, task_id, model_id
        ):
            identifier(value)

        require(
            re.fullmatch(r"pmhttp_[a-f0-9]{32}", run_id),
            "INVALID_RUN_ID"
        )

        require(
            type(project_revision) is int and project_revision > 0,
            "INVALID_REVISION"
        )

        require(model_id == "gpt-6.1-terra", "MODEL_NOT_APPROVED")
        require(code in DENIAL_CATEGORIES, "INVALID_DENIAL_CODE")

        digest(request_digest)

        if policy is not None:
            require(
                type(policy) is TaskPolicy
                and policy.task_id == task_id,
                "INVALID_DENIAL_POLICY"
            )

        owner_ref = reference(owner_id)
        key_ref = reference(idempotency_key)
        stamp = now()

        policy_json = (
            json.dumps(
                policy.snapshot(), sort_keys=True,
                separators=(",", ":")
            )
            if policy is not None else "null"
        )

        policy_version = (
            policy.policy_version
            if policy is not None else "not_applicable"
        )

        with self.transaction(write=True) as db:

            existing = self._existing_request(
                db, owner_ref, key_ref,
                instruction_id, request_digest
            )

            if existing is not None:
                return Admission(
                    existing["run_id"], False,
                    existing["status"]
                )

            require(
                db.execute(
                    "SELECT 1 FROM runs WHERE run_id=?",
                    (run_id,)
                ).fetchone() is None,
                "RUN_ID_CONFLICT"
            )

            columns = """
                run_id,owner_ref,instruction_id,request_digest,
                project_id,message_id,project_revision,
                task_id,policy_version,policy_json,
                model_id,execution_mode,
                input_rate_micros,output_rate_micros,
                status,started_at,ended_at,
                reserved_micros,unresolved_micros,
                failure_category,failure_code
            """

            values = (
                run_id, owner_ref, instruction_id, request_digest,
                project_id, message_id, project_revision,
                task_id, policy_version, policy_json,
                model_id, self.mode,
                micros(input_rate), micros(output_rate),
                "BLOCKED", stamp, stamp,
                0, 0,
                DENIAL_CATEGORIES[code], code
            )

            placeholders = ",".join("?" for _ in values)

            db.execute(
                f"INSERT INTO runs ({columns}) VALUES ({placeholders})",
                values
            )

            db.execute(
                "INSERT INTO request_keys VALUES (?,?,?)",
                (owner_ref, key_ref, run_id)
            )

            return Admission(run_id, True, "BLOCKED")

    def row(self, db, run_id):
        result = db.execute(
            "SELECT * FROM runs WHERE run_id=?",
            (identifier(run_id),)
        ).fetchone()

        require(result is not None, "RUN_NOT_FOUND")

        return result

    def get(self, run_id):
        """Internal API only; HTTP owner checks remain outside this class."""
        with self.transaction() as db:
            return dict(self.row(db, run_id))

    def claim_run(self, run_id):
        """Internal execution ownership; no duplicate executor claim."""
        with self.transaction(write=True) as db:
            row = self.row(db, run_id)
            require(
                row["status"] == "RESERVED"
                and row["sdk_operations"] == 0
                and row["generation_requests"] == 0,
                "RUN_ALREADY_CLAIMED"
            )
            db.execute(
                "UPDATE runs SET status='RUNNING' WHERE run_id=?",
                (run_id,)
            )

    def before_operation(
        self, run_id, *, generation=False,
        counted_input=None, output_bound=None
    ):
        require(type(generation) is bool, "INVALID_OPERATION")

        with self.transaction(write=True) as db:
            row = self.row(db, run_id)
            policy = json.loads(row["policy_json"])

            require(row["status"] in ACTIVE, "RUN_NOT_ACTIVE")

            require(
                self.totals(db)["remaining_micros"] >= 0,
                "CUMULATIVE_BUDGET_LIMIT"
            )

            require(
                row["pending_input"] is None,
                "GENERATION_OUTCOME_PENDING"
            )

            require(
                row["sdk_operations"] < policy["max_sdk_operations"],
                "SDK_OPERATION_LIMIT"
            )

            if generation:
                require(
                    row["generation_requests"] < policy["max_generations"],
                    "GENERATION_LIMIT"
                )

                require(
                    type(counted_input) is int
                    and 0 < counted_input <= policy["max_input_tokens"],
                    "INPUT_TOKEN_LIMIT"
                )

                require(
                    type(output_bound) is int
                    and 0 < output_bound <= policy["max_output_tokens"],
                    "OUTPUT_TOKEN_LIMIT"
                )

                require(
                    row["input_tokens"] + counted_input
                    <= policy["max_total_input_tokens"],
                    "TOTAL_INPUT_TOKEN_LIMIT"
                )

                require(
                    row["output_tokens"] + output_bound
                    <= policy["max_total_output_tokens"],
                    "TOTAL_OUTPUT_TOKEN_LIMIT"
                )
            else:
                require(
                    counted_input is None and output_bound is None,
                    "INVALID_OPERATION"
                )

            db.execute(
                """
                UPDATE runs SET
                    status='RUNNING',
                    sdk_operations=sdk_operations+1,
                    generation_requests=generation_requests+?,
                    pending_input=?,
                    pending_output=?
                WHERE run_id=?
                """,
                (
                    int(generation),
                    counted_input,
                    output_bound,
                    run_id
                )
            )

    def record_usage(self, run_id, input_tokens, output_tokens):

        require(
            type(input_tokens) is int
            and type(output_tokens) is int
            and 0 < input_tokens <= 100000000
            and 0 <= output_tokens <= 100000000,
            "USAGE_UNAVAILABLE"
        )

        with self.transaction(write=True) as db:
            row = self.row(db, run_id)

            require(row["status"] in ACTIVE, "RUN_NOT_ACTIVE")

            require(
                row["pending_input"] is not None
                and row["pending_output"] is not None
                and row["generation_results"] < row["generation_requests"],
                "UNEXPECTED_USAGE"
            )

            estimate = (
                row["estimated_micros"]
                + input_tokens * row["input_rate_micros"]
                + output_tokens * row["output_rate_micros"]
            )

            unresolved = max(
                0, row["reserved_micros"] - estimate
            )

            violation = (
                input_tokens > row["pending_input"]
                or output_tokens > row["pending_output"]
                or estimate > row["reserved_micros"]
            )

            db.execute(
                """
                UPDATE runs SET
                    generation_results=generation_results+1,
                    input_tokens=input_tokens+?,
                    output_tokens=output_tokens+?,
                    estimated_micros=?,
                    accounted_micros=?,
                    unresolved_micros=?,
                    pending_input=NULL,
                    pending_output=NULL,
                    status=?,
                    ended_at=?,
                    failure_category=?
                WHERE run_id=?
                """,
                (
                    input_tokens,output_tokens,
                    estimate,estimate,unresolved,
                    "BLOCKED" if violation else "RUNNING",
                    now() if violation else None,
                    "LIMIT" if violation else "NONE",
                    run_id
                )
            )

        # Preserve measured usage before reporting a bound violation.
        require(not violation, "USAGE_BOUND_EXCEEDED")

    def finish(
        self, run_id, *, status,
        validation_result, failure_category="NONE"
    ):
        require(status in TERMINAL, "INVALID_STATUS")

        require(
            validation_result in {"PASS","FAIL","NOT_TESTED"},
            "INVALID_VALIDATION_RESULT"
        )

        require(
            failure_category in FAILURE_CATEGORIES,
            "INVALID_FAILURE_CATEGORY"
        )

        with self.transaction(write=True) as db:
            row = self.row(db, run_id)

            require(row["status"] in ACTIVE, "RUN_NOT_ACTIVE")

            if row["pending_input"] is not None:
                require(
                    status == "OUTCOME_UNKNOWN",
                    "GENERATION_OUTCOME_PENDING"
                )

            if status == "REVIEW_REQUIRED":
                require(
                    validation_result == "PASS"
                    and failure_category == "NONE"
                    and row["generation_requests"] > 0
                    and row["generation_results"]
                        == row["generation_requests"],
                    "INVALID_COMPLETION"
                )
            else:
                require(
                    failure_category != "NONE",
                    "FAILURE_CATEGORY_REQUIRED"
                )

            db.execute(
                """
                UPDATE runs SET
                    status=?,validation_result=?,
                    failure_category=?,ended_at=?
                WHERE run_id=?
                """,
                (
                    status,validation_result,
                    failure_category,now(),run_id
                )
            )

    def reconcile_cost(
        self, run_id, *,
        confirmed_total_usd, evidence_sha256
    ):
        """Trusted reconciliation only; no automatic refund on failure."""

        total = micros(confirmed_total_usd)
        evidence = digest(evidence_sha256)

        with self.transaction(write=True) as db:
            row = self.row(db, run_id)

            require(
                row["status"] in TERMINAL,
                "RUN_NOT_TERMINAL"
            )

            require(
                total >= row["estimated_micros"],
                "SETTLEMENT_BELOW_KNOWN_USAGE"
            )

            if row["settlement_ref"] is not None:
                require(
                    row["settlement_ref"] == evidence
                    and row["accounted_micros"] == total,
                    "SETTLEMENT_ALREADY_RECORDED"
                )
                return

            db.execute(
                """
                UPDATE runs SET
                    accounted_micros=?,
                    unresolved_micros=0,
                    settlement_ref=?
                WHERE run_id=?
                """,
                (total,evidence,run_id)
            )

    def recover_interrupted(self):
        """Call only after acquiring exclusive service startup ownership."""

        with self.transaction(write=True) as db:

            result = db.execute(
                """
                UPDATE runs SET
                    status='OUTCOME_UNKNOWN',
                    validation_result='NOT_TESTED',
                    failure_category='INTERRUPTED',
                    ended_at=?
                WHERE status IN ('RESERVED','RUNNING')
                """,
                (now(),)
            )

            return result.rowcount
