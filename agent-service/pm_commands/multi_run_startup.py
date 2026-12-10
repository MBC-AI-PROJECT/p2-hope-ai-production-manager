"""Explicit single-PC multi-run startup and reconciliation boundary.

Never provisions a ledger during server startup.
Legacy evidence remains read-only.
No provider call or business DB access.
"""

import json
import os
import re
import socket

from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING, InvalidOperation
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path

from communication_agent import unique_object

from .task_policy import TaskPolicyRegistry
from .usage_ledger import (
    UsageLedger, LedgerError, require,
    micros, identifier, digest, safe_path
)

from .providers.openai_candidate import MODEL_ID


APPROVAL = "multi-run-approval.json"
LEDGER = "multi-run-usage.sqlite3"
MARKER = "multi-run-provisioned.json"
LOCK = "multi-run-owner.lock"

MICRO = Decimal("0.000001")

LEGACY_STATUSES = {
    "READY", "RESERVED", "GENERATION_RESERVED",
    "RESPONSE_RECEIVED", "STOPPED",
    "STOPPED_OR_OUTCOME_UNKNOWN"
}


def runtime_directory():
    return (
        Path(__file__).resolve().parents[2]
        / ".release-local" / "r1-results"
    )


def legacy_runtime_blocked():
    directory = runtime_directory()

    return any(
        os.path.lexists(directory / name)
        for name in (LEDGER, MARKER)
    )


def read_file(path):

    path = safe_path(path)

    require(path.is_file(), "APPROVAL_FILE_MISSING")

    with path.open("rb") as stream:
        raw = stream.read(2 * 1024 * 1024 + 1)

    require(len(raw) <= 2 * 1024 * 1024, "EVIDENCE_TOO_LARGE")

    return raw


def parse_json(raw):
    def invalid(_):
        raise ValueError("INVALID_NUMBER")

    try:
        value = json.loads(
            raw.decode("utf-8-sig"),
            object_pairs_hook=unique_object,
            parse_constant=invalid,
            parse_float=Decimal
        )
    except (ValueError, TypeError, UnicodeError):
        raise LedgerError("APPROVAL_JSON_INVALID") from None

    require(type(value) is dict, "APPROVAL_JSON_INVALID")

    return value


def checked_evidence(directory, filename, expected):

    require(
        isinstance(filename, str)
        and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}", filename)
        and filename not in {APPROVAL, LEDGER, MARKER, LOCK},
        "INVALID_EVIDENCE_PATH"
    )

    digest(expected)

    raw = read_file(directory / filename)

    require(
        sha256(raw).hexdigest() == expected,
        "LEGACY_EVIDENCE_HASH_MISMATCH"
    )

    return raw


def legacy_money(value):
    try:
        require(type(value) in (str, int, Decimal), "INVALID_LEGACY_COST")
        number = Decimal(str(value))

        require(
            number.is_finite()
            and 0 <= number <= Decimal("1000000"),
            "INVALID_LEGACY_COST"
        )

        return micros(number.quantize(MICRO, rounding=ROUND_CEILING))

    except (InvalidOperation, TypeError, ValueError):
        raise LedgerError("INVALID_LEGACY_COST") from None


def dollars(value):
    return format(
        Decimal(value) / Decimal(1000000), ".6f"
    )


@dataclass(frozen=True)
class RuntimeManifest:
    directory: Path
    approval_sha256: str
    ledger_id: str
    budget_usd: str
    opening_usage: int
    opening_pending: int
    registry: TaskPolicyRegistry


