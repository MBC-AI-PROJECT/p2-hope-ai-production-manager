"""Candidate DTOs for the existing Agent run and event contract."""
import os
import re
from typing import Annotated, Literal

from pydantic import AfterValidator, AwareDatetime, BaseModel, Field, StringConstraints, model_validator

from backend.api.schemas import Identifier
from backend.api.write_schemas import Input, Revision

Workflow = Literal["intake", "estimate", "revise_estimate", "invoice_draft"]
Mode = Literal["demo", "live"]
RunStatus = Literal["queued", "running", "waiting_human", "succeeded", "failed", "cancelled"]

TOOL_PATHS = {
    "GET /projects", "GET /projects/{id}", "GET /projects/{id}/emails",
    "GET /projects/{id}/production-plans", "GET /projects/{id}/estimates", "GET /clients",
    "GET /rates", "GET /email-drafts/{id}", "GET /estimates/{id}", "GET /invoices/{id}",
    "GET /approvals", "GET /production-plans/{id}", "GET /contracts/{id}",
    "GET /contracts/{id}/payments", "GET /invoices", "POST /rag/search",
    "POST /emails", "POST /email-drafts", "POST /email-drafts/{id}/versions",
    "PATCH /projects/{id}/requirements", "POST /projects/{id}/estimates",
    "POST /estimates/{id}/versions", "POST /projects/{id}/production-plans",
    "POST /documents/{id}/validations", "POST /approvals", "POST /invoices",
    "POST /invoices/{id}/versions",
}
TOKEN = re.compile(r"^[A-Za-z][A-Za-z0-9_.:-]{0,63}$")
SECRET_MARKER = re.compile(r"(?:^|[.: _-])(?:sk[-_]|gh[pousr]_|github_pat_|xox[baprs]-|eyJ|bearer(?:$|[.: _-]))",
                           re.IGNORECASE)
SECRET_NAMES = ("P2_DB_PASSWORD", "P2_DEMO_READ_TOKEN", "P2_DEMO_AGENT_TOKEN", "P2_DEMO_OPERATOR_TOKEN",
                "P2_DEMO_APPROVER_TOKEN", "P2_READ_TOKEN", "P2_AGENT_TOKEN", "P2_OPERATOR_TOKEN",
                "P2_APPROVER_TOKEN", "P2_ANALYTICS_READ_TOKEN", "OPENAI_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY")


def safe_metadata(value):
    if SECRET_MARKER.search(value) or any(secret and secret in value
                                          for secret in (os.getenv(name) for name in SECRET_NAMES)):
        raise ValueError("Sensitive or unsupported run metadata")
    return value


def safe_tool(value):
    template = value.replace(" /api/v1/", " /", 1)
    if not (TOKEN.fullmatch(value) or template in TOOL_PATHS):
        raise ValueError("Use a tool code or a Backend route template")
    return safe_metadata(value)


Tag = Annotated[str, StringConstraints(min_length=1, max_length=64, pattern=TOKEN.pattern),
                AfterValidator(safe_metadata)]
ToolName = Annotated[str, StringConstraints(min_length=1, max_length=120), AfterValidator(safe_tool)]
EvidenceId = Annotated[Identifier, AfterValidator(safe_metadata)]


class CreateRun(Input):
    project_id: Identifier
    workflow: Workflow
    mode: Mode
    prompt_version: Tag


class RunCreated(BaseModel):
    run_id: Identifier
    status: Literal["queued"]
    revision: Literal[1]


class RecordRunEvent(Input):
    sequence: Revision
    stage: Tag
    event_type: Tag
    tool_name: ToolName | None
    result_code: Tag
    evidence_ids: Annotated[list[EvidenceId], Field(max_length=50)]

    @model_validator(mode="after")
    def unique_evidence(self):
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("Evidence IDs must be unique")
        return self


class RunEventCreated(BaseModel):
    event_id: Identifier


class UpdateRun(Input):
    expected_revision: Revision
    status: RunStatus
    error_code: Tag | None = None


class RunView(BaseModel):
    run_id: Identifier
    project_id: Identifier
    workflow: Workflow
    mode: Mode
    status: RunStatus
    prompt_version: Tag
    revision: Revision
    parent_run_id: Identifier | None
    created_at: AwareDatetime
    error_code: Tag | None


class EventView(BaseModel):
    event_id: Identifier
    sequence: Revision
    stage: Tag
    event_type: Tag
    tool_name: ToolName | None
    result_code: Tag
    evidence_ids: list[EvidenceId]
    created_at: AwareDatetime


class OutputReference(BaseModel):
    document_version_id: Identifier | None = None
    approval_id: Identifier | None = None
    plan_version_id: Identifier | None = None


class RunDetail(BaseModel):
    run: RunView
    events: list[EventView]
    output_refs: list[OutputReference] | None
    output_refs_status: Literal["verified_only", "REVIEW_REQUIRED"]
