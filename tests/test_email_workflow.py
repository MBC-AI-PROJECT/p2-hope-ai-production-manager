"""Candidate contract and PostgreSQL HTTP coverage for B10 and B11."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from socket import socket
from threading import Barrier, Thread
from time import monotonic, sleep

from fastapi.testclient import TestClient
import httpx
import pytest
from sqlalchemy import select
import uvicorn

from backend.api import document_checks, email_service
from backend.db import models as m
from backend.db.hashing import content_hash
from backend.main import create_app
from test_be03_approval_api import (approver, check, decide, draft, post, register_approver,
                                   request, validate, validate_request)
from test_be03_write_api import credentials, database, headers
from test_be05_estimate_api import B14, BODY, POL, b15, estimate_db, revise

REVISION = dict(expected_target_version=1, recipients=["test@example.invalid"],
                subject="Revised subject", body="Synthetic revision")


def email_path(doc):
    return "/email-drafts/" + doc["document_version_id"]


def send(client, auth, doc, approval, key=None, **changes):
    payload = dict(validate_request(doc), approval_id=approval["approval_id"])
    return post(client, auth, email_path(doc) + "/simulate-send", dict(payload, **changes), key)


def approve(client, actor, human, doc):
    pending = check(request(client, actor, doc, validate(client, actor, doc)), 201)["data"]
    return check(decide(client, human, doc, pending), 200)["data"]


def test_candidate_contract_preserves_existing_operations(credentials, approver):
    previous = json.loads((Path(__file__).resolve().parents[1] /
                          "docs/openapi-v0.8-candidate.json").read_text(encoding="utf-8"))
    app = create_app()
    current = app.openapi()
    assert all(current["paths"][path][method] == operation
               for path, methods in previous["paths"].items() for method, operation in methods.items())
    for section, entries in previous["components"].items():
        assert all(current["components"][section][name] == schema for name, schema in entries.items())
    before_customer_api = {op["operationId"] for methods in current["paths"].values()
                           for op in methods.values()
                           if op["operationId"] not in ("B22", "B23", "candidateCustomerReplyEvidence",
                                                         "B24", "B25", "B26", "B27", "B28", "B30", "B33", "B34",
                                                         "B35", "B36", "B37", "B38", "B39")}
    assert len(before_customer_api) == 30
    with TestClient(app) as client:
        for op, suffix, body, bad in (
            ("B10", "versions", REVISION, dict(REVISION, recipients=["real@example.com"])),
            ("B11", "simulate-send", dict(approval_id="APR-1", expected_target_version=1, content_hash="a"*64),
             dict(approval_id="APR-1", expected_target_version=True, content_hash="bad")),
        ):
            spec = current["paths"]["/api/v1/email-drafts/{id}/" + suffix]["post"]
            assert spec["operationId"] == op and spec["x-contract-status"] == "candidate"
            path = "/email-drafts/DOC-1/" + suffix
            check(post(client, {}, path, body), 401, "UNAUTHENTICATED")
            check(post(client, {"Authorization": "Bearer invalid"}, path, body), 401, "UNAUTHENTICATED")
            check(post(client, headers(credentials, "READ"), path, body), 403, "FORBIDDEN")
            check(post(client, approver, path, body), 403, "FORBIDDEN")
            check(post(client, headers(credentials, "AGENT"), path, bad), 422, "INVALID_INPUT")


@pytest.fixture
def loopback(database, approver):
    engine, _ = database
    register_approver(engine)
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
                yield engine, client
        finally:
            server.should_exit = True
            worker.join(timeout=8)
            assert not worker.is_alive()


def test_postgres_loopback_revise_approve_and_simulate(loopback, credentials, approver, monkeypatch):
    engine, client = loopback
    agent = headers(credentials, "AGENT")
    read = headers(credentials, "READ")
    first = draft(client, agent)
    old_approval = approve(client, agent, approver, first)
    path = email_path(first) + "/versions"
    check(post(client, agent, path, dict(REVISION, expected_target_version=2)), 409, "STALE_VERSION")
    reply = check(post(client, agent, path, REVISION, "revision"), 201)
    assert check(post(client, agent, path, REVISION, "revision"), 201) == reply
    second = reply["data"]
    assert second["target_id"] == first["target_id"] and second["target_version"] == 2
    identity = dict(project_id="PRJ-003", target_type="EMAIL", target_id=first["target_id"], target_version=2)
    payload = dict(REVISION, project_id="PRJ-003", related_estimate_document_id=None)
    del payload["expected_target_version"]
    assert second["content_hash"] == content_hash(dict(identity, payload=payload))
    assert second["content_hash"] != first["content_hash"]
    old = check(client.get("/api/v1" + email_path(first), headers=read), 200)["data"]
    new = check(client.get("/api/v1" + email_path(second), headers=read), 200)["data"]
    assert old["approval_status"] == "approved" and old["subject"] != new["subject"]
    assert new["approval_history"] == [] and new["materialization_status"] == "ready"
    check(post(client, agent, path, REVISION), 409, "STALE_VERSION")
    check(send(client, agent, first, old_approval), 409, "STALE_VERSION")
    check(send(client, agent, second, old_approval), 409, "STALE_VERSION")
    check(send(client, agent, second, {"approval_id": "APR-UNKNOWN"}), 409, "APPROVAL_REQUIRED")
    validation = validate(client, agent, second)
    pending = check(request(client, agent, second, validation), 201)["data"]
    check(send(client, agent, second, pending), 409, "APPROVAL_REQUIRED")
    check(decide(client, approver, second, pending, "rejected"), 200)
    check(send(client, agent, second, pending), 409, "APPROVAL_REQUIRED")
    approval = approve(client, agent, approver, second)
    check(send(client, agent, second, approval, content_hash="b"*64), 409, "STALE_VERSION")
    check(send(client, agent, second, approval, expected_target_version=1), 409, "STALE_VERSION")
    with engine.begin() as db:
        db.execute(m.principal.update().where(m.principal.c.id == "APPROVER").values(active=False))
    check(send(client, agent, second, approval), 409, "APPROVAL_REQUIRED")
    with engine.begin() as db:
        db.execute(m.principal.update().where(m.principal.c.id == "APPROVER").values(active=True))

    gate = Barrier(3)

    def worker(key):
        gate.wait(timeout=5)
        return check(send(client, agent, second, approval, key), 201)

    with ThreadPoolExecutor(max_workers=3) as pool:
        sent, replay, other_key = list(pool.map(worker, ("same", "same", "different")))
    assert sent == replay and sent["data"] == other_key["data"]
    assert sent["data"]["status"] == "simulated_sent" and sent["data"]["mode"] == "demo"
    check(send(client, agent, second, approval, "same", content_hash="b"*64), 409, "IDEMPOTENCY_CONFLICT")
    with monkeypatch.context() as patch:
        patch.setattr(document_checks, "document_errors", lambda *_: [{"code": "synthetic_failed_rule"}])
        assert validate(client, agent, second)["result"] == "failed"
    assert check(send(client, agent, second, approval, "same"), 201) == sent
    check(send(client, agent, second, approval), 422, "VALIDATION_FAILED")

    with engine.connect() as db:
        saved = db.execute(select(m.send_record)).mappings().one()
        assert saved["id"] == sent["data"]["send_record_id"] and saved["mode"] == "simulated"
        assert saved["email_document_id"] == second["document_version_id"]
        audit_rows = db.execute(select(m.audit_log).where(
            m.audit_log.c.action.in_(("email_draft.revise", "email_draft.simulate_send")))).mappings().all()
        assert len(audit_rows) == 2 and all(row["actor_id"] == "AGENT" for row in audit_rows)
        logs = {row["action"]: row for row in audit_rows}
        assert logs["email_draft.revise"]["request_id"] == reply["meta"]["request_id"]
        assert logs["email_draft.simulate_send"]["request_id"] in {
            sent["meta"]["request_id"], other_key["meta"]["request_id"]}
        assert logs["email_draft.simulate_send"]["details"]["approval_id"] == approval["approval_id"]
        project = db.execute(select(m.project).where(m.project.c.id == "PRJ-003")).mappings().one()
        assert (project["status"], project["revision"]) == ("inquiry", 1)
    third = check(post(client, agent, email_path(second) + "/versions",
                       dict(REVISION, expected_target_version=2)), 201)["data"]
    assert third["target_version"] == 3
    assert check(send(client, agent, second, approval, "same"), 201) == sent
    check(send(client, agent, second, approval), 409, "STALE_VERSION")
    with engine.connect() as db:
        assert db.execute(select(m.send_record)).mappings().one() == saved


def test_postgres_estimate_is_not_email_approval_and_must_stay_current(estimate_db, credentials, approver):
    engine, client = estimate_db
    register_approver(engine)
    agent = headers(credentials, "AGENT")
    estimate = check(client.post(B14, json=BODY, headers=agent), 201)["data"]
    quote_approval = approve(client, agent, approver, estimate)
    other = draft(client, agent, project="PRJ-002")
    related = dict(REVISION, related_estimate_document_id=estimate["document_version_id"])
    check(post(client, agent, email_path(other) + "/versions", related), 422, "VALIDATION_FAILED")
    first = draft(client, agent)
    email = check(post(client, agent, email_path(first) + "/versions", related), 201)["data"]
    check(send(client, agent, email, quote_approval), 409, "APPROVAL_REQUIRED")
    approval = approve(client, agent, approver, email)
    with engine.begin() as db:
        original = db.scalar(select(m.chunk.c.text).where(m.chunk.c.id == POL))
        db.execute(m.chunk.update().where(m.chunk.c.id == POL).values(text="Changed synthetic evidence"))
    blocked = check(send(client, agent, email, approval), 422, "VALIDATION_FAILED")
    assert blocked["error"]["details"]["reason"] == "estimate_evidence_unverified"
    with engine.begin() as db:
        db.execute(m.chunk.update().where(m.chunk.c.id == POL).values(text=original))
    check(client.post(b15(estimate["document_version_id"]), json=revise(), headers=agent), 201)
    blocked = check(send(client, agent, email, approval), 422, "VALIDATION_FAILED")
    assert blocked["error"]["details"]["reason"] == "related_estimate_unavailable"
    with engine.connect() as db:
        assert db.execute(select(m.send_record)).all() == []


def test_postgres_email_write_failure_rolls_back(database, credentials, approver, monkeypatch):
    engine, client = database
    register_approver(engine)
    actor = headers(credentials)
    first = draft(client, actor)
    path = email_path(first) + "/versions"

    def fail_audit(*args):
        raise RuntimeError("Synthetic failure after insert")

    with monkeypatch.context() as patch:
        patch.setattr(email_service, "audit", fail_audit)
        check(post(client, actor, path, REVISION, "retry-revision"), 500, "INTERNAL_ERROR")
    with engine.connect() as db:
        assert db.execute(select(m.document_version.c.id)).scalars().all() == [first["document_version_id"]]
    latest = check(post(client, actor, path, REVISION, "retry-revision"), 201)["data"]
    approval = approve(client, actor, approver, latest)
    with monkeypatch.context() as patch:
        patch.setattr(email_service, "audit", fail_audit)
        check(send(client, actor, latest, approval, "retry-send"), 500, "INTERNAL_ERROR")
    with engine.connect() as db:
        assert db.execute(select(m.send_record)).all() == []
    check(send(client, actor, latest, approval, "retry-send"), 201)
