"""Synthetic contract reads, payments and delivery under project and contract locks."""
from datetime import UTC
import re
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from backend.api import approval_service, fulfillment_schemas as f, service as reads
from backend.api.core import ApiError
from backend.api.customer_schemas import PaymentTerms
from backend.api.write_service import audit, require_project
from backend.db import models as m
from backend.db.hashing import content_hash
from backend.finance.estimate import MAX_DB_INT

C, P, D = m.contract, m.payment, m.delivery
PAYMENT_PROVIDER = "p2-synthetic-payment"
DELIVERY_PROVIDER = "p2-synthetic-delivery"
FULFILLMENT_EDGES = (("confirmed", "in_production"), ("in_production", "delivered"))
DELIVERY_NEXT = {None: "pending", "pending": "delivered", "delivered": "accepted"}


def invalid_transition(reason):
    return ApiError(409, reason, code="INVALID_TRANSITION")


def contract(db, key, *, write=False):
    project_id = db.scalar(select(C.c.project_id).where(C.c.id == key))
    if project_id is None:
        raise ApiError(404)
    project = require_project(db, project_id, update=True) if write else reads.require_project(db, project_id)
    query = select(C).where(C.c.id == key, C.c.project_id == project_id)
    if write:
        query = query.with_for_update()
    row = db.execute(query).mappings().one_or_none()
    if row is None:
        raise ApiError(404)
    if write and row["status"] != "active":
        raise invalid_transition("active_contract_required")
    return row, project


def balance(db, row):
    deposits, paid = db.execute(select(
        func.coalesce(func.sum(P.c.amount_krw).filter(P.c.kind == "deposit"), 0),
        func.coalesce(func.sum(P.c.amount_krw), 0)).where(
        P.c.contract_id == row["id"], P.c.confirmation_status == "confirmed")).one()
    return reads.dto(f.Balance, dict(confirmed_deposit_krw=int(deposits),
        confirmed_paid_krw=int(paid), remaining_balance_krw=row["total_krw"] - int(paid)))


def payment_terms(row):
    terms = reads.dto(PaymentTerms, row["payment_terms_json"])
    if terms.deposit_due_krw != row["deposit_due_krw"] or terms.currency != row["currency"]:
        raise ApiError(409, "contract_terms_mismatch")
    return terms


def delivery_row(db, key, *, write=False):
    query = select(D).where(D.c.contract_id == key).limit(2)
    if write:
        query = query.with_for_update()
    rows = db.execute(query).mappings().all()
    if len(rows) > 1:
        raise ApiError(409, "multiple_deliveries_require_review")
    return rows[0] if rows else None


def contract_detail(db, key):
    row, _ = contract(db, key)
    delivery = delivery_row(db, key)
    return reads.dto(f.ContractDetail, dict(
        contract_id=key, project_id=row["project_id"], estimate_document_id=row["estimate_document_id"],
        status=row["status"], currency=row["currency"], total_krw=row["total_krw"],
        deposit_due_krw=row["deposit_due_krw"], payment_terms=payment_terms(row),
        delivery=None if delivery is None else dict(delivery, delivery_id=delivery["id"]),
        **balance(db, row).model_dump()))


def payment_list(db, key, limit, cursor):
    contract(db, key)
    scope = ["contract_payments", key]
    after = reads.decode_cursor(scope, cursor)
    query = select(P).where(P.c.contract_id == key)
    if after is not None:
        query = query.where(P.c.id > after)
    rows = db.execute(query.order_by(P.c.id).limit(limit + 1)).mappings().all()
    return reads.paginated(rows, limit, scope, "id",
                           lambda row: reads.dto(f.PaymentDetail, dict(row, payment_id=row["id"])))


def reviewed_evidence(db, project_id, key, provider):
    source = m.source
    digest = db.scalar(select(source.c.source_hash).where(source.c.id == key,
        source.c.project_id == project_id, source.c.synthetic.is_(True),
        source.c.review_status == "synthetic_local", source.c.provider == provider)
        .with_for_update(read=True))
    if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
        raise approval_service.invalid("invalid_fulfillment_evidence")
    return digest


def payment_evidence_hash(project_id, payment):
    fields = {key: payment[key] for key in ("reference", "kind", "amount_krw", "currency")}
    return content_hash(dict(fields, project_id=project_id,
                             paid_at=payment["paid_at"].astimezone(UTC).isoformat()))


def verify_payment_evidence(db, contract_row, payment):
    digest = reviewed_evidence(db, contract_row["project_id"], payment["evidence_id"], PAYMENT_PROVIDER)
    if digest != payment_evidence_hash(contract_row["project_id"], payment):
        raise approval_service.invalid("payment_evidence_mismatch")
    return digest


