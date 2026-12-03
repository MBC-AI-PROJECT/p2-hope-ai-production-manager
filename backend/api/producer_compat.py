"""Producer v0.1 preview input and diagnostic mapping. Preview data never grants eligibility."""
from collections import Counter
from datetime import date
from typing import Annotated, Literal

from pydantic import Field, JsonValue
from sqlalchemy import select

from backend.api.estimate_schemas import EstimateItemInput
from backend.api.history_schemas import Hash
from backend.api.schemas import Identifier
from backend.api.write_schemas import Input, Revision, TextField
from backend.db import models as m


class RateReference(Input):
    rate_id: Identifier
    rate_version: Revision
    as_of: str
    unit: TextField


class Task(Input):
    item_ref: Identifier
    name: TextField
    phase: str
    quantity: Revision
    days: Revision
    work_dates: list[str]
    required: Annotated[bool, Field(strict=True)]
    reason: TextField
    source_refs: list[Identifier]
    rate_ref: RateReference | None
    availability: Literal["unverified"]


class Cost(Input):
    cost_ref: Identifier
    kind: str
    phase: str
    description: TextField
    item_refs: list[Identifier]
    source_refs: list[Identifier]
    pricing_status: Literal["rate_candidate", "unpriced", "policy_pending", "included_no_separate_charge_candidate"]


class ProducerOption(Input):
    option_id: Literal["A", "B"]
    title: TextField
    production_scope: TextField
    post_production_scope: TextField
    deliverable_spec: TextField
    tradeoff: TextField
    source_refs: list[Identifier]
    crew: Annotated[list[Task], Field(min_length=1, max_length=100)]
    equipment: Annotated[list[Task], Field(min_length=1, max_length=100)]
    schedule: Annotated[list[dict[str, JsonValue]], Field(min_length=1)]
    post_production: list[Task]
    cost_items: Annotated[list[Cost], Field(min_length=1, max_length=300)]
    risks: list[dict[str, JsonValue]]
    assumptions: list[str]
    budget_fit: Literal["unknown"]


class Handoff(Input):
    status: Literal["blocked", "preview_only"]
    option_ids: list[Literal["A", "B"]]
    can_submit_estimate: Literal[False]
    blockers: list[str]
    required_next_action: TextField


class Contingency(Input):
    intent: Literal["include"]
    suggested_bps: Literal[1000]
    approved_bps: None
    basis: None
    amount_krw: None
    policy_status: Literal["pending_review"]


class ProducerFee(Input):
    intent: Literal["separate_item"]
    amount_krw: None
    pricing_basis: None
    policy_status: Literal["pending_review"]
    duplicate_check: Literal["pending_review"]


class ProducerOutput(Input):
    result_version: Literal["0.1"]
    project_id: Identifier
    project_revision: Revision
    snapshot_id: Identifier
    production_purpose: dict[str, JsonValue]
    production_summary: TextField
    options: Annotated[list[ProducerOption], Field(max_length=2)]
    missing_information: list[dict[str, JsonValue]]
    clarification_questions: list[dict[str, JsonValue]]
    conflicts: list[dict[str, JsonValue]]
    global_risks: list[dict[str, JsonValue]]
    contingency: Contingency
    producer_fee: ProducerFee
    decision: Literal["GO", "REVIEW", "NO-GO"]
    decision_reason: TextField
    handoff: Handoff
    proposed_next_step: str
    stop_reason: str
    source_refs: list[Identifier]
    evidence_ids: list[Identifier]
    rate_refs: list[RateReference]


class RegistryRef(Input):
    ref_id: Identifier
    kind: Literal["project", "email", "rag", "human_decision"]
    source_id: Identifier
    chunk_id: Identifier | None
    project_id: Identifier | None
    scope: Literal["project", "shared"]
    origin: Literal["backend_read", "recorded_mock", "constructed_mock", "approved_kb", "mock_kb", "human_record"]
    excerpt: str
    version: str | None
    review_status: Literal["verified", "review_required", "unknown", "mock_only"]
    source_hash: Hash | None
    chunk_hash: Hash | None
    uri: str | None
    as_of: str | None


def diagnostics(result, registry, mailbox, resolve_reference, resolve_rate):
    issues = {"contingency_policy_pending", "producer_fee_policy_pending"}
    if result.decision != "GO":
        issues.add("producer_decision_blocked")
    registry_by_id = {ref.ref_id: ref for ref in registry}
    if len(registry_by_id) != len(registry):
        issues.add("duplicate_source_registry_id")
    used = set(result.source_refs)
    mapped = {}
    for option in result.options:
        tasks = option.crew + option.equipment + option.post_production
        used.update(option.source_refs)
        task_ids = {task.item_ref for task in tasks}
        if len(task_ids) != len(tasks) or len({cost.cost_ref for cost in option.cost_items}) != len(option.cost_items):
            issues.add("duplicate_cost_mapping")
        coverage = Counter(ref for cost in option.cost_items if cost.pricing_status == "rate_candidate"
                           for ref in cost.item_refs)
        covered = {ref for cost in option.cost_items for ref in cost.item_refs}
        if any(count > 1 for count in coverage.values()):
            issues.add("duplicate_cost_mapping")
        if covered - task_ids or any(task.required and coverage[task.item_ref] != 1 for task in tasks):
            issues.add("required_cost_mapping_missing")
        for cost in option.cost_items:
            used.update(cost.source_refs)
            if cost.kind == "producer_fee" and cost.pricing_status == "rate_candidate":
                issues.add("separate_producer_fee_unresolved")
        lines = []
        for task in tasks:
            used.update(task.source_refs)
            if task.rate_ref is not None and coverage[task.item_ref] == 1:
                if resolve_rate(task.rate_ref):
                    lines.append(EstimateItemInput(rate_id=task.rate_ref.rate_id, rate_version=task.rate_ref.rate_version,
                                                  quantity=task.quantity, days=task.days).model_dump())
                else:
                    issues.add("producer_rate_unverified")
            elif task.required:
                issues.add("required_rate_missing")
        mapped[option.option_id] = lines
    if len(mapped) != len(result.options):
        issues.add("duplicate_producer_option")
    if any(not resolve_rate(ref) for ref in result.rate_refs):
        issues.add("producer_rate_unverified")
    if set(result.evidence_ids) - {ref.chunk_id for ref in registry if ref.ref_id in used and ref.kind == "rag"}:
        issues.add("producer_evidence_unregistered")
    for key in sorted(used):
        ref = registry_by_id.get(key)
        if ref is None:
            issues.add("producer_source_unregistered")
        elif ref.origin in {"recorded_mock", "constructed_mock", "mock_kb"} or ref.review_status == "mock_only":
            issues.add("mock_evidence_not_live")
        elif ref.review_status != "verified" or not resolve_reference(ref, mailbox):
            issues.add("producer_source_unverified")
    return {"blockers": sorted(issues), "mapped_items": mapped}


def rate_matches(db, ref, effective):
    try:
        observed = date.fromisoformat(ref.as_of)
    except ValueError:
        return False
    if observed.isoformat() != ref.as_of or observed > effective:
        return False
    rate = m.rate
    return db.scalar(select(rate.c.id).where(
        rate.c.id == ref.rate_id, rate.c.version == ref.rate_version, rate.c.unit == ref.unit,
        rate.c.synthetic.is_(True), rate.c.currency == "KRW", rate.c.valid_from <= observed,
        rate.c.valid_until >= effective).with_for_update(read=True)) is not None
