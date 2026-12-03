"""Request and response models for the DEMO write API."""
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from backend.api.schemas import Identifier, Money, ProjectStatus

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200, pattern=r"^[^\x00]+$")]
Body = Annotated[str, StringConstraints(min_length=1, max_length=50000, pattern=r"^[^\x00]+$")]
SyntheticAddress = Annotated[str, StringConstraints(
    max_length=254, pattern=r"^[A-Za-z0-9][A-Za-z0-9._+-]*@example\.invalid$")]
DraftRecipients = Annotated[list[SyntheticAddress], Field(min_length=1, max_length=50)]
TextField = Annotated[str, StringConstraints(min_length=1, max_length=2000, pattern=r"^[^\x00]+$")]
Revision = Annotated[int, Field(strict=True, gt=0, le=2147483647)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RequirementsInput(Input):
    video_type: TextField | None = None
    budget_krw: Money | None = None
    shoot_date: date | None = None
    location_label: TextField | None = None
    delivery_date: date | None = None
    deliverable_spec: TextField | None = None
    missing_fields: list[str] | None = None


class CreateProject(Input):
    title: Title
    client_id: Identifier
    requirements: RequirementsInput


class CreateEmail(Input):
    source_message_id: TextField
    subject: Title
    body: Body
    sender: SyntheticAddress
    project_id: Identifier | None = None
    client_id: Identifier | None = None

    @model_validator(mode="after")
    def require_client_for_intake(self):
        if self.project_id is None and self.client_id is None:
            raise ValueError("client_id is required for intake")
        return self


class UpdateRequirements(Input):
    expected_revision: Revision
    requirements: RequirementsInput
    source_email_id: Identifier


class CreateDraft(Input):
    project_id: Identifier
    recipients: DraftRecipients
    subject: Title
    body: Body
    related_estimate_document_id: Identifier | None = None


class ProjectCreated(BaseModel):
    project_id: str
    status: Literal["inquiry"]
    revision: Literal[1]


class EmailCreated(BaseModel):
    email_id: str
    project_id: str


class DraftCreated(BaseModel):
    document_version_id: str
    target_type: Literal["EMAIL"]
    target_id: str
    target_version: Literal[1]
    content_hash: str
    status: Literal["draft"]


class ProjectTransition(Input):
    expected_revision: Revision
    to_status: ProjectStatus
    evidence_id: Identifier | None = None
    reason: Title
    plan_version_id: Identifier | None = None
    plan_review_id: Identifier | None = None
