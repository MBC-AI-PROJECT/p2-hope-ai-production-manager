"""Evidence gates for the candidate estimate-to-customer workflow."""
import re
from uuid import uuid4

from sqlalchemy import func, select

from backend.api import approval_service as approvals, customer_service as customer, document_checks as checks
from backend.api.core import ApiError
from backend.api.customer_schemas import CustomerReplyEvidenceRegistered
from backend.api.write_service import audit, received_email_hash, require_project
from backend.db import models as m

AWAIT_APPROVAL = ("estimating", "awaiting_internal_approval")
AWAIT_CLIENT = ("awaiting_internal_approval", "awaiting_client")
OFFER_TRANSITIONS = (AWAIT_APPROVAL, AWAIT_CLIENT)


def current_estimate(db, project_id):
    table = m.document_version
    scope = (table.c.project_id == project_id, table.c.target_type == "ESTIMATE")
    series = db.scalars(select(table.c.target_id).where(*scope).distinct().limit(2)).all()
    if not series:
        raise ApiError(409, "project_estimate_required", code="INVALID_TRANSITION")
    if len(series) != 1:
        raise ApiError(409, "ambiguous_project_estimate")
    key = db.scalar(select(table.c.id).where(*scope, table.c.target_id == series[0])
                    .order_by(table.c.target_version.desc()).limit(1))
    estimate = customer.estimate_document(db, project_id, key)
    approvals.require_state(estimate, (*approvals.REQUEST_STATES, "approved"))
    return estimate


def transition_binding(db, project, status):
    log = m.audit_log
    rows = db.scalars(select(log.c.details).where(
        log.c.project_id == project["project_id"], log.c.target_id == project["project_id"],
        log.c.action == "project.transition", log.c.details["revision"].as_string() == str(project["revision"]),
        log.c.details["to_status"].as_string() == status).limit(2)).all()
    if len(rows) != 1 or not isinstance(rows[0], dict) or not isinstance(rows[0].get("offer"), dict):
        raise ApiError(409, "offer_transition_evidence_required")
    return rows[0]["offer"]


def estimate_identity(estimate):
    return dict(estimate_document_id=estimate["id"], estimate_content_hash=estimate["content_hash"])


def require_bound_estimate(db, project, estimate):
    binding = transition_binding(db, project, project["status"])
    if any(binding.get(field) != value for field, value in estimate_identity(estimate).items()):
        raise ApiError(409, "offer_estimate_changed", code="STALE_VERSION")
    return binding


def gate_project_transition(db, project, edge):
    estimate = current_estimate(db, project["project_id"])
    identity = estimate_identity(estimate)
    if edge == AWAIT_APPROVAL:
        validation = checks.current_validation(db, estimate["id"])
        if validation is None:
            raise ApiError(409, "passed_estimate_validation_required")
        approvals.require_current_pass(db, estimate, validation["id"])
        return dict(identity, validation_id=validation["id"])

    require_bound_estimate(db, project, estimate)
    approval = customer.approved_estimate(db, estimate)
    address = customer.customer_address(db, project)
    if not address:
        raise ApiError(409, "synthetic_customer_address_required")
    when = m.audit_log.c.occurred_at
    send_id = db.scalar(customer.delivery_candidates(estimate, address)
                        .order_by(when.desc().nulls_first()).limit(1))
    if send_id is None:
        raise ApiError(409, "approved_simulated_delivery_required")
    receipt, sent_at = customer.verified_delivery(db, estimate, send_id, address)
    if approval["approved_at"] > sent_at:
        raise ApiError(409, "estimate_approved_after_delivery", code="APPROVAL_REQUIRED")
    return dict(identity, internal_approval_id=approval["id"], validation_id=approval["validation_id"],
                send_record_id=send_id, sent_email_document_id=receipt["email_document_id"],
                simulated_at=customer.instant(sent_at))


def require_recorded_reply(db, key, email_id, send_id):
    email = m.email
    row = db.execute(select(email).where(email.c.id == email_id, email.c.project_id == key,
        email.c.synthetic.is_(True)).with_for_update(read=True)).mappings().one_or_none()
    if row is None:
        raise approvals.invalid("invalid_received_email")
    # B05 keeps its existing DTO. This reserved message ID form is a demo-only thread reference.
    prefix = "SYNTH-REPLY:" + send_id + ":"
    if not re.fullmatch(re.escape(prefix) + r"[A-Za-z0-9_-]{1,80}", row["source_message_id"]):
        raise approvals.invalid("synthetic_reply_reference_mismatch")
    log = m.audit_log
    events = db.execute(select(log.c.details, log.c.occurred_at).where(
        log.c.project_id == key, log.c.target_id == email_id, log.c.action == "email.create")
        .limit(2)).mappings().all()
    if (len(events) != 1 or events[0]["occurred_at"] < row["received_at"]
            or not isinstance(events[0]["details"], dict)
            or events[0]["details"].get("snapshot_hash") != received_email_hash(row)):
        raise ApiError(409, "unverified_received_email")
    return row


def register_reply_evidence(db, actor, trace, payload, key):
    project = require_project(db, key, update=True)
    if project["status"] != "awaiting_client":
        raise ApiError(409, "project_not_awaiting_customer_reply", code="INVALID_TRANSITION")
    estimate = current_estimate(db, key)
    binding = require_bound_estimate(db, project, estimate)
    approval_id = binding.get("internal_approval_id")
    if payload.send_record_id != binding.get("send_record_id") or not approval_id:
        raise approvals.invalid("reply_delivery_mismatch")
    approval = customer.approved_estimate(db, estimate, approval_id)
    address = customer.customer_address(db, project)
    receipt, sent_at = customer.verified_delivery(db, estimate, payload.send_record_id, address)
    if approval["approved_at"] > sent_at:
        raise ApiError(409, "estimate_approved_after_delivery", code="APPROVAL_REQUIRED")
    email = require_recorded_reply(db, key, payload.email_id, payload.send_record_id)
    observed_at = db.scalar(select(func.clock_timestamp()))
    customer.verify_reply_timing(email, address, sent_at, observed_at)

    log = m.audit_log
    existing = db.scalars(select(log.c.target_id).where(log.c.project_id == key,
        log.c.action == "customer_reply_evidence.register", log.c.details["email_id"].as_string() == email["id"],
        log.c.details["send_record_id"].as_string() == receipt["id"]).limit(2)).all()
    if len(existing) > 1:
        raise ApiError(409, "ambiguous_registered_reply_evidence")
    if existing:
        source, _ = customer.response_references(db, key, email["id"], existing[0])
        customer.approved_delivery(db, estimate, source, email, observed_at, address)
        evidence_id, observed_at = source["id"], source["collected_at"]
    else:
        evidence_id = "SRC-REPLY-" + uuid4().hex
        digest = customer.correspondence_hash(estimate, receipt, sent_at, observed_at, email)
        db.execute(m.source.insert().values(id=evidence_id, project_id=key, synthetic=True,
            provider=customer.EVIDENCE_PROVIDER, uri=customer.EVIDENCE_URI + receipt["id"],
            title="Synthetic customer reply", source_hash=digest, review_status="synthetic_local",
            collected_at=observed_at))
        audit(db, actor, trace, "customer_reply_evidence.register", evidence_id, key,
              {**estimate_identity(estimate), "email_id": email["id"], "send_record_id": receipt["id"],
               "source_hash": digest, "observed_at": customer.instant(observed_at)})
    return CustomerReplyEvidenceRegistered(evidence_id=evidence_id, email_id=email["id"],
        send_record_id=receipt["id"], estimate_document_id=estimate["id"], observed_at=observed_at)
