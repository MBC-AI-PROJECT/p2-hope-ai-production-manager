"""Final invoice snapshots, allocation and settlement gates for the demo ledger."""
from datetime import UTC
from typing import Literal, TypedDict
from uuid import uuid4

from sqlalchemy import func, or_, select

from backend.api import approval_service as approvals, document_checks as checks
from backend.api import fulfillment_service as fulfillment
from backend.api.core import ApiError
from backend.api.invoice_schemas import InvoiceCreated, PaymentAllocated
from backend.api.write_service import audit
from backend.db import models as m
from backend.db.hashing import content_hash
from backend.finance.estimate import MAX_DB_INT

D, I, P, A, L = m.document_version, m.invoice, m.payment, m.approval, m.audit_log
IDENTITY = m.final_invoice_identity
SETTLEMENT_EDGES = (("delivered", "invoicing"), ("invoicing", "awaiting_payment"),
                    ("awaiting_payment", "closed"))
SNAPSHOT_ACTIONS = ("invoice.create", "invoice.revise")


class InvoicePayload(TypedDict):
    contract_id: str
    kind: Literal["final"]
    currency: Literal["KRW"]
    contract_total_krw: int
    credited_paid_snapshot_krw: int
    amount_due_krw: int
    payment_snapshot_hash: str


class InvoiceIdentity(TypedDict):
    project_id: str
    target_type: Literal["INVOICE"]
    target_id: str
    target_version: int


def billing_conditions(db, contract):
    fulfillment.verify_contract_authority(db, contract)
    if fulfillment.payment_terms(contract).final_trigger != "delivery_accepted":
        raise ApiError(409, "unsupported_final_trigger")
    fulfillment.require_deposit(db, contract)
    return fulfillment.accepted_delivery(db, contract)


def invoice_scope(db, key):
    return db.execute(select(I.c.contract_id, D.c.project_id).join(
        D, D.c.id == I.c.document_version_id).where(
        D.c.id == key, D.c.target_type == "INVOICE")).mappings().one_or_none()


def lock_invoice_contract(db, key, project_id):
    scope = invoice_scope(db, key)
    if scope is None or scope["project_id"] != project_id:
        raise ApiError(404)
    contract_project = db.scalar(select(m.contract.c.project_id).where(m.contract.c.id == scope["contract_id"]))
    if contract_project != project_id:
        raise approvals.invalid("invoice_contract_mismatch")
    return fulfillment.contract(db, scope["contract_id"], write=True)


def payment_snapshot(db, contract_id, ids=None):
    query = select(P).where(P.c.contract_id == contract_id, P.c.confirmation_status == "confirmed")
    if ids is not None:
        query = query.where(P.c.id.in_(ids))
    return [dict(payment_id=row["id"], amount_krw=row["amount_krw"], currency=row["currency"],
                 kind=row["kind"], reference=row["reference"], evidence_id=row["evidence_id"],
                 revision=row["revision"], confirmed_by=row["confirmed_by"],
                 confirmed_at=row["confirmed_at"].astimezone(UTC).isoformat())
            for row in db.execute(query.order_by(P.c.id)).mappings()]


def invoice_payload(contract, snapshot) -> InvoicePayload:
    paid = sum(row["amount_krw"] for row in snapshot)
    return {"contract_id": contract["id"], "kind": "final", "currency": contract["currency"],
            "contract_total_krw": contract["total_krw"], "credited_paid_snapshot_krw": paid,
            "amount_due_krw": contract["total_krw"] - paid,
            "payment_snapshot_hash": content_hash(dict(contract_id=contract["id"], payments=snapshot))}


def invoice_hash(document, payload):
    identity = {field: document[field] for field in ("project_id", "target_type", "target_id", "target_version")}
    return content_hash(dict(identity, payload=payload))


def write_invoice(db, actor, trace, contract, snapshot, target_id, version, previous=None, reason=None):
    key = "DOC-" + uuid4().hex
    identity: InvoiceIdentity = {"project_id": contract["project_id"], "target_type": "INVOICE",
                                 "target_id": target_id, "target_version": version}
    fields = invoice_payload(contract, snapshot)
    digest = invoice_hash(identity, fields)
    created = db.scalar(D.insert().values(id=key, status="draft", materialization_status="assembling",
        content_hash=digest, **identity).returning(D.c.created_at))
    db.execute(I.insert().values(document_version_id=key, target_type="INVOICE", **fields))
    db.execute(D.update().where(D.c.id == key).values(materialization_status="ready"))
    audit(db, actor, trace, "invoice.revise" if previous else "invoice.create", key, contract["project_id"],
          {"contract_id": contract["id"], "payment_snapshot": snapshot, "content_hash": digest,
           "previous_document_version_id": previous, "reason": reason})
    return InvoiceCreated(document_version_id=key, status="draft", materialization_status="ready",
                          created_at=created, content_hash=digest, **identity, **fields)


