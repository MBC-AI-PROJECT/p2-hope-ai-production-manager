"""Synthetic Production Plan candidate DTOs."""
from datetime import datetime
from typing import Annotated, Literal
from pydantic import Field, StrictBool
from backend.api.producer_compat import ProducerOutput, RegistryRef
from backend.api.estimate_schemas import EstimateItemInput
from backend.api.history_schemas import Hash
from backend.api.schemas import Identifier
from backend.api.write_schemas import Input, Revision, TextField

OptionId = Literal["A", "B"]

class Option(Input):
    option_id: OptionId
    items: Annotated[list[EstimateItemInput], Field(min_length=1, max_length=100)]
    producer_fee: Literal["not_required", "unresolved"]
    contingency: Literal["not_required", "unresolved"]

class ProducerResult(Input):
    schema_version: Literal["p0-synthetic-candidate"]
    decision: Literal["GO", "NO-GO"]
    can_submit_estimate: StrictBool
    blockers: Annotated[list[TextField], Field(max_length=50)]
    source_refs: Annotated[list[Identifier], Field(min_length=1, max_length=200)]
    options: Annotated[list[Option], Field(min_length=1, max_length=2)]

class SourceRef(Input):
    ref_id: Identifier
    claim_path: Annotated[str, Field(max_length=200, pattern=r"^/options/[01]/items/(0|[1-9][0-9]*)$")]
    kind: Literal["project", "email", "rag"]
    target_id: Identifier

class SavePlan(Input):
    expected_project_revision: Revision
    expected_plan_version: Annotated[int, Field(strict=True, ge=0, le=2147483647)]
    producer_result: ProducerResult | ProducerOutput
    source_refs: Annotated[list[SourceRef], Field(max_length=200)]
    source_registry: Annotated[list[RegistryRef], Field(max_length=200)] = Field(default_factory=list)
    source_email_ids: Annotated[list[Identifier], Field(max_length=100)]
    snapshot_id: Identifier

class CostExclusions(Input):
    contingency: TextField
    producer_fee: TextField

class ReviewPlan(Input):
    expected_project_revision: Revision
    content_hash: Hash
    selected_option_id: OptionId | None = None
    decision: Literal["accepted", "rejected"]
    reason: TextField
    cost_exclusions: CostExclusions | None = None

class PlanReceipt(Input):
    plan_id: Identifier
    plan_version_id: Identifier
    version: Revision
    content_hash: Hash

class ReviewReceipt(Input):
    review_id: Identifier
    plan_version_id: Identifier
    selected_option_id: OptionId | None
    decision: Literal["accepted", "rejected"]

class PlanEvidence(SourceRef):
    source_id: Identifier | None
    source_hash: Hash
    chunk_text_hash: Hash | None

class PlanReviewDetail(ReviewReceipt):
    reason: TextField
    reviewed_by: Identifier
    reviewed_at: datetime

class PlanDetail(PlanReceipt):
    project_id: Identifier
    synthetic: Literal[True]
    input_project_revision: Revision
    snapshot_id: Identifier
    producer_result: ProducerResult | ProducerOutput
    source_refs: list[PlanEvidence]
    review: PlanReviewDetail | None
    input_current: bool
    producer_diagnostics: dict | None = None
    source_registry: list[RegistryRef] | None = None
