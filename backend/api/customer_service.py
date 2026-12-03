"""Record customer evidence and confirm demo contracts under the shared project lock."""
from datetime import UTC
from hmac import compare_digest
import re
from uuid import uuid4

from sqlalchemy import and_, func, or_, select

from backend.api import approval_service as approvals, document_checks as checks, email_service
from backend.api.core import ApiError
from backend.api.customer_schemas import ClientAcceptanceConfirmed, CustomerResponseRecorded
from backend.api.write_service import audit, require_project
from backend.db import models as m
from backend.db.hashing import content_hash
from backend.finance.estimate import MAX_DB_INT

D, E, R, A, S = m.document_version, m.email, m.customer_response, m.approval, m.source
EVIDENCE_PROVIDER = "p2-synthetic-correspondence"
EVIDENCE_URI = "urn:p2:synthetic:customer-evidence:"


def estimate_document(db, project, key):
    row = db.execute(select(D, m.estimate.c.total_krw).join(
        m.estimate, m.estimate.c.document_version_id == D.c.id).where(
        D.c.id == key, D.c.project_id == project, D.c.target_type == "ESTIMATE",
        m.estimate.c.project_id == project, D.c.materialization_status == "ready")
        .with_for_update(of=D)).mappings().one_or_none()
    if row is None:
        raise approvals.invalid("invalid_estimate_reference")
    return row


def response_references(db, project, email_id, evidence_id):
    source = db.execute(select(S).where(S.c.id == evidence_id, S.c.project_id == project,
        S.c.synthetic.is_(True), S.c.review_status == "synthetic_local")
        .with_for_update(read=True)).mappings().one_or_none()
    if source is None:
        raise approvals.invalid("invalid_customer_evidence")
    email = None
    if email_id is not None:
        email = db.execute(select(E).where(E.c.id == email_id, E.c.project_id == project,
            E.c.synthetic.is_(True)).with_for_update(read=True)).mappings().one_or_none()
        if email is None:
            raise approvals.invalid("invalid_received_email")
    return source, email


def instant(value):
    return value.astimezone(UTC).isoformat()


def correspondence_hash(estimate, sent, occurred_at, collected_at, email):
    message = None
    if email is not None:
        message = {field: email[field] for field in ("id", "source_message_id", "sender", "subject", "body")}
        message["received_at"] = instant(email["received_at"])
    return content_hash(dict(project_id=estimate["project_id"], estimate_document_id=estimate["id"],
        estimate_content_hash=estimate["content_hash"], send_record_id=sent["id"],
        sent_email_document_id=sent["email_document_id"], sent_email_content_hash=sent["content_hash"],
        simulated_at=instant(occurred_at), collected_at=instant(collected_at), received_message=message))


def approved_delivery(db, estimate, source, email, observed_at, customer_address):
    unavailable = ApiError(409, "unverified_correspondence")
    uri = source["uri"]
    if (source["provider"] != EVIDENCE_PROVIDER or not uri.startswith(EVIDENCE_URI)
            or source["collected_at"] is None or not customer_address):
        raise unavailable
    send_id = uri.removeprefix(EVIDENCE_URI)
    if not re.fullmatch(r"SEND-[0-9a-f]{32}", send_id):
        raise unavailable
    pair, occurred = verified_delivery(db, estimate, send_id, customer_address)
    if not occurred < source["collected_at"] <= observed_at:
        raise unavailable
    if email is not None:
        verify_reply_timing(email, customer_address, occurred, source["collected_at"])
    digest = correspondence_hash(estimate, pair, occurred, source["collected_at"], email)
    if digest != source["source_hash"]:
        raise unavailable
    return send_id, occurred


def verify_reply_timing(email, address, sent_at, collected_at):
    if email["sender"] != address or not sent_at < email["received_at"] <= collected_at:
        raise ApiError(409, "unverified_correspondence")


def delivery_candidates(estimate, address):
    send, draft, log = m.send_record, m.email_draft, m.audit_log
    return select(send.c.id, log.c.occurred_at).join(
        draft, draft.c.document_version_id == send.c.email_document_id).join(
        D, D.c.id == send.c.email_document_id).outerjoin(log, and_(
        log.c.target_id == send.c.id, log.c.project_id == D.c.project_id,
        log.c.action == "email_draft.simulate_send")).where(
        D.c.project_id == estimate["project_id"], send.c.mode == "simulated",
        draft.c.related_estimate_document_id == estimate["id"],
        draft.c.recipients_json.contains([address]))


