"""B18-B20 transactional workflows; the ready document row remains immutable."""
from datetime import UTC, datetime, timedelta
from hmac import compare_digest
from uuid import uuid4

from sqlalchemy import func, select

from backend.api import document_checks as checks
from backend.api.approval_schemas import ApprovalRequested, ValidationIssue, ValidationResult
from backend.api.core import ApiError
from backend.api.history_schemas import Approval
from backend.api.write_service import audit, require_project
from backend.db import models as m

D, V, A = m.document_version, m.validation, m.approval
REQUEST_STATES = ("draft", "validated")


def invalid(reason):
    return ApiError(422, reason, code="VALIDATION_FAILED")


def locked_document(db, key):
    identity = db.execute(select(D.c.project_id, D.c.target_type).where(D.c.id == key)).one_or_none()
    if identity is None:
        raise ApiError(404)
    project, kind = identity
    require_project(db, project, update=True)
    if kind == "INVOICE":
        from backend.api.invoice_service import lock_invoice_contract

        lock_invoice_contract(db, key, project)
    row = db.execute(select(D).where(D.c.id == key, D.c.project_id == project)
                     .with_for_update()).mappings().one_or_none()
    if row is None:
        raise ApiError(404)
    if checks.latest_version(db, row) != row["target_version"]:
        raise ApiError(409, code="STALE_VERSION")
    if row["materialization_status"] != "ready":
        raise ApiError(409, "document_not_ready", code="INVALID_TRANSITION")
    return row


def match_request(document, payload):
    if payload.expected_target_version != document["target_version"]:
        raise ApiError(409, code="STALE_VERSION")
    if not compare_digest(payload.content_hash, document["content_hash"]):
        raise ApiError(409, "content_hash_mismatch", code="STALE_VERSION")


def require_state(document, allowed):
    if document["status"] not in allowed:
        raise ApiError(409, "document_workflow_not_eligible", code="INVALID_TRANSITION")


def require_current_pass(db, document, validation_id):
    if not checks.is_current_pass(checks.current_validation(db, document["id"]), document, validation_id):
        raise invalid("current_passed_validation_required")
    errors = checks.document_errors(db, document)
    if errors:
        if document["target_type"] == "INVOICE" and errors[0]["code"] == "payment_snapshot_stale":
            raise ApiError(409, code="PAYMENT_SNAPSHOT_STALE")
        raise invalid(errors[0]["code"])


def verify_invoice_approval_stage(db, document):
    if document["target_type"] == "INVOICE":
        from backend.api.invoice_service import lock_invoice_contract

        _, project = lock_invoice_contract(db, document["id"], document["project_id"])
        if project["status"] != "invoicing":
            raise ApiError(409, "project_not_invoicing", code="INVALID_TRANSITION")


def validate(db, actor, trace, payload, key):
    document = locked_document(db, key)
    match_request(document, payload)
    require_state(document, (*REQUEST_STATES, "approved"))
    if document["target_type"] == "INVOICE":
        from backend.api import invoice_service

        approved = invoice_service.approved_approval(db, document)
        if approved is not None:
            contract, _ = invoice_service.lock_invoice_contract(db, key, document["project_id"])
            invoice_service.require_approved_invoice(db, document, contract, approved)
            return ValidationResult(validation_id=approved["validation_id"], result="passed", errors=[])
    errors = checks.document_errors(db, document)
    result = "failed" if errors else "passed"
    validation_id = "VAL-" + uuid4().hex
    # DB now() is the transaction start time and could predate waiting on a project lock.
    previous = select(func.max(V.c.created_at)).where(V.c.document_version_id == key).scalar_subquery()
    db.execute(V.insert().values(id=validation_id, document_version_id=key, content_hash=document["content_hash"],
               result=result, errors_json=errors, rule_version=checks.RULE_VERSION,
               created_at=func.greatest(func.clock_timestamp(), previous + timedelta(microseconds=1))))
    audit(db, actor, trace, "document.validate", validation_id, document["project_id"],
          {"document_version_id": key, "result": result, "rule_version": checks.RULE_VERSION})
    return ValidationResult(validation_id=validation_id, result=result,
                            errors=[ValidationIssue(**issue) for issue in errors])


def request_approval(db, actor, trace, payload, key):
    document = locked_document(db, payload.document_version_id)
    require_state(document, REQUEST_STATES)
    verify_invoice_approval_stage(db, document)
    exists = select(A.c.id).where(A.c.document_version_id == document["id"],
                                 A.c.approval_status.in_(("pending", "approved"))).exists()
    if db.scalar(select(exists)):
        raise ApiError(409, "approval_already_exists", code="DUPLICATE_RESOURCE")
    require_current_pass(db, document, payload.validation_id)
    approval_id = "APR-" + uuid4().hex
    identity = {field: document[field] for field in ("target_type", "target_id", "target_version", "content_hash")}
    db.execute(A.insert().values(id=approval_id, document_version_id=document["id"],
               validation_id=payload.validation_id, requested_by=actor, comment=payload.comment,
               approval_status="pending", **identity))
    audit(db, actor, trace, "approval.request", approval_id, document["project_id"],
          {"document_version_id": document["id"], "validation_id": payload.validation_id})
    return ApprovalRequested(approval_id=approval_id, approval_status="pending")


def decide(db, actor, trace, payload, key):
    document_id = db.scalar(select(A.c.document_version_id).where(A.c.id == key))
    if document_id is None:
        raise ApiError(404)
    document = locked_document(db, document_id)
    match_request(document, payload)
    require_state(document, REQUEST_STATES)
    verify_invoice_approval_stage(db, document)
    pending = db.execute(select(A).where(A.c.id == key, A.c.document_version_id == document_id)
                         .with_for_update()).mappings().one_or_none()
    if pending is None:
        raise ApiError(404)
    if pending["approval_status"] != "pending":
        raise ApiError(409, "approval_already_decided", code="INVALID_TRANSITION")
    if any(pending[field] != document[field] for field in
           ("target_type", "target_id", "target_version", "content_hash")):
        raise invalid("approval_document_mismatch")
    if payload.decision == "approved":
        require_current_pass(db, document, pending["validation_id"])
    else:
        # Rejection remains safe when evidence is damaged or a later validation failed.
        validation = db.execute(select(V.c.id).where(V.c.id == pending["validation_id"],
            V.c.document_version_id == document_id, V.c.content_hash == pending["content_hash"])).scalar_one_or_none()
        if validation is None:
            raise invalid("approval_validation_mismatch")

    approved = payload.decision == "approved"
    now = datetime.now(UTC)
    updated = db.execute(A.update().where(A.c.id == key).values(
        approval_status=payload.decision, approved_by=actor if approved else None,
        approved_at=now if approved else None, decided_by=actor, decided_at=now,
        comment=payload.comment).returning(*A.c)).mappings().one()
    audit(db, actor, trace, "approval.decide", key, document["project_id"],
          {"document_version_id": document_id, "decision": payload.decision,
           "validation_id": pending["validation_id"]})
    approval = dict(updated, project_id=document["project_id"])
    approval["approval_id"] = approval.pop("id")
    return Approval.model_validate(approval)
