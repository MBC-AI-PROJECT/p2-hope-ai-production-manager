"""Candidate finance contract, failure and PostgreSQL concurrency checks."""
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
from threading import Barrier

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.api import fulfillment_service as service
from backend.db import models as m
from backend.db.hashing import content_hash
from backend.main import create_app
from test_be02_postgresql import contract
from test_be03_approval_api import approver, check, post
from test_be03_write_api import credentials, database, headers

PROJECT = "PRJ-003"
TRANSITION = f"/projects/{PROJECT}/transitions"
CONFIRM = dict(expected_revision=1, decision="confirmed", comment="Verified synthetic receipt")


def seed_evidence(db, key, project, provider, digest):
    db.execute(m.source.insert().values(id=key, project_id=project, provider=provider,
        uri="urn:p2:synthetic:fixture:" + key, title="Synthetic financial or delivery evidence",
        review_status="synthetic_local", synthetic=True, source_hash=digest))


def seed_payment(db, reference, amount, *, project=PROJECT, kind="deposit"):
    paid_at = datetime.now(UTC) - timedelta(minutes=1)
    body = dict(reference=reference, amount_krw=amount, currency="KRW", paid_at=paid_at, kind=kind)
    key = "SRC-" + reference
    seed_evidence(db, key, project, service.PAYMENT_PROVIDER, service.payment_evidence_hash(project, body))
    return dict(body, paid_at=paid_at.isoformat(), evidence_id=key)


def fulfillment_sources(db):
    for key, project in (("SRC-DELIVERY", PROJECT), ("SRC-CROSS-DELIVERY", "PRJ-002")):
        seed_evidence(db, key, project, service.DELIVERY_PROVIDER, content_hash({"fixture": key}))
    return seed_payment(db, "DEMO-DEPOSIT", 500000)


def exercise_fulfillment(client, operator, agent, reader, contract_id, revision, deposit, required, monkeypatch):
    path = f"/contracts/{contract_id}"
    detail = f"/api/v1{path}"
    payments = path + "/payments"
    deliveries = path + "/deliveries"
    move = dict(expected_revision=revision, to_status="in_production", reason="Synthetic production start")
    first = check(client.get(detail, headers=reader), 200)["data"]
    assert first["total_krw"] == first["remaining_balance_krw"] == 1936000
    assert first["deposit_due_krw"] == (500000 if required else 0)
    assert first["confirmed_deposit_krw"] == first["confirmed_paid_krw"] == 0
    check(post(client, agent, TRANSITION, move), 403, "FORBIDDEN")
    check(post(client, operator, TRANSITION, dict(move, expected_revision=revision - 1)), 409, "STALE_VERSION")
    confirmed_payment_id = None
    if required:
        failed = check(post(client, operator, TRANSITION, move), 409, "INVALID_TRANSITION")
        assert failed["error"]["details"]["reason"] == "required_deposit_not_confirmed"
        payment = check(post(client, operator, payments, deposit, "deposit-500k"), 201)
        assert check(post(client, operator, payments, deposit, "deposit-500k"), 201) == payment
        assert payment["data"]["confirmation_status"] == "pending"
        assert payment["data"]["remaining_balance_krw"] == 1936000
        assert check(client.get(detail, headers=reader), 200)["data"]["remaining_balance_krw"] == 1936000
        listed = check(client.get("/api/v1" + payments, headers=reader), 200)["data"]["items"]
        assert len(listed) == 1 and listed[0]["confirmation_status"] == "pending"
        check(post(client, operator, TRANSITION, move), 409, "INVALID_TRANSITION")
        url = f"/payments/{payment['data']['payment_id']}/confirm"
        check(post(client, agent, url, CONFIRM), 403, "FORBIDDEN")
        confirmed = check(post(client, operator, url, CONFIRM, "confirm-deposit"), 200)
        assert check(post(client, operator, url, CONFIRM, "confirm-deposit"), 200) == confirmed
        amounts = confirmed["data"]
        confirmed_payment_id = amounts["payment_id"]
        assert amounts["confirmed_deposit_krw"] == amounts["confirmed_paid_krw"] == 500000
        assert amounts["remaining_balance_krw"] == 1436000
        assert amounts["revision"] == 2 and amounts["confirmed_by"] == "OPERATOR"
        after = check(client.get(detail, headers=reader), 200)["data"]
        assert after["remaining_balance_krw"] == 1436000
        assert after["confirmed_deposit_krw"] == after["confirmed_paid_krw"] == 500000

    pending = dict(status="pending", delivered_at=None, evidence_id=None)
    check(post(client, operator, deliveries, pending), 409, "INVALID_TRANSITION")
    started = check(post(client, operator, TRANSITION, move), 200)["data"]
    assert started["status"] == "in_production"
    if not required:
        assert check(client.get("/api/v1" + payments, headers=reader), 200)["data"]["items"] == []
        return
    close = dict(expected_revision=started["revision"], to_status="delivered", reason="Synthetic acceptance")
    check(post(client, agent, "/invoices", dict(contract_id=contract_id, kind="final")), 409, "INVALID_TRANSITION")
    check(post(client, operator, TRANSITION, close), 409, "INVALID_TRANSITION")
    delivery = dict(status="delivered", delivered_at=datetime.now(UTC).isoformat(), evidence_id="SRC-DELIVERY")
    check(post(client, operator, deliveries, dict(delivery, status="accepted")), 409, "INVALID_TRANSITION")
    first_delivery = check(post(client, operator, deliveries, pending), 201)["data"]
    check(post(client, operator, deliveries, dict(delivery, evidence_id="SRC-CROSS-DELIVERY")),
          422, "VALIDATION_FAILED")
    check(post(client, operator, deliveries, dict(delivery, delivered_at=None)), 422, "INVALID_INPUT")
    check(post(client, operator, deliveries, dict(delivery, delivered_at=deposit["paid_at"])),
          409, "INVALID_TRANSITION")
    sent = check(post(client, operator, deliveries, delivery), 201)["data"]
    assert sent["delivery_id"] == first_delivery["delivery_id"]
    check(post(client, operator, TRANSITION, close), 409, "INVALID_TRANSITION")
    accept = dict(delivery, status="accepted")
    check(post(client, agent, deliveries, accept), 403, "FORBIDDEN")

    def fail_delivery_audit(*args):
        raise RuntimeError("Injected after delivery acceptance write")

    with monkeypatch.context() as patch:
        patch.setattr(service, "audit", fail_delivery_audit)
        check(post(client, operator, deliveries, accept, "accept-delivery"), 500, "INTERNAL_ERROR")
    still_delivered = check(client.get(detail, headers=reader), 200)["data"]["delivery"]
    assert still_delivered["status"] == "delivered" and still_delivered["confirmed_by"] is None
    check(post(client, operator, TRANSITION, close), 409, "INVALID_TRANSITION")
    accepted = check(post(client, operator, deliveries, accept, "accept-delivery"), 201)
    assert accepted["data"]["delivery_id"] == sent["delivery_id"]
    assert check(post(client, operator, deliveries, accept, "accept-delivery"), 201) == accepted
    delivered = check(post(client, operator, TRANSITION, close), 200)["data"]
    assert delivered["status"] == "delivered"
    final = check(client.get(detail, headers=reader), 200)["data"]
    assert final["delivery"]["confirmed_by"] == "OPERATOR" and final["delivery"]["status"] == "accepted"
    assert final["remaining_balance_krw"] == 1436000
    assert confirmed_payment_id is not None
    return delivered["revision"], confirmed_payment_id


