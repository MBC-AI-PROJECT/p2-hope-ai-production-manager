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
    project = db.scalar(select(D.c.project_id).where(D.c.id == key))
    if project is None:
        raise ApiError(404)
    require_project(db, project, update=True)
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
        raise invalid(errors[0]["code"])


def validate(db, actor, trace, payload, key):
    document = locked_document(db, key)
    match_request(document, payload)
    require_state(document, (*REQUEST_STATES, "approved"))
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
