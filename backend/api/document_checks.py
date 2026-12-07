"""Stored document validation handlers, usable before requesting or granting approval."""
from dataclasses import asdict
from datetime import date
from hmac import compare_digest

from pydantic import ValidationError
from sqlalchemy import select, tuple_

from backend.api import estimate_write, history_repository as repo, plan_service
from backend.api.write_schemas import CreateDraft
from backend.db import models as m
from backend.db.hashing import content_hash
from backend.finance.estimate import EstimateError, EstimateLine, RateSnapshot, calculate_estimate
from backend.finance.estimate_integrity import EstimateIntegrityError, verify_stored_estimate

RULE_VERSION = "p2-document-validation-v1"
D = m.document_version
V = m.validation
A = m.approval


def latest_version(db, document):
    return db.scalar(select(D.c.target_version).where(D.c.target_type == document["target_type"],
                     D.c.target_id == document["target_id"]).order_by(D.c.target_version.desc()).limit(1))


def current_validation(db, document_id):
    query = select(V).where(V.c.document_version_id == document_id)
    return db.execute(query.order_by(V.c.created_at.desc(), V.c.id.desc()).limit(1)).mappings().one_or_none()


def is_current_pass(row, document, validation_id):
    return bool(row is not None and row["id"] == validation_id
                and row["document_version_id"] == document["id"]
                and row["content_hash"] == document["content_hash"]
                and row["rule_version"] == RULE_VERSION and row["result"] == "passed"
                and row["errors_json"] == [])


def estimate_issue(db, document):
    key = document["id"]
    row = repo.estimate(db, key)
    if row is None:
        return "estimate_payload_missing"
    # The ready trigger already protects estimate payload, lines and evidence links.
    # Lock the fully resolved mutable source/chunk rows before reading the full snapshot.
    link, chunk, source = m.evidence_link, m.chunk, m.source
    joined = link.join(chunk, link.c.chunk_id == chunk.c.id).join(source, chunk.c.source_id == source.c.id)
    db.execute(select(chunk.c.id).select_from(joined).where(link.c.document_version_id == key)
               .order_by(chunk.c.id).with_for_update(read=True, of=(chunk, source))).all()
    items = repo.estimate_items(db, key)
    try:
        verify_stored_estimate(row, items, repo.estimate_evidence_snapshot(db, key))
        plan_service.verify_estimate_link(db, row)
    except EstimateIntegrityError as exc:
        return str(exc)
    today = estimate_write.pricing_date()
    if not date(2026, 12, 1) <= today <= date(2026, 12, 31):
        return "pricing_policy_expired"

    rate = m.rate
    keys = sorted({(item["rate_id"], item["rate_version"]) for item in items})
    rows = db.execute(select(rate).where(tuple_(rate.c.id, rate.c.version).in_(keys))
                      .order_by(rate.c.id, rate.c.version).with_for_update(read=True)).mappings().all()
    rates = {(record["id"], record["version"]): record for record in rows}
    lines = []
    try:
        for item in items:
            identity = (item["rate_id"], item["rate_version"])
            current = rates.get(identity)
            if (current is None or not current["synthetic"] or current["currency"] != "KRW"
                    or not current["valid_from"] <= today <= current["valid_until"]
                    or not current["valid_from"] <= row["pricing_date"] <= current["valid_until"]):
                return "estimate_rate_unavailable"
            if (current["unit_price_krw"] != item["unit_price_krw"]
                    or current["unit"] != row["scope"]["rate_units"][item["item_id"]]):
                return "estimate_rate_snapshot_mismatch"
            lines.append(EstimateLine(RateSnapshot(*identity, item["unit_price_krw"]),
                                      item["quantity"], item["days"]))
        result = asdict(calculate_estimate(lines, fee_bps=row["fee_bps"], tax_bps=row["tax_bps"],
                                            policy=estimate_write.DEMO_POLICY))
    except EstimateError:
        return "estimate_calculation_invalid"
    calculated = result.pop("items")
    if (any(row[key] != value for key, value in result.items())
            or any(item["amount_krw"] != values["amount_krw"] for item, values in zip(items, calculated, strict=True))):
        return "estimate_calculation_mismatch"
    return None


def email_issue(db, document):
    table = m.email_draft
    row = db.execute(select(table).where(table.c.document_version_id == document["id"],
                    table.c.target_type == "EMAIL")).mappings().one_or_none()
    if row is None:
        return "email_payload_missing"
    payload = dict(project_id=document["project_id"], recipients=row["recipients_json"], subject=row["subject"],
                   body=row["body"], related_estimate_document_id=row["related_estimate_document_id"])
    try:
        if CreateDraft.model_validate(payload).model_dump(mode="json") != payload:
            return "invalid_email_payload"
        identity = {key: document[key] for key in ("project_id", "target_type", "target_id", "target_version")}
        if not compare_digest(content_hash(dict(identity, payload=payload)), document["content_hash"]):
            return "email_content_hash_mismatch"
    except (ValidationError, ValueError, TypeError):
        return "invalid_email_payload"

    related = payload["related_estimate_document_id"]
    if related is None:
        return None
    estimate = db.execute(select(D).where(D.c.id == related, D.c.project_id == document["project_id"],
                     D.c.target_type == "ESTIMATE", D.c.materialization_status == "ready")
                     .with_for_update(read=True)).mappings().one_or_none()
    if estimate is None or latest_version(db, estimate) != estimate["target_version"]:
        return "related_estimate_unavailable"
    if estimate["status"] not in ("draft", "validated", "approved"):
        return "related_estimate_unavailable"
    approval = db.execute(select(A).where(A.c.document_version_id == related, A.c.approval_status == "approved",
                          A.c.content_hash == estimate["content_hash"])
                          .with_for_update(read=True)).mappings().one_or_none()
    if approval is None or not is_current_pass(current_validation(db, related), estimate, approval["validation_id"]):
        return "related_estimate_approval_required"
    return estimate_issue(db, estimate)


def invoice_issue(db, document):
    from backend.api.invoice_service import invoice_issue as verify

    if "id" not in document or "project_id" not in document:
        return "invoice_document_binding_missing"
    return verify(db, document)


HANDLERS = {"EMAIL": email_issue, "ESTIMATE": estimate_issue, "INVOICE": invoice_issue}


def document_errors(db, document):
    handler = HANDLERS.get(document["target_type"])
    issue = handler(db, document) if handler is not None else "unsupported_document_type"
    return [{"code": issue}] if issue else []