def record_payment(db, actor, trace, payload, key):
    row, _ = contract(db, key, write=True)
    fields = payload.model_dump()
    fields["paid_at"] = payload.paid_at.astimezone(UTC)
    if fields["paid_at"] > db.scalar(select(func.clock_timestamp())):
        raise approval_service.invalid("payment_in_future")
    if payload.currency != row["currency"]:
        raise approval_service.invalid("contract_currency_mismatch")
    if db.scalar(select(P.c.id).where(P.c.reference == payload.reference)) is not None:
        raise ApiError(409, code="DUPLICATE_PAYMENT")
    digest = verify_payment_evidence(db, row, fields)
    key_payment = "PAY-" + uuid4().hex
    inserted = db.scalar(insert(P).values(id=key_payment, contract_id=key, confirmation_status="pending",
        revision=1, **fields).on_conflict_do_nothing(index_elements=[P.c.reference]).returning(P.c.id))
    if inserted is None:
        raise ApiError(409, code="DUPLICATE_PAYMENT")
    amounts = balance(db, row)
    audit(db, actor, trace, "payment.record", key_payment, row["project_id"],
          {"contract_id": key, "amount_krw": payload.amount_krw, "kind": payload.kind,
           "currency": payload.currency, "evidence_id": payload.evidence_id, "source_hash": digest,
           "confirmation_status": "pending", "revision": 1})
    return f.PaymentRecorded(payment_id=key_payment, contract_id=key, confirmation_status="pending", revision=1,
        confirmed_paid_krw=amounts.confirmed_paid_krw, remaining_balance_krw=amounts.remaining_balance_krw)


def confirm_payment(db, actor, trace, payload, key):
    contract_id = db.scalar(select(P.c.contract_id).where(P.c.id == key))
    if contract_id is None:
        raise ApiError(404)
    row, _ = contract(db, contract_id, write=True)
    payment = db.execute(select(P).where(P.c.id == key, P.c.contract_id == contract_id)
                         .with_for_update()).mappings().one_or_none()
    if payment is None:
        raise ApiError(404)
    if payment["revision"] != payload.expected_revision:
        raise ApiError(409, code="STALE_VERSION")
    if payment["confirmation_status"] != "pending" or payment["revision"] >= MAX_DB_INT:
        raise invalid_transition("payment_not_confirmable")
    if payload.decision == "rejected":
        raise ApiError(409, "payment_rejection_requires_schema_review")
    if payment["currency"] != row["currency"]:
        raise approval_service.invalid("contract_currency_mismatch")
    digest = verify_payment_evidence(db, row, payment)
    if payment["amount_krw"] > balance(db, row).remaining_balance_krw:
        raise ApiError(409, "payment_exceeds_contract_balance", code="OVERPAYMENT")
    updated = db.execute(P.update().where(P.c.id == key).values(confirmation_status="confirmed",
        revision=payment["revision"] + 1, confirmed_by=actor, confirmed_at=func.clock_timestamp())
        .returning(*P.c)).mappings().one()
    audit(db, actor, trace, "payment.confirm", key, row["project_id"],
          {"contract_id": contract_id, "amount_krw": payment["amount_krw"], "evidence_id": payment["evidence_id"],
           "source_hash": digest, "comment": payload.comment, "previous_revision": payment["revision"],
           "revision": updated["revision"], "confirmation_status": "confirmed"})
    return reads.dto(f.PaymentConfirmed, dict(updated, payment_id=key, **balance(db, row).model_dump()))


def record_delivery(db, actor, trace, payload, key):
    row, project = contract(db, key, write=True)
    if project["status"] != "in_production":
        raise invalid_transition("project_not_in_production")
    previous = delivery_row(db, key, write=True)
    previous_status = previous["status"] if previous else None
    if DELIVERY_NEXT.get(previous_status) != payload.status:
        raise invalid_transition("delivery_transition_not_allowed")

    delivered_at, digest = payload.delivered_at, None
    if delivered_at is not None:
        delivered_at = delivered_at.astimezone(UTC)
        if delivered_at > db.scalar(select(func.clock_timestamp())):
            raise approval_service.invalid("delivery_in_future")
        log = m.audit_log
        started = db.scalars(select(log.c.occurred_at).where(log.c.project_id == row["project_id"],
            log.c.action == "project.transition", log.c.details["to_status"].as_string() == "in_production",
            log.c.details["revision"].as_string() == str(project["revision"])).limit(2)).all()
        if len(started) != 1 or delivered_at < started[0]:
            raise invalid_transition("delivery_before_production_start")
        digest = reviewed_evidence(db, row["project_id"], payload.evidence_id, DELIVERY_PROVIDER)
    if payload.status == "accepted":
        if (previous is None or delivered_at is None or previous["delivered_at"] != delivered_at
                or previous["evidence_id"] != payload.evidence_id):
            raise approval_service.invalid("delivery_evidence_changed")
        event = delivery_event(db, row["project_id"], previous["id"], "delivered")
        if (event.get("source_hash") != digest or event.get("evidence_id") != payload.evidence_id
                or event.get("contract_id") != key or event.get("delivered_at") != delivered_at.isoformat()):
            raise ApiError(409, "delivery_evidence_changed")
    fields = dict(status=payload.status, delivered_at=delivered_at, evidence_id=payload.evidence_id,
                  confirmed_by=actor if payload.status == "accepted" else None)
    if previous:
        delivery_id = previous["id"]
        db.execute(D.update().where(D.c.id == delivery_id).values(**fields))
    else:
        delivery_id = "DELIVERY-" + uuid4().hex
        db.execute(D.insert().values(id=delivery_id, contract_id=key, **fields))
    audit(db, actor, trace, f"delivery.{payload.status}", delivery_id, row["project_id"],
          {"contract_id": key, "previous_status": previous_status, "status": payload.status,
           "evidence_id": payload.evidence_id, "source_hash": digest,
           "delivered_at": delivered_at.isoformat() if delivered_at is not None else None})
    return f.DeliveryRecorded(delivery_id=delivery_id, status=payload.status)


