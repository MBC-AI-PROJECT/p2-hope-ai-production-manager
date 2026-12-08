"""B22/B23 candidate contract and isolated PostgreSQL customer workflows."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
from pathlib import Path
from socket import socket
from threading import Barrier, Thread
from time import monotonic, sleep
from uuid import uuid4

from fastapi.testclient import TestClient
import httpx
import pytest
from sqlalchemy import func, select
import uvicorn

from backend.api import customer_progress, customer_service, document_checks
from backend.api import estimate_write
from backend.db import models as m
from backend.main import create_app
from backend.rag.ingest_policies import ingest
from test_be03_approval_api import approver, check, decide, post, register_approver, request, validate
from test_be03_write_api import credentials, database, headers
from test_be05_estimate_api import B14, BODY, b15, estimate_db, revise
from test_email_workflow import approve, send

PROJECT = "PRJ-003"
ADDRESS = "client-003@example.invalid"
RESPONSE = f"/projects/{PROJECT}/customer-responses"
CONFIRM = f"/projects/{PROJECT}/client-acceptances"
TRANSITION = f"/projects/{PROJECT}/transitions"
REGISTER = f"/projects/{PROJECT}/customer-reply-evidence"
TERMS = dict(currency="KRW", deposit_due_krw=500000, deposit_required_before_start=True,
             final_trigger="delivery_accepted")
TYPES = ("question", "unclear", "revision_requested", "conditional_acceptance", "rejected",
         "explicit_acceptance", "no_response")


def response_body(estimate, email, source, kind="explicit_acceptance", conditions=None):
    return dict(estimate_document_id=estimate["document_version_id"], email_id=email,
                evidence_id=source, response_type=kind, unresolved_conditions=conditions or [])


def confirmation(estimate, approval, response, revision=2):
    return dict(customer_response_id=response["response_id"], estimate_document_id=estimate["document_version_id"],
                internal_approval_id=approval["approval_id"], content_hash=estimate["content_hash"],
                expected_project_revision=revision, payment_terms=TERMS)


def capture(client, agent, estimate, email, source, kind="explicit_acceptance", conditions=None):
    return check(post(client, agent, RESPONSE, response_body(estimate, email, source, kind, conditions)), 201)["data"]


def incoming(client, actor, body="I explicitly accept the sent synthetic estimate.", *, receipt=None):
    nonce = uuid4().hex
    message_id = ("SYNTH-" + nonce if receipt is None
                  else f"SYNTH-REPLY:{receipt['send_record_id']}:{nonce}")
    return check(post(client, actor, "/emails", dict(project_id=PROJECT, sender=ADDRESS,
        source_message_id=message_id, subject="Customer reply", body=body)), 201)["data"]["email_id"]


def source_for(engine, estimate, receipt=None, email_id=None):
    key = "SRC-" + uuid4().hex
    with engine.begin() as db:
        fields = dict(id=key, project_id=PROJECT, synthetic=True, review_status="synthetic_local",
                      title="Synthetic customer evidence", uri="urn:p2:synthetic:unlinked")
        if receipt is not None:
            send_id = receipt["send_record_id"]
            sent = db.execute(select(m.send_record).where(m.send_record.c.id == send_id)).mappings().one()
            event = db.scalar(select(m.audit_log.c.occurred_at).where(
                m.audit_log.c.target_id == send_id, m.audit_log.c.action == "email_draft.simulate_send"))
            email = None if email_id is None else db.execute(select(m.email).where(
                m.email.c.id == email_id)).mappings().one()
            identity = dict(project_id=PROJECT, id=estimate["document_version_id"],
                            content_hash=estimate["content_hash"])
            collected = db.scalar(select(func.clock_timestamp()))
            fields.update(uri=customer_service.EVIDENCE_URI + send_id, provider=customer_service.EVIDENCE_PROVIDER,
                          collected_at=collected,
                          source_hash=customer_service.correspondence_hash(identity, sent, event, collected, email))
        db.execute(m.source.insert().values(**fields))
    return key


def quote_and_approval(client, agent, human):
    estimate = check(client.post(B14, json=BODY, headers=agent), 201)["data"]
    return estimate, approve(client, agent, human, estimate)


def deliver(client, agent, human, estimate):
    draft = check(post(client, agent, "/email-drafts", dict(project_id=PROJECT, recipients=[ADDRESS],
        subject="Synthetic estimate", body="Synthetic offer", related_estimate_document_id=estimate["document_version_id"])),
        201)["data"]
    approval = approve(client, agent, human, draft)
    return check(send(client, agent, draft, approval), 201)["data"]


def awaiting_client(engine):
    # The MASTER PLAN entry transition is outside STEP 04-18.
    with engine.begin() as db:
        db.execute(m.project.update().where(m.project.c.id == PROJECT).values(status="awaiting_client"))


@contextmanager
def http_client():
    with socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(create_app(), access_log=False, log_level="critical"))
        worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        worker.start()
        try:
            deadline = monotonic() + 8
            while not server.started and worker.is_alive() and monotonic() < deadline:
                sleep(0.02)
            assert server.started
            with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=10, trust_env=False) as client:
                yield client
        finally:
            server.should_exit = True
            worker.join(timeout=8)
            assert not worker.is_alive()


def test_customer_candidate_contract_and_auth(credentials, approver):
    old = json.loads((Path(__file__).resolve().parents[1] / "docs/openapi-v0.10-candidate.json")
                     .read_text(encoding="utf-8"))
    app = create_app()
    schema = app.openapi()
    for path, methods in old["paths"].items():
        assert all(schema["paths"][path][method] == spec for method, spec in methods.items())
    for section, entries in old["components"].items():
        assert all(schema["components"][section][name] == spec for name, spec in entries.items())
    assert sum(map(len, old["paths"].values())) == 32
    pre_fulfillment = {op["operationId"] for methods in schema["paths"].values()
                       for op in methods.values()
                       if op["operationId"] not in ("B24", "B25", "B26", "B27", "B28", "B30", "B33", "B34",
                                                    "B35", "B36", "B37", "B38", "B39")}
    assert len(pre_fulfillment) == 33
    estimate = dict(document_version_id="DOC-EXAMPLE", content_hash="1"*64)
    record = response_body(estimate, "EML-003", "SRC-EXAMPLE")
    accept = confirmation(estimate, {"approval_id": "APR-EXAMPLE"}, {"response_id": "RESP-EXAMPLE"})
    with TestClient(app) as client:
        for name, path, body in (("B22", RESPONSE, record), ("B23", CONFIRM, accept)):
            spec = schema["paths"]["/api/v1" + path.replace(PROJECT, "{id}")]["post"]
            assert spec["operationId"] == name and spec["x-contract-status"] == "candidate"
            check(post(client, {}, path, body), 401, "UNAUTHENTICATED")
            check(post(client, headers(credentials, "READ"), path, body), 403, "FORBIDDEN")
            check(post(client, approver, path, body), 403, "FORBIDDEN")
        agent = headers(credentials, "AGENT")
        operator = headers(credentials)
        check(post(client, agent, CONFIRM, accept), 403, "FORBIDDEN")
        for values in ({"verified_by": "OPERATOR"}, {"email_id": None}, {"response_type": "no_response"},
                       {"response_type": "silent_acceptance"}, {"unresolved_conditions": ["  "]},
                       {"unresolved_conditions": ["bad\x00value"]}):
            check(post(client, agent, RESPONSE, dict(record, **values)), 422, "INVALID_INPUT")
        for terms in (dict(TERMS, currency="USD"), dict(TERMS, deposit_due_krw=-1),
                      dict(TERMS, deposit_due_krw=True), dict(TERMS, deposit_due_krw=0),
                      dict(TERMS, final_trigger="sent"), dict(TERMS, deposit_required_before_start="true")):
            check(post(client, operator, CONFIRM, dict(accept, payment_terms=terms)), 422, "INVALID_INPUT")
        check(post(client, operator, CONFIRM, dict(accept, total_krw=1)), 422, "INVALID_INPUT")


def test_postgres_records_seven_types_without_verifying_or_contracting(estimate_db, credentials, approver):
    engine, client = estimate_db
    register_approver(engine)
    agent, operator = headers(credentials, "AGENT"), headers(credentials)
    estimate, approval = quote_and_approval(client, agent, approver)
    receipt = deliver(client, agent, approver, estimate)
    email = incoming(client, agent)
    source = source_for(engine, estimate, receipt, email)
    silence_source = source_for(engine, estimate, receipt)
    awaiting_client(engine)
    for kind in TYPES:
        key = uuid4().hex
        silence = kind == "no_response"
        body = response_body(estimate, None if silence else email, silence_source if silence else source,
                             kind, ["Terms remain unresolved"] if kind == "explicit_acceptance" else [])
        first = check(post(client, agent, RESPONSE, body, key), 201)
        assert check(post(client, agent, RESPONSE, body, key), 201) == first
        assert first["data"]["response_type"] == kind
        check(post(client, agent, RESPONSE, dict(body, unresolved_conditions=["different"]), key),
              409, "IDEMPOTENCY_CONFLICT")
        check(post(client, operator, CONFIRM, confirmation(estimate, approval, first["data"])),
              409, "CUSTOMER_ACCEPTANCE_REQUIRED")
    base = response_body(estimate, email, source)
    for path, changes in ((RESPONSE.replace(PROJECT, "PRJ-404"), {}),
                          (RESPONSE.replace(PROJECT, "PRJ-002"), {"evidence_id": "CROSS", "email_id": "EML-002"}),
                          (RESPONSE, {"estimate_document_id": "DOC-404"}),
                          (RESPONSE, {"email_id": "EML-002"}), (RESPONSE, {"evidence_id": "CROSS"})):
        check(post(client, agent, path, dict(base, **changes)), 404 if "PRJ-404" in path else 422)
    check(post(client, agent, RESPONSE, response_body(estimate, None, source, "no_response")),
          409, "REVIEW_REQUIRED")
    with engine.connect() as db:
        rows = db.execute(select(m.customer_response)).mappings().all()
        assert len(rows) == 7 and all(row["verified_by"] is None for row in rows)
        assert db.execute(select(m.contract)).all() == []
        logs = db.execute(select(m.audit_log).where(m.audit_log.c.action == "customer_response.record")).mappings().all()
        assert len(logs) == 7 and {row["actor_id"] for row in logs} == {"AGENT"}
        no_response = next(row for row in logs if row["details"]["email_id"] is None)
        assert no_response["details"]["send_record_id"] == receipt["send_record_id"]


def test_postgres_evidence_timing_latest_response_and_approval(estimate_db, credentials, approver, monkeypatch):
    engine, client = estimate_db
    register_approver(engine)
    agent, operator = headers(credentials, "AGENT"), headers(credentials)
    estimate, approval = quote_and_approval(client, agent, approver)
    earlier = "EML-003"
    generic = source_for(engine, estimate)
    record = capture(client, agent, estimate, earlier, generic)
    payload = confirmation(estimate, approval, record)
    check(post(client, operator, CONFIRM, payload), 409, "INVALID_TRANSITION")
    awaiting_client(engine)
    check(post(client, operator, CONFIRM, dict(payload, expected_project_revision=1)), 409, "STALE_VERSION")
    check(post(client, operator, CONFIRM, dict(payload, content_hash="f"*64)), 409, "STALE_VERSION")
    check(post(client, operator, CONFIRM, dict(payload, internal_approval_id="APR-404")), 409, "APPROVAL_REQUIRED")
    check(post(client, operator, CONFIRM, payload), 409, "REVIEW_REQUIRED")
    pre_delivery = incoming(client, agent)
    receipt = deliver(client, agent, approver, estimate)
    early_source = source_for(engine, estimate, receipt, pre_delivery)
    early = capture(client, agent, estimate, pre_delivery, early_source)
    # Use a distinct, still pre-delivery message to isolate chronology from duplicate classification.
    early_payload = confirmation(estimate, approval, early)
    blocked = check(post(client, operator, CONFIRM, early_payload), 409, "REVIEW_REQUIRED")
    assert blocked["error"]["details"]["reason"] == "unverified_correspondence"
    email = incoming(client, agent)
    source = source_for(engine, estimate, receipt, email)
    accepted = capture(client, agent, estimate, email, source)
    accept = confirmation(estimate, approval, accepted)
    check(post(client, operator, CONFIRM, dict(accept, payment_terms=dict(TERMS, deposit_due_krw=3000000))),
          422, "VALIDATION_FAILED")
    following = incoming(client, agent, "I reject the offer.")
    result = check(post(client, operator, CONFIRM, accept), 409, "REVIEW_REQUIRED")
    assert result["error"]["details"]["reason"] == "subsequent_customer_email"
    capture(client, agent, estimate, following, source_for(engine, estimate, receipt, following), "rejected")
    result = check(post(client, operator, CONFIRM, accept), 409, "REVIEW_REQUIRED")
    assert result["error"]["details"]["reason"] == "subsequent_customer_response"
    latest = incoming(client, agent)
    newer_acceptance = capture(client, agent, estimate, latest, source_for(engine, estimate, receipt, latest))
    with monkeypatch.context() as patch:
        patch.setattr(document_checks, "document_errors", lambda *_: [{"code": "synthetic_failed_rule"}])
        assert validate(client, agent, estimate)["result"] == "failed"
    check(post(client, operator, CONFIRM, confirmation(estimate, approval, newer_acceptance)),
          422, "VALIDATION_FAILED")
    with engine.connect() as db:
        assert db.execute(select(m.contract)).all() == []
        assert all(value is None for value in db.scalars(select(m.customer_response.c.verified_by)))


def test_postgres_revised_estimate_and_previous_approval_are_blocked(estimate_db, credentials, approver):
    engine, client = estimate_db
    register_approver(engine)
    agent, operator = headers(credentials, "AGENT"), headers(credentials)
    estimate, approval = quote_and_approval(client, agent, approver)
    newer = check(client.post(b15(estimate["document_version_id"]), json=revise(), headers=agent), 201)["data"]
    source, email = source_for(engine, estimate), incoming(client, agent)
    old_response = capture(client, agent, estimate, "EML-003", source)
    new_response = capture(client, agent, newer, email, source)
    awaiting_client(engine)
    check(post(client, operator, CONFIRM, confirmation(estimate, approval, old_response)), 409, "STALE_VERSION")
    check(post(client, operator, CONFIRM, confirmation(newer, approval, new_response)), 409, "APPROVAL_REQUIRED")
    pending = check(request(client, agent, newer, validate(client, agent, newer)), 201)["data"]
    check(post(client, operator, CONFIRM, confirmation(newer, pending, new_response)), 409, "APPROVAL_REQUIRED")
    check(decide(client, approver, newer, pending, "rejected"), 200)
    check(post(client, operator, CONFIRM, confirmation(newer, pending, new_response)), 409, "APPROVAL_REQUIRED")


def test_postgres_manifest_changes_and_newer_offer_block_confirmation(estimate_db, credentials, approver):
    engine, client = estimate_db
    register_approver(engine)
    agent, operator = headers(credentials, "AGENT"), headers(credentials)
    estimate, approval = quote_and_approval(client, agent, approver)
    receipt = deliver(client, agent, approver, estimate)
    email = incoming(client, agent)
    evidence = source_for(engine, estimate, receipt, email)
    record = capture(client, agent, estimate, email, evidence)
    payload = confirmation(estimate, approval, record)
    awaiting_client(engine)
    with engine.begin() as db:
        original = db.scalar(select(m.email.c.body).where(m.email.c.id == email))
        db.execute(m.email.update().where(m.email.c.id == email).values(body="Changed synthetic original"))
    blocked = check(post(client, operator, CONFIRM, payload), 409, "REVIEW_REQUIRED")
    assert blocked["error"]["details"]["reason"] == "unverified_correspondence"
    with engine.begin() as db:
        db.execute(m.email.update().where(m.email.c.id == email).values(body=original))
    deliver(client, agent, approver, estimate)
    blocked = check(post(client, operator, CONFIRM, payload), 409, "REVIEW_REQUIRED")
    assert blocked["error"]["details"]["reason"] == "newer_offer_requires_review"


def test_postgres_b29_ignores_passed_validation_from_superseded_offer(estimate_db, credentials):
    engine, client = estimate_db
    agent, operator = headers(credentials, "AGENT"), headers(credentials)
    first = check(client.post(B14, json=BODY, headers=agent), 201)["data"]
    assert validate(client, agent, first)["result"] == "passed"
    revised = check(client.post(b15(first["document_version_id"]), json=revise(), headers=agent), 201)["data"]
    payload = dict(expected_revision=2, to_status="awaiting_internal_approval", reason="Synthetic offer")
    check(post(client, agent, TRANSITION, payload), 403, "FORBIDDEN")
    failed = check(post(client, operator, TRANSITION, payload), 409, "REVIEW_REQUIRED")
    assert failed["error"]["details"]["reason"] == "passed_estimate_validation_required"
    assert validate(client, agent, revised)["result"] == "passed"
    assert check(post(client, operator, TRANSITION, payload), 200)["data"]["revision"] == 3
    with engine.connect() as db:
        log = db.scalar(select(m.audit_log.c.details).where(
            m.audit_log.c.action == "project.transition",
            m.audit_log.c.details["to_status"].as_string() == "awaiting_internal_approval"))
        assert log["offer"]["estimate_document_id"] == revised["document_version_id"]


def test_candidate_reply_evidence_auth_and_payload(credentials, approver):
    app = create_app()
    operation = app.openapi()["paths"]["/api/v1/projects/{id}/customer-reply-evidence"]["post"]
    assert operation["operationId"] == "candidateCustomerReplyEvidence"
    assert operation["x-contract-status"] == "candidate"
    body = dict(email_id="EML-EXAMPLE", send_record_id="SEND-EXAMPLE")
    with TestClient(app) as client:
        check(post(client, {}, REGISTER, body), 401, "UNAUTHENTICATED")
        for role in ("AGENT", "READ"):
            check(post(client, headers(credentials, role), REGISTER, body), 403, "FORBIDDEN")
        check(post(client, approver, REGISTER, body), 403, "FORBIDDEN")
        check(post(client, headers(credentials), REGISTER, dict(body, observed_at="2026-12-03")),
              422, "INVALID_INPUT")


@pytest.mark.parametrize(("deposit_required", "settlement"), [
    (True, "close"), (False, None), (True, "revise"),
])
def test_postgres_tcp_contract_concurrency_rollback_and_read_compatibility(database, credentials, approver,
                                                                          monkeypatch, deposit_required, settlement):
    from datetime import date, datetime, timedelta
    from test_fulfillment import exercise_fulfillment, fulfillment_sources
    from test_invoice_workflow import exercise_invoice, seed_invoice_sources
    from test_production_plan import REQUIREMENTS, plan_body, review_body, review_path

    engine, _ = database
    register_approver(engine)
    monkeypatch.setattr(estimate_write, "pricing_date", lambda: date(2026, 12, 2))
    with engine.begin() as db:
        ingest(db)
        deposit = fulfillment_sources(db)
        payment_sources = seed_invoice_sources(db) if settlement else None
    agent, operator, reader = (headers(credentials, role) for role in ("AGENT", "OPERATOR", "READ"))
    with http_client() as client:
        def transition(revision, status, **references):
            return post(client, operator, TRANSITION,
                        dict(expected_revision=revision, to_status=status, reason="Synthetic workflow", **references))

        intake = check(client.patch(f"/api/v1/projects/{PROJECT}/requirements", headers=agent, json=dict(
            expected_revision=1, source_email_id="EML-003", requirements=REQUIREMENTS)), 200)["data"]
        planning = check(transition(intake["revision"], "planning"), 200)["data"]
        plan = check(post(client, agent, f"/projects/{PROJECT}/production-plans",
                          dict(plan_body(), expected_project_revision=planning["revision"])), 201)["data"]
        review = check(post(client, approver, review_path(plan).removeprefix("/api/v1"),
                            dict(review_body(plan), expected_project_revision=planning["revision"])), 201)["data"]
        estimating = check(transition(planning["revision"], "estimating",
                           plan_version_id=plan["plan_version_id"], plan_review_id=review["review_id"]), 200)["data"]
        estimate = check(client.post(B14, json=BODY, headers=agent), 201)["data"]
        check(transition(estimating["revision"], "awaiting_internal_approval"), 409, "REVIEW_REQUIRED")
        validation = validate(client, agent, estimate)
        check(transition(estimating["revision"] - 1, "awaiting_internal_approval"), 409, "STALE_VERSION")
        internal = check(transition(estimating["revision"], "awaiting_internal_approval"), 200)["data"]
        check(transition(internal["revision"], "awaiting_client"), 409, "APPROVAL_REQUIRED")
        pending = check(request(client, agent, estimate, validation), 201)["data"]
        approval = check(decide(client, approver, estimate, pending), 200)["data"]
        check(transition(internal["revision"], "awaiting_client"), 409, "REVIEW_REQUIRED")
        receipt = deliver(client, agent, approver, estimate)
        waiting = check(transition(internal["revision"], "awaiting_client"), 200)["data"]
        assert waiting["status"] == "awaiting_client"
        with engine.connect() as db:
            sent_at = db.scalar(select(m.audit_log.c.occurred_at).where(
                m.audit_log.c.target_id == receipt["send_record_id"],
                m.audit_log.c.action == "email_draft.simulate_send"))
        # Each B05 request reads the clock for both the email and its audit event.
        times = iter(sent_at + timedelta(microseconds=offset) for offset in range(1, 5))

        class OrderedEmailClock(datetime):
            @classmethod
            def now(cls, tz=None):
                return next(times).astimezone(tz)

        with monkeypatch.context() as patch:
            patch.setattr("backend.api.write_service.datetime", OrderedEmailClock)
            unrelated = incoming(client, agent, "Unrelated synthetic message.")
            email = incoming(client, agent, receipt=receipt)
        reply = dict(email_id=email, send_record_id=receipt["send_record_id"])
        check(post(client, agent, REGISTER, reply), 403, "FORBIDDEN")
        check(post(client, operator, REGISTER, dict(reply, email_id="EML-002")), 422, "VALIDATION_FAILED")
        check(post(client, operator, REGISTER, dict(reply, email_id=unrelated)), 422, "VALIDATION_FAILED")
        check(post(client, operator, REGISTER, dict(reply, send_record_id="SEND-UNKNOWN")), 422, "VALIDATION_FAILED")
        def fail_evidence_audit(*args):
            raise RuntimeError("Injected after evidence write")

        with monkeypatch.context() as patch:
            patch.setattr(customer_progress, "audit", fail_evidence_audit)
            check(post(client, operator, REGISTER, reply, "reply-evidence"), 500, "INTERNAL_ERROR")
        with engine.connect() as db:
            assert db.scalar(select(func.count()).select_from(m.source).where(
                m.source.c.provider == customer_service.EVIDENCE_PROVIDER)) == 0
        evidence_result = check(post(client, operator, REGISTER, reply, "reply-evidence"), 201)
        assert check(post(client, operator, REGISTER, reply, "reply-evidence"), 201) == evidence_result
        evidence = evidence_result["data"]["evidence_id"]
        assert check(post(client, operator, REGISTER, reply), 201)["data"] == evidence_result["data"]
        check(post(client, agent, RESPONSE, response_body(estimate, unrelated, evidence)), 422, "VALIDATION_FAILED")
        response = capture(client, agent, estimate, email, evidence)
        payload = confirmation(estimate, approval, response, waiting["revision"])
        if not deposit_required:
            payload["payment_terms"] = dict(TERMS, deposit_due_krw=0, deposit_required_before_start=False)

        def fail_audit(*args):
            raise RuntimeError("Injected after contract and project writes")

        with monkeypatch.context() as patch:
            patch.setattr(customer_service, "audit", fail_audit)
            check(post(client, operator, CONFIRM, payload, "contract-once"), 500, "INTERNAL_ERROR")
        with engine.connect() as db:
            assert db.execute(select(m.contract)).all() == []
            assert db.scalar(select(m.customer_response.c.verified_by)) is None
            assert db.execute(select(m.project.c.status, m.project.c.revision).where(
                m.project.c.id == PROJECT)).one() == ("awaiting_client", waiting["revision"])

        gate = Barrier(3)

        def submit(key):
            gate.wait(timeout=6)
            return post(client, operator, CONFIRM, payload, key)

        with ThreadPoolExecutor(max_workers=3) as pool:
            first, replay, concurrent = list(pool.map(submit, ("contract-once", "contract-once", "different")))
        successes = [check(result, 201) for result in (first, replay, concurrent) if result.status_code == 201]
        assert len(successes) in (1, 2)
        if concurrent.status_code == 201:
            check(first, 409, "STALE_VERSION")
            check(replay, 409, "STALE_VERSION")
            key = "different"
        else:
            assert successes[0] == successes[1]
            check(concurrent, 409, "STALE_VERSION")
            key = "contract-once"
        contract = successes[0]["data"]
        assert contract["total_krw"] == contract["remaining_balance_krw"] == 1936000
        assert contract["deposit_due_krw"] == (500000 if deposit_required else 0)
        assert contract["confirmed_deposit_krw"] == contract["confirmed_paid_krw"] == 0
        check(post(client, operator, CONFIRM, dict(payload, payment_terms=dict(TERMS, deposit_due_krw=1)), key),
              409, "IDEMPOTENCY_CONFLICT")
        check(post(client, operator, CONFIRM, dict(payload, expected_project_revision=waiting["revision"] + 1)),
              409, "DUPLICATE_RESOURCE")
        project = check(client.get(f"/api/v1/projects/{PROJECT}", headers=reader), 200)["data"]
        assert project["status"] == "confirmed" and project["revision"] == waiting["revision"] + 1
        assert project["contract_id"] == contract["contract_id"]
        assert project["contract"]["outstanding_krw"] == 1936000
        summary = check(client.get("/api/v1/dashboard/summary?mode=demo", headers=reader), 200)["data"]
        assert summary["project_counts"]["confirmed"] == 1
        assert summary["confirmed_paid_krw"] == 0 and summary["outstanding_krw"] == 1936000
    with engine.connect() as db:
        assert db.execute(select(m.contract.c.id)).scalar_one() == contract["contract_id"]
        assert db.scalar(select(m.customer_response.c.verified_by)) == "OPERATOR"
        assert db.execute(select(m.payment)).all() == []
        log = db.execute(select(m.audit_log).where(
            m.audit_log.c.action == "client_acceptance.confirm")).mappings().one()
        assert log["actor_id"] == "OPERATOR" and log["target_id"] == contract["contract_id"]
        assert log["request_id"] == successes[0]["meta"]["request_id"]
        assert log["details"]["send_record_id"] == receipt["send_record_id"]
        recorded = db.execute(select(m.audit_log).where(
            m.audit_log.c.action == "customer_reply_evidence.register")).mappings().one()
        assert recorded["target_id"] == evidence and recorded["actor_id"] == "OPERATOR"
    with http_client() as client:
        delivered = exercise_fulfillment(client, operator, agent, reader, contract["contract_id"],
                                         waiting["revision"] + 1, deposit, deposit_required, monkeypatch)
        if settlement:
            exercise_invoice(client, engine, operator, agent, reader, approver, contract["contract_id"],
                             delivered, payment_sources, settlement, monkeypatch)
