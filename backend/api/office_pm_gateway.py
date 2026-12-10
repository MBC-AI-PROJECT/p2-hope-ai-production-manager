"""Opt-in V3.4 proxy for the isolated Office app. Run ownership is process-local."""
from base64 import urlsafe_b64encode
from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from hmac import digest
import json
import os
from pathlib import Path
import re
from threading import Lock
from time import time

from fastapi import HTTPException
import httpx
from jsonschema import Draft202012Validator

from backend.api.office_pm_response import validate_response

COMMANDS = "/agent/v1/pm/commands"
RUNS = "/agent/v1/pm/runs/"
RUN_ID = re.compile(r"pmhttp_[a-f0-9]{32}")
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
LIMIT = 100


def validator(name: str) -> Draft202012Validator:
    return Draft202012Validator(json.loads(Path(__file__).with_name(name).read_text(encoding="utf8")))


REQUEST = validator("office-request.schema.json")
ACTOR = validator("office-actor.schema.json")
ERROR = validator("office-error.schema.json")


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def signature(claims: object, key: bytes) -> tuple[str, str]:
    assertion = urlsafe_b64encode(canonical(claims)).rstrip(b"=")
    return assertion.decode("ascii"), digest(key, assertion, "sha256").hex()


def strict_json(raw: bytes) -> object:
    def object_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate JSON key")
        return result

    def invalid_constant(_: str) -> None:
        raise ValueError("Non-finite JSON constant")

    return json.loads(raw, object_pairs_hook=object_pairs, parse_constant=invalid_constant)


# Match Agent PR #16 normalization while keeping the Office allowlist narrow.
OFFICE_TASK_IDS = frozenset({"analyze_inquiry", "prepare_client_questions"})
OFFICE_PHRASES = {
    "고객이 어떤 영상 제작을 원하는지 분석해 줘": "analyze_inquiry",
    "고객이 어떤 영상을 원하는지 분석해 줘": "analyze_inquiry",
    "고객 문의를 확인하고 필요한 정보를 정리해 줘": "analyze_inquiry",
    "고객 문의를 분석해 줘": "analyze_inquiry",
    "고객 문의를 분석해줘": "analyze_inquiry",
    "고객 문의를 정리해 줘": "analyze_inquiry",
    "고객 문의 분석해줘": "analyze_inquiry",
    "부족한 정보와 고객에게 질문할 내용을 알려줘": "prepare_client_questions",
    "고객에게 추가로 확인할 질문 초안을 만들어 줘": "prepare_client_questions",
    "고객에게 확인할 질문을 정리해 줘": "prepare_client_questions",
    "고객 질문 초안을 작성해 줘": "prepare_client_questions",
    "고객 문의를 분석해 주세요": "analyze_inquiry",
    "고객 문의 분석": "analyze_inquiry",
    "고객 문의를 확인하고 어떤 영상 제작을 원하는지 분석해 줘. 부족한 정보와 고객에게 확인해야 할 질문을 정리해서 나에게 보고해 줘.": "analyze_inquiry",
    "문의 분석": "analyze_inquiry",
    "고객 질문 초안을 작성해 주세요": "prepare_client_questions",
    "고객 질문 초안 생성": "prepare_client_questions",
}


def normalize_command(command: str) -> str:
    return " ".join(command.split()).rstrip(".?!。？！").rstrip()


NORMALIZED_OFFICE_PHRASES = {normalize_command(phrase): task for phrase, task in OFFICE_PHRASES.items()}


def resolve_office_command(command: str) -> str | None:
    command = command.strip()
    if command in OFFICE_TASK_IDS:
        return command
    return NORMALIZED_OFFICE_PHRASES.get(normalize_command(command))


@dataclass(frozen=True)
class Command:
    admin_id: str
    project_id: str
    message_id: str
    project_revision: int
    task: str