def create(db, actor, trace, payload, key):
    contract, project = fulfillment.contract(db, payload.contract_id, write=True)
    if db.scalar(select(IDENTITY.c.target_id).where(IDENTITY.c.contract_id == contract["id"])) is not None:
        raise ApiError(409, "final_invoice_already_exists", code="DUPLICATE_RESOURCE")
    if project["status"] != "delivered":
        raise fulfillment.invalid_transition("invoice_project_not_delivered")
    billing_conditions(db, contract)
    snapshot = payment_snapshot(db, contract["id"])
    return write_invoice(db, actor, trace, contract, snapshot, "INVOICE-" + uuid4().hex, 1)


def invoice_row(db, key):
    return db.execute(select(I).where(I.c.document_version_id == key)).mappings().one_or_none()


def revise(db, actor, trace, payload, key):
    if invoice_scope(db, key) is None:
        raise ApiError(404)
    document = approvals.locked_document(db, key)
    if document["target_version"] != payload.expected_target_version:
        raise ApiError(409, code="STALE_VERSION")
    if approved_approval(db, document) is not None:
        raise fulfillment.invalid_transition("approved_invoice_is_immutable")
    approvals.require_state(document, approvals.REQUEST_STATES)
    if document["target_version"] >= MAX_DB_INT:
        raise fulfillment.invalid_transition("invoice_version_limit")
    contract, project = lock_invoice_contract(db, key, document["project_id"])
    if project["status"] not in ("delivered", "invoicing"):
        raise fulfillment.invalid_transition("invoice_project_not_editable")
    billing_conditions(db, contract)
    row = invoice_row(db, key)
    issue = invoice_snapshot_issue(db, document, row, contract, current=False)
    if issue:
        raise approvals.invalid(issue)
    snapshot = payment_snapshot(db, contract["id"])
    if invoice_payload(contract, snapshot)["payment_snapshot_hash"] == row["payment_snapshot_hash"]:
        raise fulfillment.invalid_transition("invoice_payment_snapshot_unchanged")
    return write_invoice(db, actor, trace, contract, snapshot, document["target_id"],
                         document["target_version"] + 1, key, payload.reason)


def invoice_snapshot_issue(db, document, row, contract, *, current):
    if (row is None or document["materialization_status"] != "ready"
            or document["project_id"] != contract["project_id"] or row["contract_id"] != contract["id"]):
        return "invoice_contract_mismatch"
    target = db.scalar(select(IDENTITY.c.target_id).where(IDENTITY.c.contract_id == contract["id"]))
    if target != document["target_id"]:
        return "invoice_identity_mismatch"
    logs = db.scalars(select(L.c.details).where(L.c.project_id == document["project_id"],
        L.c.target_id == document["id"], L.c.action.in_(SNAPSHOT_ACTIONS)).limit(2)).all()
    if len(logs) != 1 or not isinstance(logs[0], dict):
        return "invoice_payment_snapshot_missing"
    snapshot = logs[0].get("payment_snapshot")
    if not isinstance(snapshot, list) or not all(isinstance(item, dict) and
            isinstance(item.get("payment_id"), str) for item in snapshot):
        return "invoice_payment_snapshot_invalid"
    stored = payment_snapshot(db, contract["id"], [item["payment_id"] for item in snapshot])
    if snapshot != stored:
        return "invoice_payment_snapshot_mismatch"
    expected = invoice_payload(contract, stored)
    if expected["amount_due_krw"] < 0 or any(row[field] != value for field, value in expected.items()):
        return "invoice_amount_or_snapshot_hash_mismatch"
    if invoice_hash(document, expected) != document["content_hash"] or logs[0].get("content_hash") != document["content_hash"]:
        return "invoice_content_hash_mismatch"
    if current and payment_snapshot(db, contract["id"]) != stored:
        return "payment_snapshot_stale"
    return None


def approved_approval(db, document):
    return db.execute(select(A).where(A.c.document_version_id == document["id"],
        A.c.approval_status == "approved").with_for_update(read=True)).mappings().one_or_none()


def require_approved_invoice(db, document, contract, approval=None):
    approval = approval if approval is not None else approved_approval(db, document)
    if (approval is None or any(approval[field] != document[field]
            for field in ("target_type", "target_id", "target_version", "content_hash"))
            or approval["approved_by"] != approval["decided_by"] or approval["approved_at"] is None):
        raise ApiError(409, "approved_invoice_required")
    principal = m.principal
    if db.scalar(select(principal.c.id).where(principal.c.id == approval["approved_by"],
        principal.c.kind == "human", principal.c.role == "approver").with_for_update(read=True)) is None:
        raise ApiError(409, "human_invoice_approval_required")
    validation = db.execute(select(m.validation).where(m.validation.c.id == approval["validation_id"])
                            ).mappings().one_or_none()
    if not checks.is_current_pass(validation, document, approval["validation_id"]):
        raise approvals.invalid("approved_invoice_validation_invalid")
    issue = invoice_snapshot_issue(db, document, invoice_row(db, document["id"]), contract, current=False)
    if issue:
        raise approvals.invalid(issue)
    return approval


