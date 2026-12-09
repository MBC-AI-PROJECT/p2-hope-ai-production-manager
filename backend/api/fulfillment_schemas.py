"""Candidate B24–B28 request and response models."""
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, Field, model_validator

from backend.api.customer_schemas import PaymentTerms
from backend.api.schemas import Identifier, Money
from backend.api.write_schemas import Input, Revision, TextField, Title

PaymentKind = Literal["deposit", "balance", "other"]
PaymentStatus = Literal["pending", "confirmed"]
DeliveryStatus = Literal["pending", "delivered", "accepted"]
PositiveMoney = Annotated[Money, Field(gt=0)]


class RecordPayment(Input):
    reference: Title
    kind: PaymentKind
    amount_krw: PositiveMoney
    currency: Literal["KRW"]
    paid_at: AwareDatetime
    evidence_id: Identifier


class ConfirmPayment(Input):
    expected_revision: Revision
    decision: Literal["confirmed", "rejected"]
    comment: TextField


class Balance(BaseModel):
    confirmed_deposit_krw: Money
    confirmed_paid_krw: Money
    remaining_balance_krw: Money


class PaymentRecorded(BaseModel):
    payment_id: Identifier
    contract_id: Identifier
    confirmation_status: Literal["pending"]
    revision: Literal[1]
    confirmed_paid_krw: Money
    remaining_balance_krw: Money


class PaymentFields[State, Actor, Timestamp](BaseModel):
    payment_id: Identifier
    contract_id: Identifier
    reference: Title
    kind: PaymentKind
    amount_krw: PositiveMoney
    currency: Literal["KRW"]
    paid_at: AwareDatetime
    confirmation_status: State
    evidence_id: Identifier
    confirmed_by: Actor
    confirmed_at: Timestamp
    revision: Revision


class PaymentDetail(PaymentFields[PaymentStatus, Identifier | None, AwareDatetime | None]):
    pass


class PaymentConfirmed(PaymentFields[Literal["confirmed"], Identifier, AwareDatetime], Balance):
    pass


class RecordDelivery(Input):
    status: DeliveryStatus
    delivered_at: AwareDatetime | None
    evidence_id: Identifier | None

    @model_validator(mode="after")
    def verify_delivery_fields(self):
        if self.status == "pending":
            valid = self.delivered_at is None and self.evidence_id is None
        else:
            valid = self.delivered_at is not None and self.evidence_id is not None
        if not valid:
            raise ValueError("Delivery date and evidence are required after pending")
        return self


class DeliveryRecorded(BaseModel):
    delivery_id: Identifier
    status: DeliveryStatus


class DeliverySummary(DeliveryRecorded):
    delivered_at: AwareDatetime | None
    evidence_id: Identifier | None
    confirmed_by: Identifier | None


class ContractDetail(Balance):
    contract_id: Identifier
    project_id: Identifier
    estimate_document_id: Identifier
    status: str
    currency: Literal["KRW"]
    total_krw: Money
    deposit_due_krw: Money
    payment_terms: PaymentTerms
    delivery: DeliverySummary | None