class PMGateway:
    def __init__(self, token: str, signing_key: str, *, port: int = 8012,
                 execution_mode: str = "deterministic_fake"):
        key = signing_key.encode()
        if len(token) < 32 or not re.fullmatch(r"[!-~]+", token) or len(key) < 32 or token == signing_key:
            raise ValueError("Invalid Office PM service credentials")
        if not 1 <= port <= 65535:
            raise ValueError("Invalid Office PM port")
        if execution_mode not in {"deterministic_fake", "openai_live"}:
            raise ValueError("Unsupported Office PM execution mode")
        self.execution_mode = execution_mode
        self.token = token
        self.key = key
        self.base_url = f"http://127.0.0.1:{port}"
        self.lock = Lock()
        self.requests: dict[tuple[str, str], Command] = {}
        self.runs: dict[str, tuple[Command, str]] = {}
        self.accepted: dict[tuple[str, str], dict] = {}

    def headers(self, command: Command, method: str, path: str,
                body: dict[str, object] | None, key: str | None) -> dict[str, str]:
        now = int(time())
        claims = dict(
            iss="office-backend", aud="pm-agent-8012", purpose="office_pm_analysis",
            sub=command.admin_id, role="ADMIN", project_ids=[command.project_id],
            permissions=["pm:command", "read", "run"], iat=now, exp=now + 60,
            method=method, path=path, request_sha256=sha256(canonical(body)).hexdigest() if body is not None else None,
            idempotency_key=key,
        )
        if not ACTOR.is_valid(claims):
            raise HTTPException(422, "INVALID_INPUT")
        assertion, signed = signature(claims, self.key)
        headers = {"Authorization": "Bearer " + self.token,
                   "X-PM-Actor-Assertion": assertion, "X-PM-Actor-Signature": signed}
        if key is not None:
            headers["Idempotency-Key"] = key
        return headers

    def exchange(self, command: Command, method: str, path: str,
                 body: dict[str, object] | None = None, key: str | None = None,
                 reader_headers: dict[str, str] | None = None) -> dict:
        headers = self.headers(command, method, path, body, key)
        if method == "POST" and reader_headers is not None:
            for name in ("X-Office-Reader-Assertion", "X-Office-Reader-Signature"):
                headers[name] = reader_headers[name]
        try:
            with httpx.Client(base_url=self.base_url, trust_env=False, timeout=5, follow_redirects=False) as client:
                with client.stream(method, path, headers=headers, json=body) as response:
                    status = response.status_code
                    raw = bytearray()
                    for part in response.iter_bytes(chunk_size=8192):
                        raw.extend(part)
                        if len(raw) > 512 * 1024:
                            raise HTTPException(502, "AGENT_INVALID_RESPONSE")
        except httpx.HTTPError:
            raise HTTPException(502, "AGENT_UNAVAILABLE") from None
        try:
            payload = strict_json(bytes(raw))
        except (ValueError, UnicodeError, RecursionError):
            raise HTTPException(502, "AGENT_INVALID_RESPONSE") from None
        expected = 202 if method == "POST" else 200
        if status != expected:
            if method == "POST" and status == 409 and isinstance(payload, dict) and ERROR.is_valid(payload) and payload == {
                "error": {"code": "IDEMPOTENCY_CONFLICT"},
            }:
                raise HTTPException(409, "IDEMPOTENCY_CONFLICT")
            # Upstream authentication/authorization is separate from browser sessions.
            raise HTTPException(502, "AGENT_UNAVAILABLE")
        if not isinstance(payload, dict):
            raise HTTPException(502, "AGENT_INVALID_RESPONSE")
        validate_response(payload, method, self.execution_mode)
        data = payload["data"]
        expected_ids: dict[str, object] = {
            "project_id": command.project_id, "message_id": command.message_id,
            "project_revision": command.project_revision,
        }
        if body is not None:
            expected_ids["instruction_id"] = body["instruction_id"]
        elif not path.endswith("/" + data["run_id"]):
            raise HTTPException(502, "AGENT_RESPONSE_MISMATCH")
        if any(data[name] != value for name, value in expected_ids.items()):
            raise HTTPException(502, "AGENT_RESPONSE_MISMATCH")
        report = data.get("report")
        if report and report["status"] == "REVIEW_REQUIRED":
            task = resolve_office_command(command.task)
            if task is None or report["task_type"] != task:
                raise HTTPException(502, "AGENT_RESPONSE_MISMATCH")
        return payload

    @staticmethod
    def instruction_id(admin_id: str, key: str) -> str:
        return "office-" + sha256(canonical([admin_id, key])).hexdigest()

    def submit(self, command: Command, key: str,
               issue_reader: Callable[[str], dict[str, str]] | None = None) -> dict:
        if not IDENTIFIER.fullmatch(key):
            raise HTTPException(422, "INVALID_IDEMPOTENCY_KEY")
        body = {
            "instruction_id": self.instruction_id(command.admin_id, key),
            "project_id": command.project_id,
            "message_id": command.message_id,
            "expected_project_revision": command.project_revision,
            "command": command.task,
        }
        if not REQUEST.is_valid(body):
            raise HTTPException(422, "INVALID_INPUT")
        request_key = (command.admin_id, key)
        # Single lock prevents parallel replays from passing the process-local ledger.
        with self.lock:
            original = self.requests.get(request_key)
            if original is not None and original != command:
                raise HTTPException(409, "IDEMPOTENCY_CONFLICT")
            if original is None and len(self.requests) >= LIMIT:
                raise HTTPException(503, "PM_RUN_LIMIT")
            if request_key in self.accepted:
                return self.accepted[request_key]
            self.requests[request_key] = command
            reader_headers = issue_reader(self.instruction_id(command.admin_id, key)) if issue_reader else None
            response = self.exchange(command, "POST", COMMANDS, body, key, reader_headers)
            run_id = response["data"]["run_id"]
            bound = self.runs.get(run_id)
            expected = (command, self.instruction_id(command.admin_id, key))
            for existing, binding in self.runs.items():
                if (binding == expected and existing != run_id) or (existing == run_id and binding != expected):
                    raise HTTPException(502, "AGENT_RESPONSE_MISMATCH")
            if bound is None and len(self.runs) >= LIMIT:
                raise HTTPException(503, "PM_RUN_LIMIT")
            self.runs[run_id] = expected
            self.accepted[request_key] = response
        return response

    def owned_run(self, admin_id: str, project_id: str, run_id: str) -> tuple[Command, str]:
        if not RUN_ID.fullmatch(run_id):
            raise HTTPException(404, "RUN_NOT_FOUND")
        with self.lock:
            record = self.runs.get(run_id)
        if record is None:
            raise HTTPException(404, "RUN_NOT_FOUND")
        command, instruction_id = record
        if command.admin_id != admin_id or command.project_id != project_id:
            raise HTTPException(403, "FORBIDDEN")
        return command, instruction_id

    def poll(self, command: Command, instruction_id: str, run_id: str) -> dict:
        response = self.exchange(command, "GET", RUNS + run_id)
        if response["data"]["instruction_id"] != instruction_id:
            raise HTTPException(502, "AGENT_RESPONSE_MISMATCH")
        return response


def configured_gateway() -> PMGateway | None:
    if os.getenv("P2_OFFICE_PM_ENABLED") != "1":
        return None
    mode = os.getenv("P2_PM_MODEL_MODE")
    legacy_mode = os.getenv("P2_OFFICE_PM_EXECUTION_MODE")
    if mode is not None and legacy_mode is not None and mode != legacy_mode:
        raise ValueError("Conflicting Office PM execution modes")
    return PMGateway(os.getenv("P2_PM_SERVICE_TOKEN", ""), os.getenv("P2_PM_ACTOR_HMAC_KEY", ""),
                     execution_mode=mode if mode is not None else (legacy_mode if legacy_mode is not None else "deterministic_fake"))
