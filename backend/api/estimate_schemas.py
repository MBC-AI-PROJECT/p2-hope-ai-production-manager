"""Strict inputs and the saved estimate version envelope."""
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field, PositiveInt

from backend.api.history_schemas import Hash
from backend.api.schemas import Identifier, Money
from backend.api.write_schemas import Input, Revision, Title


Bps = Annotated[int, Field(strict=True, ge=0, le=10000)]


class EstimateItemInput(Input):
    rate_id: Identifier
    rate_version: Revision
    quantity: Revision
    days: Revision


class CreateEstimate(Input):
    items: Annotated[list[EstimateItemInput], Field(min_length=1, max_length=100)]
    fee_bps: Bps
    tax_bps: Bps
    evidence_ids: Annotated[list[Identifier], Field(min_length=1, max_length=50)]


class ReviseEstimate(CreateEstimate):
    expected_target_version: Revision
    change_reason: Title


class EstimateCreated(BaseModel):
    document_version_id: str
    project_id: str
    target_type: Literal["ESTIMATE"]
    target_id: str
    target_version: PositiveInt
    content_hash: Hash
    status: Literal["draft"]
    materialization_status: Literal["ready"]
    pricing_date: date
    currency: Literal["KRW"]
    fee_bps: Bps
    tax_bps: Bps
    subtotal_krw: Money
    fee_krw: Money
    taxable_krw: Money
    tax_krw: Money
    total_krw: Money