def verified_delivery(db, estimate, send_id, address):
    unavailable = ApiError(409, "unverified_correspondence")
    send, draft = m.send_record, m.email_draft
    pair = db.execute(select(send, draft.c.recipients_json).join(
        draft, draft.c.document_version_id == send.c.email_document_id).join(
        D, D.c.id == send.c.email_document_id).where(
        send.c.id == send_id, send.c.mode == "simulated", send.c.content_hash == D.c.content_hash,
        D.c.project_id == estimate["project_id"], D.c.target_type == "EMAIL",
        D.c.materialization_status == "ready", draft.c.related_estimate_document_id == estimate["id"])
        .with_for_update(of=D)).mappings().one_or_none()
    if (pair is None or not isinstance(pair["recipients_json"], list)
            or not address or address not in pair["recipients_json"]):
        raise unavailable
    log = m.audit_log
    audits = db.execute(select(log.c.occurred_at, log.c.details).where(
        log.c.project_id == estimate["project_id"], log.c.action == "email_draft.simulate_send",
        log.c.target_id == send_id).limit(2)).mappings().all()
    if len(audits) != 1:
        raise unavailable
    occurred, details = audits[0]["occurred_at"], audits[0]["details"]
    matches = dict(document_version_id=pair["email_document_id"], approval_id=pair["approval_id"],
                   content_hash=pair["content_hash"], mode="simulated")
    if (not isinstance(details, dict) or any(details.get(key) != value for key, value in matches.items())
            or pair["created_at"] > occurred):
        raise unavailable
    document = db.execute(select(D).where(D.c.id == pair["email_document_id"])).mappings().one()
    if details.get("target_version") != document["target_version"]:
        raise unavailable
    email_service.require_email_approval(db, document, pair["approval_id"])
    # A newer offer to the same customer cannot be silently displaced by an earlier reply.
    if db.scalar(select(delivery_candidates(estimate, address).where(
            send.c.id != send_id, or_(log.c.id.is_(None), log.c.occurred_at >= occurred)).exists())):
        raise ApiError(409, "newer_offer_requires_review")
    return pair, occurred


def customer_address(db, project):
    return db.scalar(select(m.client.c.email).where(m.client.c.id == project["client_id"]))


def response_snapshot(row):
    snapshot = {field: row[field] for field in (
        "id", "project_id", "estimate_document_id", "email_id", "response_type",
        "evidence_id", "unresolved_conditions_json")}
    return content_hash(dict(snapshot, observed_at=instant(row["observed_at"])))


def record_response(db, actor, trace, payload, key):
    project = require_project(db, key, update=True)
    estimate = estimate_document(db, key, payload.estimate_document_id)
    source, email = response_references(db, key, payload.email_id, payload.evidence_id)
    observed = db.scalar(select(func.clock_timestamp()))
    if email is not None and email["received_at"] > observed:
        raise approvals.invalid("received_email_is_in_the_future")
    delivery = {}
    log = m.audit_log
    registrations = db.scalars(select(log.c.details).where(
        log.c.project_id == key, log.c.target_id == source["id"],
        log.c.action == "customer_reply_evidence.register").limit(2)).all()
    if registrations:
        if (len(registrations) != 1 or email is None or not isinstance(registrations[0], dict)
                or registrations[0].get("email_id") != email["id"]
                or registrations[0].get("estimate_document_id") != estimate["id"]
                or registrations[0].get("source_hash") != source["source_hash"]):
            raise approvals.invalid("registered_reply_evidence_mismatch")
    if email is None or registrations:
        send_id, sent_at = approved_delivery(db, estimate, source, email, observed, customer_address(db, project))
        delivery = dict(send_record_id=send_id, simulated_at=instant(sent_at))

    response_id = "RESP-" + uuid4().hex
    row = dict(id=response_id, project_id=key, estimate_document_id=estimate["id"], email_id=payload.email_id,
               response_type=payload.response_type, evidence_id=payload.evidence_id,
               unresolved_conditions_json=payload.unresolved_conditions, observed_at=observed, verified_by=None)
    db.execute(R.insert().values(**row))
    audit(db, actor, trace, "customer_response.record", response_id, key,
          {"snapshot_hash": response_snapshot(row), "source_hash": source["source_hash"],
           "estimate_document_id": estimate["id"], "email_id": payload.email_id,
           "evidence_id": payload.evidence_id, "observed_at": instant(observed), **delivery})
    return CustomerResponseRecorded(response_id=response_id, response_type=payload.response_type)


def verify_response(db, estimate, key):
    row = db.execute(select(R).where(R.c.id == key, R.c.project_id == estimate["project_id"],
        R.c.estimate_document_id == estimate["id"]).with_for_update()).mappings().one_or_none()
    if (row is None or row["response_type"] != "explicit_acceptance"
            or row["unresolved_conditions_json"] != [] or row["verified_by"] is not None):
        raise ApiError(409, code="CUSTOMER_ACCEPTANCE_REQUIRED")
    source, email = response_references(db, row["project_id"], row["email_id"], row["evidence_id"])
    log = m.audit_log
    snapshots = db.execute(select(log.c.details).where(
        log.c.project_id == row["project_id"], log.c.action == "customer_response.record",
        log.c.target_id == key).limit(2)).scalars().all()
    if (email is None or len(snapshots) != 1 or not isinstance(snapshots[0], dict)
            or snapshots[0].get("snapshot_hash") != response_snapshot(row)
            or snapshots[0].get("source_hash") != source["source_hash"]):
        raise ApiError(409, "unverified_response_snapshot")
    if db.scalar(select(select(R.c.id).outerjoin(E, E.c.id == R.c.email_id).where(
            R.c.project_id == row["project_id"], R.c.id != key,
            or_(R.c.observed_at >= row["observed_at"], E.c.received_at >= email["received_at"])).exists())):
        raise ApiError(409, "subsequent_customer_response")
    # B05 and B22 serialize against this project's write lock.
    if db.scalar(select(select(E.c.id).where(E.c.project_id == row["project_id"], E.c.synthetic.is_(True),
            E.c.sender == email["sender"], E.c.id != email["id"],
            E.c.received_at >= email["received_at"]).exists())):
        raise ApiError(409, "subsequent_customer_email")
    return row, source, email