def test_candidate_fulfillment_contract_preserves_v011(credentials, approver):
    baseline = json.loads((Path(__file__).resolve().parents[1] / "docs/openapi-v0.11-candidate.json")
                          .read_text(encoding="utf-8"))
    app = create_app()
    schema = app.openapi()
    for path, methods in baseline["paths"].items():
        assert all(schema["paths"][path][verb] == spec for verb, spec in methods.items())
    for section, entries in baseline["components"].items():
        assert all(schema["components"][section][key] == value for key, value in entries.items())
    before_invoice = {op["operationId"] for methods in schema["paths"].values()
                      for op in methods.values()
                      if op["operationId"] not in ("B30", "B33", "B34", "B35", "B36", "B37", "B38", "B39")}
    assert len(before_invoice) == 38
    ops = (("get", "/contracts/{id}", "B24"), ("post", "/contracts/{id}/payments", "B25"),
           ("post", "/payments/{id}/confirm", "B26"), ("get", "/contracts/{id}/payments", "B27"),
           ("post", "/contracts/{id}/deliveries", "B28"))
    payment = dict(reference="SYNTH-REFERENCE", kind="deposit", amount_krw=1, currency="KRW",
                   paid_at="2026-12-01T00:00:00Z", evidence_id="SRC-EXAMPLE")
    pending = dict(status="pending", delivered_at=None, evidence_id=None)
    payloads = {"B25": payment, "B26": CONFIRM, "B28": pending}
    with TestClient(app) as client:
        for verb, path, op in ops:
            item = schema["paths"]["/api/v1" + path][verb]
            assert item["operationId"] == op and item["x-contract-status"] == "candidate"
            url = path.replace("{id}", "SYNTH")
            if verb == "get":
                check(client.get("/api/v1" + url), 401, "UNAUTHENTICATED")
                continue
            check(post(client, {}, url, payloads[op]), 401, "UNAUTHENTICATED")
            for auth in (headers(credentials, "AGENT"), headers(credentials, "READ"), approver):
                check(post(client, auth, url, payloads[op]), 403, "FORBIDDEN")
        for delta in ({"amount_krw": 0}, {"amount_krw": True}, {"amount_krw": "500"}, {"currency": "USD"}):
            check(post(client, headers(credentials), "/contracts/SYNTH/payments", dict(payment, **delta)),
                  422, "INVALID_INPUT")
        check(post(client, headers(credentials), "/contracts/SYNTH/deliveries", dict(pending, status="unknown")),
              422, "INVALID_INPUT")


