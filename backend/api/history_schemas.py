"""Versioned document and approval read DTOs."""
from datetime import date
from typing import Annotated, Any, Literal

from pydantic import AwareDatetime, BaseModel, Field, PositiveInt

from backend.api.schemas import Contract, Money

TargetType = Literal["EMAIL", "ESTIMATE", "INVOICE", "AUTOMATION_ACTION"]
ApprovalStatus = Literal["pending", "approved", "rejected"]
DocumentStatus = Literal["draft", "validated", "approved", "rejected", "superseded"]
Hash = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
BasisPoints = Annotated[int, Field(ge=0, le=10000)]


class Document[Kind: str, State: str](BaseModel):
    document_version_id: str
    project_id: str
    target_type: Kind
    target_id: str
    target_version: PositiveInt
    content_hash: Hash
    status: State
    materialization_status: Literal["ready"]
    created_at: AwareDatetime


class Approval(BaseModel):
    approval_id: str
    project_id: str
    document_version_id: str
    target_type: TargetType
    target_id: str
    target_version: PositiveInt
    content_hash: Hash
    validation_id: str
    approval_status: ApprovalStatus
    requested_by: str
    approved_by: str | None
    approved_at: AwareDatetime | None
    decided_by: str | None
    decided_at: AwareDatetime | None
    comment: str | None
    created_at: AwareDatetime


class EmailDraft(Document[Literal["EMAIL"], DocumentStatus]):
    recipients: list[str]
    subject: str
    body: str
    related_estimate_document_id: str | None
    approval_status: ApprovalStatus | None
    approval_history: list[Approval]


class Estimate(Document[Literal["ESTIMATE"], DocumentStatus]):
    currency: Literal["KRW"]
    subtotal_krw: Money
    fee_krw: Money
    taxable_krw: Money
    tax_krw: Money
    total_krw: Money


class EstimateItem(BaseModel):
    item_id: str
    rate_id: str
    rate_version: PositiveInt
    quantity: PositiveInt
    days: PositiveInt
    unit_price_krw: Money
    amount_krw: Money


class EvidenceReference(BaseModel):
    evidence_link_id: str
    chunk_id: str
    source_id: str
    claim: str


class EstimateDetail(Estimate):
    items: list[EstimateItem]
    fee_bps: BasisPoints
    tax_bps: BasisPoints
    pricing_date: date
    scope: dict[str, Any]
    evidence_refs: list[EvidenceReference]


class InvoiceFields[State: str](Document[Literal["INVOICE"], State]):
    contract_id: str
    kind: Literal["final"]
    currency: Literal["KRW"]
    contract_total_krw: Money
    credited_paid_snapshot_krw: Money
    amount_due_krw: Money
    payment_snapshot_hash: Hash


class Invoice(InvoiceFields[DocumentStatus]):
    pass


class InvoiceDetail(Invoice):
    current_contract: Contract
