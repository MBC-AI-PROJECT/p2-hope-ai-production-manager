"""Invoice candidate contract and loopback settlement scenarios."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from threading import Barrier

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.api import invoice_service
from backend.db import models as m
from backend.main import create_app
from test_be02_postgresql import contract, payment
from test_be03_approval_api import (approver, check, decide, post, request, validate, validate_request)
from test_be03_write_api import credentials, headers
from test_fulfillment import CONFIRM, TRANSITION, seed_payment


def seed_invoice_sources(db):
    return {key: seed_payment(db, "SETTLE-" + key, amount, kind="balance") for key, amount in
            (("BALANCE", 1436000), ("PART", 100000), ("REMAINDER", 1336000), ("EXTRA", 1))}


def invoice_path(document, suffix=""):
    return "/invoices/" + document["document_version_id"] + suffix


def simultaneous(submit, keys):
    gate = Barrier(len(keys))

    def run(key):
        gate.wait(timeout=6)
        return submit(key)

    with ThreadPoolExecutor(max_workers=len(keys)) as pool:
        return list(pool.map(run, keys))


def bad_audit(*args):
    raise RuntimeError("Synthetic rollback after invoice write")


def exercise_invoice(client, engine, operator, agent, reader, human, contract_id, delivered, seeds, scenario,
                     monkeypatch):
    revision, deposit_id = delivered
    contract_url = "/api/v1/contracts/" + contract_id
    payment_path = "/contracts/" + contract_id + "/payments"
    payload = dict(contract_id=contract_id, kind="final")

    def transition(project_revision, target):
        return post(client, operator, TRANSITION, dict(expected_revision=project_revision, to_status=target,
                                                       reason="Synthetic invoice settlement"))

    def balance():
        return check(client.get(contract_url, headers=reader), 200)["data"]["remaining_balance_krw"]

    def pending(key):
        return check(post(client, operator, payment_path, seeds[key]), 201)["data"]["payment_id"]

    def confirm(key):
        return check(post(client, operator, f"/payments/{key}/confirm", CONFIRM), 200)["data"]

    def allocate(actor, invoice, payment_id, amount, key=None):
        return post(client, actor, invoice_path(invoice, "/payment-allocations"),
                    dict(payment_id=payment_id, amount_krw=amount), key)

    check(transition(revision, "invoicing"), 409, "INVALID_TRANSITION")
    check(post(client, agent, "/invoices", dict(payload, contract_id="UNKNOWN")), 404, "NOT_FOUND")
    partial = pending("PART") if scenario == "revise" else None
    with monkeypatch.context() as patch:
        patch.setattr(invoice_service, "audit", bad_audit)
        check(post(client, agent, "/invoices", payload, "invoice-a"), 500, "INTERNAL_ERROR")
    with engine.connect() as db:
        assert db.execute(select(m.final_invoice_identity)).all() == []
        assert db.execute(select(m.invoice)).all() == []

    if scenario == "close":
        trials = simultaneous(lambda key: post(client, agent, "/invoices", payload, key),
                              ("invoice-a", "invoice-b"))
        assert sorted(result.status_code for result in trials) == [201, 409]
        winner = next(i for i, result in enumerate(trials) if result.status_code == 201)
        original = check(trials[winner], 201)
        check(trials[1-winner], 409, "DUPLICATE_RESOURCE")
        assert check(post(client, agent, "/invoices", payload, ("invoice-a", "invoice-b")[winner]), 201) == original
    else:
        original = check(post(client, agent, "/invoices", payload, "invoice-a"), 201)
    first = original["data"]
    assert (first["contract_total_krw"], first["credited_paid_snapshot_krw"], first["amount_due_krw"]) == (
        1936000, 500000, 1436000)
    duplicate = post(client, agent, "/invoices", payload)
    check(duplicate, 409, "DUPLICATE_RESOURCE")
    check(post(client, agent, invoice_path(first, "/versions"), dict(expected_target_version=1, reason="Unchanged")),
          409, "INVALID_TRANSITION")
    invoicing = check(transition(revision, "invoicing"), 200)["data"]
    revision = invoicing["revision"]
    check(transition(revision, "awaiting_payment"), 409, "REVIEW_REQUIRED")
    check(transition(revision, "closed"), 409, "INVALID_TRANSITION")
    check(allocate(operator, first, deposit_id, 500000), 409, "REVIEW_REQUIRED")
    check(post(client, agent, f"/documents/{first['document_version_id']}/validations",
               dict(validate_request(first), content_hash="0"*64)), 409, "STALE_VERSION")
    val = validate(client, agent, first)
    assert val["result"] == "passed"
    proposed = check(request(client, agent, first, val), 201)["data"]
    check(decide(client, agent, first, proposed), 403, "FORBIDDEN")
    check(post(client, human, f"/approvals/{proposed['approval_id']}/decision",
        dict(validate_request(first), content_hash="0"*64, decision="approved", comment="Bad hash")),
        409, "STALE_VERSION")

    if scenario == "revise":
        from test_customer_workflow import capture, incoming

        confirm(partial)
        check(decide(client, human, first, proposed), 409, "PAYMENT_SNAPSHOT_STALE")
        assert validate(client, agent, first)["errors"] == [{"code": "payment_snapshot_stale"}]
        body = dict(expected_target_version=1, reason="New confirmed partial payment")
        results = simultaneous(lambda key: post(client, agent, invoice_path(first, "/versions"), body, key),
                               ("revision-a", "revision-b"))
        assert sorted(result.status_code for result in results) == [201, 409]
        document = check(next(result for result in results if result.status_code == 201), 201)["data"]
        check(next(result for result in results if result.status_code == 409), 409, "STALE_VERSION")
        assert document["target_id"] == first["target_id"] and document["target_version"] == 2
        assert (document["credited_paid_snapshot_krw"], document["amount_due_krw"]) == (600000, 1336000)
        assert document["payment_snapshot_hash"] != first["payment_snapshot_hash"]
        check(decide(client, human, first, proposed), 409, "STALE_VERSION")
        check(allocate(operator, first, deposit_id, 500000), 409, "STALE_VERSION")
        v2 = validate(client, agent, document)
        assert v2["validation_id"] != val["validation_id"]
        check(request(client, agent, document, val), 422, "VALIDATION_FAILED")
        proposed = check(request(client, agent, document, v2), 201)["data"]
        document_approval = check(decide(client, human, document, proposed), 200)["data"]
        waiting = check(transition(revision, "awaiting_payment"), 200)["data"]
        confirm(pending("REMAINDER"))
        quote = check(client.get(contract_url, headers=reader), 200)["data"]["estimate_document_id"]
        question = incoming(client, agent, "Please clarify the synthetic delivery.")
        capture(client, agent, dict(document_version_id=quote), question, "SRC-DELIVERY", "question")
        blocked = check(transition(waiting["revision"], "closed"), 409, "CLOSE_CONDITIONS_NOT_MET")
        assert blocked["error"]["details"]["reason"] == "unresolved_customer_response"
        pending("EXTRA")
        assert balance() == 0
        blocked = check(transition(waiting["revision"], "closed"), 409, "CLOSE_CONDITIONS_NOT_MET")
        assert blocked["error"]["details"]["reason"] == "pending_payment_exists"
        assert validate(client, agent, document)["validation_id"] == document_approval["validation_id"]
        listed = check(client.get("/api/v1/invoices", params={"contract_id": contract_id}, headers=reader), 200)["data"]
        assert {row["target_version"] for row in listed["items"]} == {1, 2}
        return

    document_approval = check(decide(client, human, first, proposed), 200)["data"]
    check(post(client, agent, invoice_path(first, "/versions"), dict(expected_target_version=1, reason="Retest")),
          409, "INVALID_TRANSITION")
    waiting = check(transition(revision, "awaiting_payment"), 200)["data"]
    revision = waiting["revision"]
    assert balance() == 1436000
    check(allocate(agent, first, deposit_id, 500000), 403, "FORBIDDEN")
    check(allocate(operator, first, deposit_id, 500001), 409, "ALLOCATION_CONFLICT")
    # This foreign ledger fixture is used only by the cross-contract rejection check.
    with engine.begin() as db:
        contract(db, "FOREIGN-LEDGER", project="PRJ-002", email_id="EML-002")
        payment(db, "FOREIGN-PAYMENT", "FOREIGN-LEDGER", 1000)
    check(allocate(operator, first, "FOREIGN-PAYMENT", 1000), 422, "VALIDATION_FAILED")
    with monkeypatch.context() as patch:
        patch.setattr(invoice_service, "audit", bad_audit)
        check(allocate(operator, first, deposit_id, 500000, "allocate-a"), 500, "INTERNAL_ERROR")
    with engine.connect() as db:
        assert db.execute(select(m.payment_allocation)).all() == []
    allocations = simultaneous(lambda key: allocate(operator, first, deposit_id, 500000, key),
                               ("allocate-a", "allocate-b"))
    assert sorted(result.status_code for result in allocations) == [201, 409]
    winner = next(i for i, result in enumerate(allocations) if result.status_code == 201)
    assert check(allocate(operator, first, deposit_id, 500000, ("allocate-a", "allocate-b")[winner]), 201) == (
        check(allocations[winner], 201))
    check(allocations[1-winner], 409, "ALLOCATION_CONFLICT")
    check(allocate(operator, first, deposit_id, 1, ("allocate-a", "allocate-b")[winner]), 409, "IDEMPOTENCY_CONFLICT")
    assert balance() == 1436000
    remainder = pending("BALANCE")
    check(allocate(operator, first, remainder, 1436000), 409, "PAYMENT_NOT_CONFIRMED")
    check(transition(revision, "closed"), 409, "CLOSE_CONDITIONS_NOT_MET")
    assert confirm(remainder)["remaining_balance_krw"] == 0
    assert validate(client, agent, first)["validation_id"] == document_approval["validation_id"]
    check(allocate(operator, first, remainder, 1436000), 201)
    assert balance() == 0
    detail = check(client.get("/api/v1" + invoice_path(first), headers=reader), 200)["data"]
    assert detail["amount_due_krw"] == 1436000 and detail["credited_paid_snapshot_krw"] == 500000
    assert detail["current_contract"]["outstanding_krw"] == 0
    assert detail["payment_snapshot_hash"] == first["payment_snapshot_hash"]
    assert check(transition(revision, "closed"), 200)["data"]["status"] == "closed"
    check(post(client, operator, payment_path, seeds["EXTRA"]), 409, "INVALID_TRANSITION")
    check(post(client, operator, f"/payments/{remainder}/confirm", CONFIRM), 409, "INVALID_TRANSITION")
    check(post(client, operator, f"/contracts/{contract_id}/deliveries",
               dict(status="pending", delivered_at=None, evidence_id=None)), 409, "INVALID_TRANSITION")
    check(post(client, agent, "/invoices", payload), 409, "INVALID_TRANSITION")
    check(post(client, agent, "/email-drafts", dict(project_id="PRJ-003", recipients=["client-003@example.invalid"],
         subject="Closed project", body="Synthetic closure guard")), 409, "INVALID_TRANSITION")
    check(allocate(operator, first, remainder, 1436000), 409, "INVALID_TRANSITION")
    assert balance() == 0
    with engine.connect() as db:
        events = db.execute(select(m.audit_log).where(m.audit_log.c.action == "invoice.allocate_payment")).mappings().all()
        assert len(events) == 2 and all(event["actor_id"] == "OPERATOR" for event in events)


def test_invoice_candidate_preserves_v012_and_checks_shapes(credentials, approver):
    baseline = json.loads((Path(__file__).resolve().parents[1] / "docs/openapi-v0.12-candidate.json")
                          .read_text(encoding="utf-8"))
    app = create_app()
    schema = app.openapi()
    for path, methods in baseline["paths"].items():
        assert all(schema["paths"][path][verb] == spec for verb, spec in methods.items())
    for section, entries in baseline["components"].items():
        assert all(schema["components"][section][key] == value for key, value in entries.items())
    before_runs = {op["operationId"] for methods in schema["paths"].values() for op in methods.values()
                   if op["operationId"] not in ("B35", "B36", "B37", "B38", "B39")}
    assert len(before_runs) == 41
    cases = (("B30", "/invoices", dict(contract_id="CONTRACT-EXAMPLE", kind="final"), {"amount_due_krw": 0}),
             ("B33", "/invoices/{id}/versions", dict(expected_target_version=1, reason="Update"),
              {"expected_target_version": True}),
             ("B34", "/invoices/{id}/payment-allocations", dict(payment_id="PAY-EXAMPLE", amount_krw=1),
              {"amount_krw": 0}))
    with TestClient(app) as client:
        for op, path, body, bad in cases:
            spec = schema["paths"]["/api/v1" + path]["post"]
            assert spec["operationId"] == op and spec["x-contract-status"] == "candidate"
            url = path.replace("{id}", "DOC-EXAMPLE")
            check(post(client, {}, url, body), 401, "UNAUTHENTICATED")
            check(post(client, headers(credentials, "READ"), url, body), 403, "FORBIDDEN")
            check(post(client, approver, url, body), 403, "FORBIDDEN")
            check(post(client, headers(credentials), url, dict(body, **bad)), 422, "INVALID_INPUT")