def invoice_issue(db, document):
    try:
        contract, project = lock_invoice_contract(db, document["id"], document["project_id"])
        if approved_approval(db, document) is not None:
            require_approved_invoice(db, document, contract)
            return None
        if project["status"] not in ("delivered", "invoicing"):
            return "invoice_project_not_editable"
        billing_conditions(db, contract)
        return invoice_snapshot_issue(db, document, invoice_row(db, document["id"]), contract, current=True)
    except ApiError as exc:
        return exc.reason or "invoice_billing_conditions_not_met"


def allocate(db, actor, trace, payload, key):
    if invoice_scope(db, key) is None:
        raise ApiError(404)
    document = approvals.locked_document(db, key)
    contract, project = lock_invoice_contract(db, key, document["project_id"])
    if project["status"] not in ("invoicing", "awaiting_payment"):
        raise fulfillment.invalid_transition("invoice_not_open_for_allocation")
    require_approved_invoice(db, document, contract)
    payment = db.execute(select(P).where(P.c.id == payload.payment_id, P.c.contract_id == contract["id"])
                         .with_for_update()).mappings().one_or_none()
    if payment is None or payment["currency"] != contract["currency"]:
        raise approvals.invalid("allocation_payment_contract_mismatch")
    if payment["confirmation_status"] != "confirmed":
        raise ApiError(409, code="PAYMENT_NOT_CONFIRMED")
    table = m.payment_allocation
    duplicate = select(table.c.id).where(table.c.payment_id == payment["id"], table.c.invoice_document_id == key)
    if db.scalar(select(duplicate.exists())):
        raise ApiError(409, "allocation_pair_already_exists", code="ALLOCATION_CONFLICT")
    paid_allocated = db.scalar(select(func.coalesce(func.sum(table.c.amount_krw), 0))
                              .where(table.c.payment_id == payment["id"]))
    invoice_allocated = db.scalar(select(func.coalesce(func.sum(table.c.amount_krw), 0))
                                 .where(table.c.invoice_document_id == key))
    if (paid_allocated + payload.amount_krw > payment["amount_krw"]
            or invoice_allocated + payload.amount_krw > contract["total_krw"]):
        raise ApiError(409, "allocation_exceeds_available_amount", code="ALLOCATION_CONFLICT")
    allocation_id = "ALLOC-" + uuid4().hex
    db.execute(table.insert().values(id=allocation_id, payment_id=payment["id"],
               invoice_document_id=key, amount_krw=payload.amount_krw))
    audit(db, actor, trace, "invoice.allocate_payment", allocation_id, contract["project_id"],
          {"contract_id": contract["id"], "invoice_document_id": key,
           "payment_id": payment["id"], "amount_krw": payload.amount_krw})
    return PaymentAllocated(allocation_id=allocation_id)


def latest_invoice(db, contract):
    query = select(D).join(I, I.c.document_version_id == D.c.id).join(
        IDENTITY, IDENTITY.c.contract_id == I.c.contract_id).where(
        I.c.contract_id == contract["id"], D.c.project_id == contract["project_id"],
        D.c.target_type == "INVOICE", D.c.target_id == IDENTITY.c.target_id)
    row = db.execute(query.order_by(D.c.target_version.desc()).limit(1).with_for_update(of=D)).mappings().one_or_none()
    if row is None or row["materialization_status"] != "ready":
        raise fulfillment.invalid_transition("ready_final_invoice_required")
    return row


def check_closure(db, contract):
    if fulfillment.balance(db, contract).remaining_balance_krw:
        raise ApiError(409, "contract_balance_unpaid", code="CLOSE_CONDITIONS_NOT_MET")
    if db.scalar(select(select(P.c.id).where(P.c.contract_id == contract["id"],
                                            P.c.confirmation_status == "pending").exists())):
        raise ApiError(409, "pending_payment_exists", code="CLOSE_CONDITIONS_NOT_MET")
    response = m.customer_response
    confirmed_at = db.scalar(select(L.c.occurred_at).where(L.c.project_id == contract["project_id"],
        L.c.action == "client_acceptance.confirm", L.c.target_id == contract["id"]).limit(1))
    if db.scalar(select(select(response.c.id).where(response.c.project_id == contract["project_id"],
            or_(response.c.id == contract["customer_response_id"], response.c.observed_at >= confirmed_at),
            or_(response.c.unresolved_conditions_json != [],
                response.c.response_type.in_(("question", "unclear", "revision_requested",
                                              "conditional_acceptance", "rejected")))).exists())):
        raise ApiError(409, "unresolved_customer_response", code="CLOSE_CONDITIONS_NOT_MET")


def gate_transition(db, project_id, edge):
    contract = fulfillment.project_contract(db, project_id)
    delivery = billing_conditions(db, contract)
    document = latest_invoice(db, contract)
    binding = dict(delivery, invoice_document_id=document["id"], content_hash=document["content_hash"])
    if edge[1] == "invoicing":
        approvals.require_state(document, approvals.REQUEST_STATES)
        issue = invoice_snapshot_issue(db, document, invoice_row(db, document["id"]), contract, current=True)
        if issue:
            raise approvals.invalid(issue)
        return binding
    approval = require_approved_invoice(db, document, contract)
    binding["invoice_approval_id"] = approval["id"]
    if edge[1] == "closed":
        check_closure(db, contract)
    return binding
