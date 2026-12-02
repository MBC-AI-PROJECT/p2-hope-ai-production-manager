"""Public response models for the read-only DEMO API."""
from datetime import date
from typing import Annotated, Generic, Literal, TypeVar

from pydantic import BaseModel, Field, NonNegativeInt, PositiveInt, AwareDatetime

ProjectStatus = Literal[
    "inquiry", "needs_info", "planning", "estimating", "review_blocked",
    "awaiting_internal_approval", "awaiting_client", "clarification_required",
    "on_hold", "cancelled", "confirmed", "in_production", "delivered", "invoicing",
    "awaiting_payment", "closed",
]
RateKind = Literal["crew", "equipment"]
Identifier = Annotated[str, Field(min_length=1, max_length=200, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]*$")]
Money = Annotated[int, Field(strict=True, ge=0, le=9007199254740991)]
T = TypeVar("T")


class Meta(BaseModel):
    request_id: str
    schema_version: Literal["1.1"] = "1.1"


class Success(BaseModel, Generic[T]):
    data: T
    meta: Meta


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict[str, str]


class Failure(BaseModel):
    error: ErrorDetail
    request_id: str


class Page(BaseModel, Generic[T]):
    items: list[T]
    next_cursor: str | None


class Items(BaseModel, Generic[T]):
    items: list[T]


class Health(BaseModel):
    status: Literal["ok"] = "ok"
    schema_version: Literal["1.1"] = "1.1"
    mode: Literal["demo"] = "demo"


class Requirements(BaseModel):
    video_type: str | None
    budget_krw: Money | None
    shoot_date: date | None
    location_label: str | None
    delivery_date: date | None
    deliverable_spec: str | None
    missing_fields: list[str]


class Project(BaseModel):
    project_id: str
    client_id: str
    project_family_id: str
    title: str
    status: ProjectStatus
    revision: PositiveInt
    requirements: Requirements
    synthetic: Literal[True]


class Contract(BaseModel):
    contract_id: str
    status: str
    currency: Literal["KRW"]
    total_krw: Money
    confirmed_paid_krw: Money
    outstanding_krw: Money


class ProjectDetail(Project):
    contract_id: str | None
    contract: Contract | None


class Email(BaseModel):
    email_id: str
    project_id: str
    source_message_id: str
    sender: str
    received_at: AwareDatetime
    subject: str
    body: str
    synthetic: Literal[True]


class Client(BaseModel):
    client_id: str
    name: str
    email: str | None
    synthetic: Literal[True]


class Rate(BaseModel):
    rate_id: str
    rate_version: PositiveInt
    kind: RateKind
    name: str
    unit: str
    unit_price_krw: Money
    valid_from: date
    valid_until: date
    currency: Literal["KRW"]
    synthetic: Literal[True]


class DashboardSummary(BaseModel):
    project_counts: dict[ProjectStatus, NonNegativeInt]
    pending_approvals: NonNegativeInt
    confirmed_paid_krw: Money
    outstanding_krw: Money
    failed_runs: NonNegativeInt
    as_of: AwareDatetime