def load_manifest(directory, expected_sha):

    directory = safe_path(directory)
    digest(expected_sha)

    raw = read_file(directory / APPROVAL)

    require(
        sha256(raw).hexdigest() == expected_sha,
        "APPROVAL_HASH_MISMATCH"
    )

    data = parse_json(raw)

    require(
        set(data) == {
            "schema_version", "ledger_id",
            "execution_host", "ledger_path",
            "budget_usd", "legacy_runs", "policies"
        }
        and type(data["schema_version"]) is int
        and data["schema_version"] == 1,
        "INVALID_APPROVAL_FIELDS"
    )

    require(
        data["execution_host"] == socket.gethostname(),
        "LEDGER_HOST_MISMATCH"
    )

    require(
        data["ledger_path"] == str(directory / LEDGER),
        "LEDGER_PATH_MISMATCH"
    )

    ledger_id = identifier(data["ledger_id"])

    require(type(data["budget_usd"]) is str, "INVALID_BUDGET")
    budget = micros(data["budget_usd"])
    require(budget > 0, "INVALID_BUDGET")

    registry = TaskPolicyRegistry(data["policies"])

    legacy = data["legacy_runs"]

    require(
        type(legacy) is list and 2 <= len(legacy) <= 1000,
        "REQUIRED_LEGACY_EVIDENCE_MISSING"
    )

    kinds = []
    names = set()
    hashes = set()
    used = 0
    pending = 0

    for item in legacy:

        require(
            type(item) is dict
            and set(item) == {
                "kind", "file", "sha256",
                "accounted_usd", "unresolved_usd",
                "settlement_evidence"
            },
            "INVALID_RECONCILIATION_ENTRY"
        )

        kind = item["kind"]

        require(
            kind in {"initial_r1", "pr18_hotfix", "other_live"},
            "INVALID_LEGACY_KIND"
        )

        name = item["file"]
        proof = item["sha256"]

        require(
            isinstance(name, str)
            and name.endswith(".json")
            and name not in names
            and isinstance(proof, str)
            and proof not in hashes,
            "DUPLICATE_LEGACY_EVIDENCE"
        )

        evidence = parse_json(
            checked_evidence(directory, name, proof)
        )

        require(
            evidence.get("model") == MODEL_ID
            and evidence.get("status") in LEGACY_STATUSES,
            "LEGACY_RECORD_INVALID"
        )

        operations = evidence.get("http_operations")
        generations = evidence.get("generation_requests")

        require(
            type(operations) is int and 0 <= operations <= 3
            and type(generations) is int
            and 0 <= generations <= min(operations, 1),
            "LEGACY_OPERATION_COUNT_INVALID"
        )

        observed = legacy_money(
            evidence.get("actual_estimate_usd")
        )
        reserved = legacy_money(evidence.get("reserved_usd"))

        if operations > 0 and kind != "other_live":
            require(reserved >= 36480, "LEGACY_RESERVATION_INVALID")

        require(
            type(item["accounted_usd"]) is str
            and type(item["unresolved_usd"]) is str,
            "INVALID_RECONCILIATION_COST"
        )

        accounted = micros(item["accounted_usd"])
        unresolved = micros(item["unresolved_usd"])

        require(
            accounted >= observed,
            "LEGACY_USAGE_UNDERCOUNT"
        )

        settlement = item["settlement_evidence"]

        if settlement is None:
            require(
                unresolved >= max(0, reserved - accounted),
                "LEGACY_RESERVATION_UNDERCOUNT"
            )
        else:
            require(
                type(settlement) is dict
                and set(settlement) == {"file", "sha256"}
                and unresolved == 0,
                "INVALID_SETTLEMENT_EVIDENCE"
            )

            checked_evidence(
                directory,
                settlement["file"],
                settlement["sha256"]
            )

        kinds.append(kind)
        names.add(name)
        hashes.add(proof)

        used += accounted
        pending += unresolved

    require(
        kinds.count("initial_r1") == 1
        and kinds.count("pr18_hotfix") == 1,
        "REQUIRED_LEGACY_EVIDENCE_MISSING"
    )

    require(
        used + pending <= budget,
        "OPENING_BUDGET_EXCEEDED"
    )

    return RuntimeManifest(
        directory, expected_sha, ledger_id,
        data["budget_usd"], used, pending, registry
    )


class StartupOwner:
    """OS-backed exclusive ownership for one local runtime."""

    def __init__(self, directory):

        directory = safe_path(directory)

        require(directory.is_dir(), "LEDGER_DIRECTORY_MISSING")

        path = safe_path(directory / LOCK)
        self.stream = None

        try:
            self.stream = path.open("a+b")
            self.stream.seek(0)

            if os.name == "nt":
                import msvcrt

                msvcrt.locking(
                    self.stream.fileno(),
                    msvcrt.LK_NBLCK, 1
                )
            else:
                import fcntl

                fcntl.flock(
                    self.stream.fileno(),
                    fcntl.LOCK_EX | fcntl.LOCK_NB
                )

        except OSError:
            if self.stream is not None:
                self.stream.close()
                self.stream = None

            raise LedgerError("LEDGER_OWNER_BUSY") from None

    def close(self):

        stream, self.stream = self.stream, None

        if stream is None:
            return

        try:
            if os.name == "nt":
                import msvcrt

                stream.seek(0)

                msvcrt.locking(
                    stream.fileno(),
                    msvcrt.LK_UNLCK, 1
                )
            else:
                import fcntl

                fcntl.flock(
                    stream.fileno(),
                    fcntl.LOCK_UN
                )
        finally:
            stream.close()


