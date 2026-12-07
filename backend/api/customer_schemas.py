"""Candidate customer response and confirmed demo contract models."""
from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, StrictBool, StringConstraints, model_validator

from backend.api.history_schemas import Hash
from backend.api.schemas import Identifier, Money
from backend.api.write_schemas import Input, Revision

ResponseType = Literal["no_response", "question", "unclear", "revision_requested",
                       "explicit_acceptance", "conditional_acceptance", "rejected"]
Condition = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000,
                                             pattern=r"^[^\x00]+$")]


class RecordCustomerResponse(Input):
    estimate_document_id: Identifier
    email_id: Identifier | None
    response_type: ResponseType
    evidence_id: Identifier
    unresolved_conditions: Annotated[list[Condition], Field(max_length=50)]

    @model_validator(mode="after")
    def require_matching_email(self) -> Self:
        if (self.email_id is None) != (self.response_type == "no_response"):
            raise ValueError("Only no_response requires a null email_id")
        return self


class CustomerResponseRecorded(BaseModel):
    response_id: Identifier
    response_type: ResponseType


class RegisterCustomerReplyEvidence(Input):
    email_id: Identifier
    send_record_id: Identifier


class CustomerReplyEvidenceRegistered(BaseModel):
    evidence_id: Identifier
    email_id: Identifier
    send_record_id: Identifier
    estimate_document_id: Identifier
    observed_at: datetime


class PaymentTerms(Input):
    currency: Literal["KRW"]
    deposit_due_krw: Money
    deposit_required_before_start: StrictBool
    final_trigger: Literal["delivery_accepted"]

    @model_validator(mode="after")
    def require_positive_mandatory_deposit(self) -> Self:
        if self.deposit_required_before_start and self.deposit_due_krw == 0:
            raise ValueError("A required deposit must be positive")
        return self


class ConfirmClientAcceptance(Input):
    customer_response_id: Identifier
    estimate_document_id: Identifier
    internal_approval_id: Identifier
    content_hash: Hash
    expected_project_revision: Revision
    payment_terms: PaymentTerms


class ClientAcceptanceConfirmed(BaseModel):
    contract_id: Identifier
    project_status: Literal["confirmed"]
    currency: Literal["KRW"]
    total_krw: Money
    deposit_due_krw: Money
    confirmed_deposit_krw: Literal[0]
    confirmed_paid_krw: Literal[0]
    remaining_balance_krw: Money