def delivery_event(db, project_id, key, status):
    log = m.audit_log
    events = db.execute(select(log.c.details, log.c.actor_id).where(log.c.project_id == project_id,
        log.c.action == f"delivery.{status}", log.c.target_id == key).limit(2)).mappings().all()
    if len(events) != 1 or not isinstance(events[0]["details"], dict):
        raise ApiError(409, "delivery_audit_required")
    return dict(events[0]["details"], actor_id=events[0]["actor_id"])


def verify_contract_authority(db, row):
    approval, response, log = m.approval, m.customer_response, m.audit_log
    approved = db.scalar(select(approval.c.id).where(approval.c.id == row["internal_approval_id"],
        approval.c.document_version_id == row["estimate_document_id"], approval.c.target_type == "ESTIMATE",
        approval.c.approval_status == "approved", approval.c.approved_at.is_not(None),
        approval.c.approved_by == approval.c.decided_by).with_for_update(read=True))
    verified_by = db.scalar(select(response.c.verified_by).where(response.c.id == row["customer_response_id"],
        response.c.project_id == row["project_id"], response.c.response_type == "explicit_acceptance")
        .with_for_update(read=True))
    evidence = db.scalars(select(log.c.id).where(log.c.project_id == row["project_id"],
        log.c.target_id == row["id"], log.c.action == "client_acceptance.confirm", log.c.actor_id == verified_by,
        log.c.details["internal_approval_id"].as_string() == row["internal_approval_id"],
        log.c.details["customer_response_id"].as_string() == row["customer_response_id"]).limit(2)).all()
    if not approved or not verified_by or len(evidence) != 1:
        raise ApiError(409, "contract_authority_requires_review")


def gate_project_transition(db, project_id, edge):
    row = project_contract(db, project_id)
    verify_contract_authority(db, row)
    if edge[1] == "in_production":
        require_deposit(db, row)
        return {"contract_id": row["id"], "confirmed_deposit_krw": balance(db, row).confirmed_deposit_krw}
    return accepted_delivery(db, row)


def project_contract(db, project_id):
    keys = db.scalars(select(C.c.id).where(C.c.project_id == project_id).limit(2)).all()
    if not keys:
        raise invalid_transition("active_contract_required")
    if len(keys) > 1:
        raise ApiError(409, "multiple_contracts")
    return contract(db, keys[0], write=True)[0]


def require_deposit(db, row):
    terms = payment_terms(row)
    if terms.deposit_required_before_start and balance(db, row).confirmed_deposit_krw < terms.deposit_due_krw:
        raise invalid_transition("required_deposit_not_confirmed")


def accepted_delivery(db, row):
    project_id = row["project_id"]
    delivery = delivery_row(db, row["id"], write=True)
    if delivery is None or delivery["status"] != "accepted" or not delivery["confirmed_by"]:
        raise invalid_transition("accepted_delivery_required")
    principal = m.principal
    human = db.scalar(select(principal.c.id).where(principal.c.id == delivery["confirmed_by"],
        principal.c.kind == "human", principal.c.role == "operator", principal.c.active.is_(True))
        .with_for_update(read=True))
    digest = reviewed_evidence(db, project_id, delivery["evidence_id"], DELIVERY_PROVIDER)
    event = delivery_event(db, project_id, delivery["id"], "accepted")
    if (human is None or event["actor_id"] != human or event.get("source_hash") != digest
            or event.get("contract_id") != row["id"] or event.get("evidence_id") != delivery["evidence_id"]
            or event.get("delivered_at") != delivery["delivered_at"].astimezone(UTC).isoformat()):
        raise ApiError(409, "delivery_acceptance_requires_review")
    return {"contract_id": row["id"], "delivery_id": delivery["id"], "evidence_id": delivery["evidence_id"]}