def file_identity(path):

    path = safe_path(path)

    require(path.is_file(), "LEDGER_MISSING")

    stat = path.stat()

    require(
        stat.st_ino > 0,
        "LEDGER_FILE_ID_UNAVAILABLE"
    )

    return [stat.st_dev, stat.st_ino]


def marker_bytes(data):
    return json.dumps(
        data, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def provision_approved_ledger(directory, approval_sha):
    """Explicit administrative step, never called by server startup."""

    directory = safe_path(directory)
    owner = StartupOwner(directory)

    try:
        config = load_manifest(directory, approval_sha)

        marker = safe_path(directory / MARKER)
        path = safe_path(directory / LEDGER)

        require(
            not os.path.lexists(marker)
            and not os.path.lexists(path),
            "LEDGER_ALREADY_PROVISIONED"
        )

        # A durable marker prevents silent reinitialization even
        # if the process stops during first-time provisioning.
        with marker.open("xb") as stream:
            stream.write(marker_bytes({
                "state": "PROVISIONING",
                "approval_sha256": approval_sha
            }))
            stream.flush()
            os.fsync(stream.fileno())

        ledger = UsageLedger.provision(
            path,
            ledger_id=config.ledger_id,
            budget_usd=config.budget_usd,
            opening_usage_usd=dollars(config.opening_usage),
            opening_pending_usd=dollars(config.opening_pending),
            reconciliation_sha256=approval_sha,
            execution_mode="openai_live"
        )

        seal = {
            "state": "PROVISIONED",
            "approval_sha256": approval_sha,
            "ledger_id": config.ledger_id,
            "file_identity": file_identity(path)
        }

        with marker.open("r+b") as stream:
            stream.seek(0)
            stream.write(marker_bytes(seal))
            stream.truncate()
            stream.flush()
            os.fsync(stream.fileno())

        return ledger

    finally:
        owner.close()


def open_for_runtime(directory, approval_sha):

    directory = safe_path(directory)
    owner = StartupOwner(directory)

    try:
        config = load_manifest(directory, approval_sha)

        marker = directory / MARKER
        path = directory / LEDGER

        require(
            marker.is_file(),
            "LEDGER_NOT_PROVISIONED"
        )

        seal = parse_json(read_file(marker))

        require(
            seal == {
                "state": "PROVISIONED",
                "approval_sha256": approval_sha,
                "ledger_id": config.ledger_id,
                "file_identity": file_identity(path)
            },
            "LEDGER_FILE_ID_MISMATCH"
        )

        ledger = UsageLedger(
            path,
            ledger_id=config.ledger_id,
            budget_usd=config.budget_usd,
            reconciliation_sha256=approval_sha,
            execution_mode="openai_live"
        )

        with ledger.transaction() as db:
            meta = ledger.metadata(db)

            require(
                meta["opening_usage_micros"] == config.opening_usage
                and meta["opening_pending_micros"] == config.opening_pending,
                "OPENING_RECONCILIATION_MISMATCH"
            )

        return owner, ledger, config.registry

    except BaseException:
        owner.close()
        raise


def startup_from_env():

    if os.environ.get("P2_PM_LIVE_APPROVED") != "1":
        raise ValueError("LIVE_NOT_APPROVED")

    if os.environ.get("P2_PM_MULTI_RUN_APPROVED") != "1":
        raise ValueError("MULTI_RUN_NOT_APPROVED")

    if os.environ.get("OPENAI_MODEL") != MODEL_ID:
        raise ValueError("MODEL_NOT_APPROVED")

    if not os.environ.get("OPENAI_API_KEY", "").strip():
        raise ValueError("KEY_NOT_CONFIGURED")

    if version("openai") != "3.62.2":
        raise ValueError("SDK_VERSION_NOT_VERIFIED")

    if any(name in os.environ for name in (
        "DATABASE_URL", "PGPASSWORD",
        "P2_OFFICE_READER_HMAC_KEY"
    )):
        raise ValueError("BACKEND_ONLY_CONFIGURATION")

    if any(name in os.environ for name in (
        "P2_PM_LIVE_LEDGER",
        "P2_PM_MULTI_RUN_LEDGER_PATH"
    )):
        raise ValueError("LEDGER_PATH_OVERRIDE_FORBIDDEN")

    approval = os.environ.get(
        "P2_PM_MULTI_RUN_MANIFEST_SHA256"
    )

    if not approval:
        raise ValueError("MULTI_RUN_MANIFEST_REQUIRED")

    return open_for_runtime(
        runtime_directory(), approval
    )