def approved_estimate(db, estimate, approval_id=None):
    query = select(A).where(A.c.document_version_id == estimate["id"],
        A.c.target_type == "ESTIMATE", A.c.target_id == estimate["target_id"],
        A.c.target_version == estimate["target_version"], A.c.content_hash == estimate["content_hash"],
        A.c.approval_status == "approved")
    if approval_id is not None:
        query = query.where(A.c.id == approval_id)
    row = db.execute(query.with_for_update(read=True)).mappings().one_or_none()
    if (row is None or row["decided_by"] != row["approved_by"]
            or row["decided_at"] is None or row["approved_at"] is None):
        raise ApiError(409, code="APPROVAL_REQUIRED")
    principal = m.principal
    if db.scalar(select(principal.c.id).where(principal.c.id == row["approved_by"],
            principal.c.kind == "human", principal.c.role == "approver", principal.c.active.is_(True))
            .with_for_update(read=True)) is None:
        raise ApiError(409, "active_human_approver_required", code="APPROVAL_REQUIRED")
    approvals.require_current_pass(db, estimate, row["validation_id"])
    return row


def confirm_acceptance(db, actor, trace, payload, key):
    project = require_project(db, key, update=True)
    if payload.expected_project_revision != project["revision"]:
        raise ApiError(409, code="STALE_VERSION")
    if db.scalar(select(select(m.contract.c.id).where(m.contract.c.project_id == key).exists())):
        raise ApiError(409, "project_contract_exists", code="DUPLICATE_RESOURCE")
    if project["status"] != "awaiting_client" or project["revision"] >= MAX_DB_INT:
        raise ApiError(409, "project_not_ready_for_acceptance", code="INVALID_TRANSITION")

    estimate = estimate_document(db, key, payload.estimate_document_id)
    if (checks.latest_version(db, estimate) != estimate["target_version"]
            or not compare_digest(payload.content_hash, estimate["content_hash"])):
        raise ApiError(409, code="STALE_VERSION")
    approvals.require_state(estimate, (*approvals.REQUEST_STATES, "approved"))
    response, evidence, received = verify_response(db, estimate, payload.customer_response_id)
    approval = approved_estimate(db, estimate, payload.internal_approval_id)
    send_id, sent_at = approved_delivery(db, estimate, evidence, received, response["observed_at"],
                                        customer_address(db, project))
    if approval["approved_at"] > sent_at:
        raise ApiError(409, "estimate_approved_after_delivery", code="APPROVAL_REQUIRED")

    terms, total = payload.payment_terms, estimate["total_krw"]
    if terms.deposit_due_krw > total:
        raise approvals.invalid("deposit_exceeds_estimate_total")
    contract_id = "CONTRACT-" + uuid4().hex
    db.execute(R.update().where(R.c.id == response["id"]).values(verified_by=actor))
    db.execute(m.contract.insert().values(id=contract_id, project_id=key, estimate_document_id=estimate["id"],
        customer_response_id=response["id"], internal_approval_id=approval["id"], currency=terms.currency,
        total_krw=total, payment_terms_json=terms.model_dump(mode="json"), deposit_due_krw=terms.deposit_due_krw,
        status="active"))
    revision = project["revision"] + 1
    db.execute(m.project.update().where(m.project.c.id == key).values(status="confirmed", revision=revision))
    audit(db, actor, trace, "client_acceptance.confirm", contract_id, key,
          {"customer_response_id": response["id"], "email_id": response["email_id"],
           "evidence_id": evidence["id"], "send_record_id": send_id, "estimate_document_id": estimate["id"],
           "internal_approval_id": approval["id"], "content_hash": estimate["content_hash"],
           "total_krw": total, "from_status": project["status"], "to_status": "confirmed",
           "previous_revision": project["revision"], "revision": revision})
    return ClientAcceptanceConfirmed(contract_id=contract_id, project_status="confirmed", currency="KRW",
        total_krw=total, deposit_due_krw=terms.deposit_due_krw, confirmed_deposit_krw=0, confirmed_paid_krw=0,
        remaining_balance_krw=total)
