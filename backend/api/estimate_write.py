"""DEMO estimate creation and revision, inside the existing write transaction."""
from dataclasses import asdict
from datetime import date, datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, tuple_

from backend.api.core import ApiError
from backend.api import plan_service
from backend.api.estimate_schemas import EstimateCreated
from backend.api.write_service import audit, require_project
from backend.db import models as m, plan_tables
from backend.finance.estimate_integrity import (
    POLICY_SOURCE_ID, POLICY_SOURCE_HASH, REFERENCE_CLAIM, estimate_content_hash,
)
from backend.rag.policy_documents import load_policies, verify_reference, PolicyError
from backend.finance.estimate import (
    MAX_DB_INT, EstimateError, EstimateLine, RatePolicy, RateSnapshot, calculate_estimate,
)

DEMO_POLICY = RatePolicy(frozenset({1000}), frozenset({1000}))
D = m.document_version


def pricing_date():
    return datetime.now(ZoneInfo("Asia/Seoul")).date()


def invalid(reason):
    return ApiError(422, reason, code="VALIDATION_FAILED")


def guard_project(db, project_id):
    project = require_project(db, project_id, update=True)
    # MASTER PLAN routes creation and revisions through the estimating state.
    exists = select(m.contract.c.id).where(m.contract.c.project_id == project_id).exists()
    if project["status"] != "estimating" or db.scalar(select(exists)):
        raise ApiError(409, "estimate_project_not_editable", code="INVALID_TRANSITION")
    return project


def resolve_rates(db, items, effective_date):
    rate = m.rate
    keys = {(item.rate_id, item.rate_version) for item in items}
    rows = db.execute(select(rate).where(tuple_(rate.c.id, rate.c.version).in_(sorted(keys)),
        rate.c.synthetic.is_(True), rate.c.currency == "KRW",
        rate.c.valid_from <= effective_date, rate.c.valid_until >= effective_date)
        .order_by(rate.c.id, rate.c.version).with_for_update(read=True)).mappings()
    resolved = {(row["id"], row["version"]): row for row in rows}
    if resolved.keys() != keys:
        raise invalid("rate_unavailable")
    return resolved


def resolve_evidence(db, project_id, ids):
    if len(ids) != len(set(ids)):
        raise invalid("duplicate_evidence")
    chunk, source = m.chunk, m.source
    rows = db.execute(select(chunk.c.id.label("chunk_id"), source.c.id.label("source_id"),
        chunk.c.source_hash, source.c.project_id, source.c.synthetic, source.c.review_status,
        source.c.uri, chunk.c.text, chunk.c.ordinal)
        .select_from(chunk.join(source, (source.c.id == chunk.c.source_id)
                                & (source.c.source_hash == chunk.c.source_hash)))
        .where(chunk.c.id.in_(ids)).order_by(chunk.c.id)
        .with_for_update(read=True, of=(chunk, source))).mappings().all()
    if len(rows) != len(ids) or any(
        not row["synthetic"] or row["project_id"] not in (None, project_id)
        or row["review_status"] != "synthetic_local" for row in rows
    ):
        raise invalid("evidence_unavailable_or_unreviewed")
    policy = [row for row in rows if row["source_id"] == POLICY_SOURCE_ID]
    if not policy or any(row["source_hash"] != POLICY_SOURCE_HASH or row["project_id"] is not None
                         for row in policy):
        raise invalid("demo_policy_evidence_required")
    try:
        documents = load_policies()
        return [dict(row, text_hash=verify_reference(row, documents)) for row in rows]
    except PolicyError:
        raise invalid("unverified_policy_chunk") from None


def create(db, actor, trace, payload, project_id):
    project = guard_project(db, project_id)
    return persist(db, actor, trace, payload, project_id, "EST-" + uuid4().hex, 1, project=project)


def revise(db, actor, trace, payload, document_id):
    origin = db.execute(select(D.c.project_id, D.c.target_id, D.c.target_version)
        .join(m.estimate, m.estimate.c.document_version_id == D.c.id)
        .where(D.c.id == document_id, D.c.target_type == "ESTIMATE",
               D.c.materialization_status == "ready")).mappings().one_or_none()
    if origin is None:
        raise ApiError(404)
    project_id, target_id, version = origin["project_id"], origin["target_id"], origin["target_version"]
    project = guard_project(db, project_id)
    latest = db.scalar(select(func.max(D.c.target_version)).where(
        D.c.project_id == project_id, D.c.target_type == "ESTIMATE", D.c.target_id == target_id))
    if payload.expected_target_version != version or latest != version:
        raise ApiError(409, code="STALE_VERSION")
    if version == MAX_DB_INT:
        raise ApiError(409, "estimate_version_limit", code="INVALID_TRANSITION")
    return persist(db, actor, trace, payload, project_id, target_id, version + 1, document_id, project=project)


