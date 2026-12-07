"""Transactional email revisions and local simulated send receipts."""
from uuid import uuid4

from sqlalchemy import select

from backend.api import approval_service as approvals
from backend.api.core import ApiError
from backend.api.email_schemas import EmailSendSimulated, EmailVersionCreated
from backend.api.write_schemas import CreateDraft
from backend.api.write_service import audit, store_email_version
from backend.db import models as m


def locked_email(db, key):
    if db.scalar(select(m.email_draft.c.document_version_id).where(
            m.email_draft.c.document_version_id == key)) is None:
        raise ApiError(404)
    document = approvals.locked_document(db, key)
    approvals.require_state(document, (*approvals.REQUEST_STATES, "approved"))
    return document


def revise(db, actor, trace, payload, key):
    document = locked_email(db, key)
    version = document["target_version"]
    if payload.expected_target_version != version:
        raise ApiError(409, code="STALE_VERSION")
    if version == 2147483647:
        raise ApiError(409, "email_version_limit", code="INVALID_TRANSITION")
    project = document["project_id"]
    draft = CreateDraft(project_id=project, **payload.model_dump(exclude={"expected_target_version"}))
    result = EmailVersionCreated(**store_email_version(db, draft, document["target_id"], version + 1))
    audit(db, actor, trace, "email_draft.revise", result.document_version_id, project,
          {"previous_document_version_id": key, "target_version": result.target_version,
           "content_hash": result.content_hash})
    return result


def require_email_approval(db, document, approval_id):
    approval = m.approval
    row = db.execute(select(approval).where(
        approval.c.id == approval_id, approval.c.target_type == "EMAIL",
        approval.c.target_id == document["target_id"]).with_for_update(read=True)).mappings().one_or_none()
    if row is not None and any(row[field] != document[field] for field in ("target_version", "content_hash")):
        raise ApiError(409, code="STALE_VERSION")
    if (row is None or row["document_version_id"] != document["id"] or row["approval_status"] != "approved"
            or row["approved_by"] != row["decided_by"] or row["decided_at"] is None):
        raise ApiError(409, code="APPROVAL_REQUIRED")
    principal = m.principal
    approver = db.scalar(select(principal.c.id).where(
        principal.c.id == row["approved_by"], principal.c.active.is_(True),
        principal.c.kind == "human", principal.c.role == "approver").with_for_update(read=True))
    if approver is None:
        raise ApiError(409, "active_human_approver_required", code="APPROVAL_REQUIRED")
    approvals.require_current_pass(db, document, row["validation_id"])


def simulate_send(db, actor, trace, payload, key):
    document = locked_email(db, key)
    approvals.match_request(document, payload)
    require_email_approval(db, document, payload.approval_id)
    table = m.send_record
    existing = db.scalar(select(table.c.id).where(table.c.email_document_id == key,
                                                   table.c.mode == "simulated"))
    if existing is not None:
        return EmailSendSimulated(send_record_id=existing, mode="demo", status="simulated_sent")
    send_id = "SEND-" + uuid4().hex
    db.execute(table.insert().values(id=send_id, email_document_id=key,
               approval_id=payload.approval_id, content_hash=document["content_hash"], mode="simulated"))
    audit(db, actor, trace, "email_draft.simulate_send", send_id, document["project_id"],
          {"document_version_id": key, "approval_id": payload.approval_id,
           "target_version": document["target_version"], "content_hash": document["content_hash"],
           "mode": "simulated"})
    return EmailSendSimulated(send_record_id=send_id, mode="demo", status="simulated_sent")
