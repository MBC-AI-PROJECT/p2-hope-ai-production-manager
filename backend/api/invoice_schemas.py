"""Candidate requests for invoice materialization and allocation."""
from typing import Literal

from pydantic import BaseModel

from backend.api.fulfillment_schemas import PositiveMoney
from backend.api.history_schemas import InvoiceFields
from backend.api.schemas import Identifier
from backend.api.write_schemas import Input, Revision, Title


class CreateInvoice(Input):
    contract_id: Identifier
    kind: Literal["final"]


class ReviseInvoice(Input):
    expected_target_version: Revision
    reason: Title


class InvoiceCreated(InvoiceFields[Literal["draft"]]):
    pass


class AllocatePayment(Input):
    payment_id: Identifier
    amount_krw: PositiveMoney


class PaymentAllocated(BaseModel):
    allocation_id: Identifier