def persist(db, actor, trace, payload, project_id, target_id, version, previous=None, *, project=None):
    effective = pricing_date()
    if not date(2026, 12, 1) <= effective <= date(2026, 12, 31):
        raise invalid("demo_policy_outside_validity")
    rates = resolve_rates(db, payload.items, effective)
    references = resolve_evidence(db, project_id, payload.evidence_ids)
    try:
        lines = []
        for item in payload.items:
            rate = rates[item.rate_id, item.rate_version]
            snapshot = RateSnapshot(rate["id"], rate["version"], rate["unit_price_krw"], rate["currency"])
            lines.append(EstimateLine(snapshot, item.quantity, item.days))
        calculation = calculate_estimate(lines, fee_bps=payload.fee_bps,
                                         tax_bps=payload.tax_bps, policy=DEMO_POLICY)
    except EstimateError:
        raise invalid("estimate_calculation_or_policy") from None

    if project is None:
        project = guard_project(db, project_id)
    binding = plan_service.estimate_binding(db, project, payload, effective, previous)
    doc_id = "DOC-" + uuid4().hex
    identity = dict(document_version_id=doc_id, project_id=project_id, target_type="ESTIMATE",
                    target_id=target_id, target_version=version)
    amounts = asdict(calculation)
    amounts.pop("items")
    items = [dict(asdict(line), item_id=f"{doc_id}-ITEM-{i:03d}")
             for i, line in enumerate(calculation.items, 1)]
    evidence = [dict(evidence_link_id=f"{doc_id}-REF-{i:03d}", chunk_id=row["chunk_id"],
                     source_id=row["source_id"], source_hash=row["source_hash"], claim=REFERENCE_CLAIM)
                for i, row in enumerate(references, 1)]
    scope = {"production_plan": binding, "evidence_usage": "reference_only", "pricing_policy_source_id": POLICY_SOURCE_ID,
             "pricing_policy_source_hash": POLICY_SOURCE_HASH,
             "rate_units": {item["item_id"]: rates[item["rate_id"], item["rate_version"]]["unit"] for item in items},
             "evidence_source_hashes": {row["chunk_id"]: row["source_hash"] for row in evidence},
             "evidence_text_hashes": {row["chunk_id"]: row["text_hash"] for row in references}}
    if previous is not None:
        scope.update(previous_document_version_id=previous, change_reason=payload.change_reason)
    digest = estimate_content_hash(dict(identity, pricing_date=effective, scope=scope, **amounts),
                                   items, evidence)

    db.execute(D.insert().values(id=doc_id, project_id=project_id, target_type="ESTIMATE",
               target_id=target_id, target_version=version, content_hash=digest,
               materialization_status="assembling", status="draft"))
    db.execute(m.estimate.insert().values(document_version_id=doc_id, project_id=project_id,
               target_type="ESTIMATE", pricing_date=effective, scope_json=scope, **amounts))
    for item in items:
        fields = dict(item)
        db.execute(m.estimate_item.insert().values(id=fields.pop("item_id"), estimate_document_id=doc_id, **fields))
    for row in evidence:
        db.execute(m.evidence_link.insert().values(id=row["evidence_link_id"], document_version_id=doc_id,
                   chunk_id=row["chunk_id"], claim=row["claim"]))
    db.execute(D.update().where(D.c.id == doc_id).values(materialization_status="ready"))
    db.execute(plan_tables.estimate_link.insert().values(estimate_document_version_id=doc_id,
               project_id=project_id, decision="accepted", **binding))
    audit(db, actor, trace, "estimate.revise" if previous else "estimate.create", doc_id, project_id,
          {"content_hash": digest, "target_id": target_id, "target_version": version,
           "previous_document_version_id": previous})
    return EstimateCreated(**identity, **amounts, pricing_date=effective, content_hash=digest,
                           status="draft", materialization_status="ready")