def test_postgres_payment_guards_rollback_and_concurrent_overpayment(database, credentials, monkeypatch):
    engine, client = database
    operator, reader = headers(credentials), headers(credentials, "READ")
    with engine.begin() as db:
        contract(db, "FINANCE-TEST")
        first = seed_payment(db, "FINANCE-A", 1100000)
        second = seed_payment(db, "FINANCE-B", 1200000)
        cross = seed_payment(db, "FINANCE-CROSS", 10, project="PRJ-002")
    path = "/contracts/FINANCE-TEST/payments"
    check(client.get("/api/v1/contracts/UNKNOWN", headers=reader), 404, "NOT_FOUND")
    check(post(client, operator, "/contracts/UNKNOWN/payments", first), 404, "NOT_FOUND")
    check(post(client, operator, "/payments/UNKNOWN/confirm", CONFIRM), 404, "NOT_FOUND")
    check(post(client, operator, path, cross), 422, "VALIDATION_FAILED")
    check(post(client, operator, path, dict(first, amount_krw=1)), 422, "VALIDATION_FAILED")

    def fail_audit(*args):
        raise RuntimeError("Injected after financial write")

    with monkeypatch.context() as patch:
        patch.setattr(service, "audit", fail_audit)
        check(post(client, operator, path, first, "record-first"), 500, "INTERNAL_ERROR")
    with engine.connect() as db:
        assert db.execute(select(m.payment)).all() == []
    response = check(post(client, operator, path, first, "record-first"), 201)
    assert check(post(client, operator, path, first, "record-first"), 201) == response
    check(post(client, operator, path, first), 409, "DUPLICATE_PAYMENT")
    check(post(client, operator, path, dict(first, amount_krw=1), "record-first"), 409, "IDEMPOTENCY_CONFLICT")
    one = response["data"]["payment_id"]
    two = check(post(client, operator, path, second), 201)["data"]["payment_id"]
    path_one = f"/payments/{one}/confirm"
    check(post(client, operator, path_one, dict(CONFIRM, expected_revision=2)), 409, "STALE_VERSION")
    deferred = check(post(client, operator, path_one, dict(CONFIRM, decision="rejected")), 409, "REVIEW_REQUIRED")
    assert deferred["error"]["details"]["reason"] == "payment_rejection_requires_schema_review"
    with monkeypatch.context() as patch:
        patch.setattr(service, "audit", fail_audit)
        check(post(client, operator, path_one, CONFIRM, "confirm-a"), 500, "INTERNAL_ERROR")
    with engine.connect() as db:
        assert db.execute(select(m.payment.c.confirmation_status, m.payment.c.revision)).all() == [
            ("pending", 1), ("pending", 1)]
    gate = Barrier(2)

    def confirm(item):
        key, idempotency = item
        gate.wait(timeout=5)
        return post(client, operator, f"/payments/{key}/confirm", CONFIRM, idempotency)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(confirm, ((one, "confirm-a"), (two, "confirm-b"))))
    assert sorted(result.status_code for result in results) == [200, 409]
    winner = check(next(result for result in results if result.status_code == 200), 200)["data"]
    check(next(result for result in results if result.status_code == 409), 409, "OVERPAYMENT")
    check(post(client, operator, f"/payments/{winner['payment_id']}/confirm",
               dict(CONFIRM, expected_revision=2)), 409, "INVALID_TRANSITION")
    first_page = check(client.get("/api/v1" + path, headers=reader, params={"limit": 1}), 200)["data"]
    second_page = check(client.get("/api/v1" + path, headers=reader,
                                  params={"limit": 1, "cursor": first_page["next_cursor"]}), 200)["data"]
    assert {first_page["items"][0]["payment_id"], second_page["items"][0]["payment_id"]} == {one, two}
    assert second_page["next_cursor"] is None
    with engine.connect() as db:
        events = db.execute(select(m.audit_log).where(m.audit_log.c.action.in_(
            ("payment.record", "payment.confirm")))).mappings().all()
        assert len(events) == 3 and all(event["actor_id"] == "OPERATOR" for event in events)
        assert sum(event["action"] == "payment.confirm" for event in events) == 1
        assert db.execute(select(m.invoice)).all() == []
        assert db.execute(select(m.payment_allocation)).all() == []
