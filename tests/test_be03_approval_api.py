"""B18-B20 authorization, immutable target checks and isolated PostgreSQL scenarios."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier
import secrets

from fastapi import Request
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import func, select

from backend.api import approval_service, document_checks, estimate_write, write_routes
from backend.api.core import ApiError, Config
from backend.api.run_schemas import safe_metadata
from backend.db import models as m
from backend.db.hashing import content_hash
from backend.main import create_app
from test_be02_postgresql import add, document, ready
from test_be03_write_api import credentials, database, headers
from test_be05_estimate_api import B14, BODY, POL, b15, estimate_db, revise

BASE = "/api/v1"
HASH = "a"*64


@pytest.fixture
def approver(monkeypatch):
    token = secrets.token_urlsafe(32)
    monkeypatch.setenv("P2_DEMO_APPROVER_TOKEN", token)
    monkeypatch.setenv("P2_DEMO_APPROVER_PRINCIPAL_ID", "APPROVER")
    return {"Authorization": "Bearer " + token}


def check(response, status, code=None):
    assert response.status_code == status, response.json()
    if code:
        assert response.json()["error"]["code"] == code
    return response.json()


def post(client, auth, path, payload, key=None):
    return client.post(BASE + path, json=payload, headers={**auth, "Idempotency-Key": key or secrets.token_hex(10)})


def validate_request(doc):
    return dict(expected_target_version=doc["target_version"], content_hash=doc["content_hash"])


def validate(client, auth, doc):
    return check(post(client, auth, f"/documents/{doc['document_version_id']}/validations",
                      validate_request(doc)), 200)["data"]


def request(client, auth, doc, validation, key=None):
    return post(client, auth, "/approvals", dict(document_version_id=doc["document_version_id"],
                validation_id=validation["validation_id"]), key)


def decide(client, auth, doc, approval, decision="approved", key=None):
    return post(client, auth, f"/approvals/{approval['approval_id']}/decision",
                dict(validate_request(doc), decision=decision, comment="Synthetic review"), key)


def draft(client, auth, project="PRJ-003", related=None):
    return check(post(client, auth, "/email-drafts", dict(project_id=project, recipients=["test@example.invalid"],
        subject="Synthetic subject", body="Synthetic body", related_estimate_document_id=related)), 201)["data"]


def test_role_matrix_and_collisions(credentials, approver, monkeypatch):
    seen = []

    def observe(request, actor, *args):
        seen.append(actor[2])
        raise ApiError(503)

    monkeypatch.setattr("backend.api.write_service.run_write", observe)
    with TestClient(create_app()) as client:
        app_routes = client.get("/openapi.json").json()["paths"]
        for path, operation in (("/documents/{id}/validations", "B18"), ("/approvals", "B19"),
                                ("/approvals/{id}/decision", "B20")):
            assert app_routes[BASE + path]["post"]["operationId"] == operation
        decision = dict(decision="approved", expected_target_version=1, content_hash=HASH, comment="test")
        for role in ("OPERATOR", "AGENT", "READ"):
            check(post(client, headers(credentials, role), "/approvals/AP-1/decision", decision), 403, "FORBIDDEN")
        check(post(client, {}, "/approvals/AP-1/decision", decision), 401, "UNAUTHENTICATED")
        check(post(client, approver, "/approvals/AP-1/decision", decision), 503)
        check(post(client, approver, "/documents/DOC-1/validations",
                   dict(expected_target_version=1, content_hash=HASH)), 503)
        check(post(client, approver, "/approvals", dict(document_version_id="DOC-1", validation_id="VAL-1")),
              403, "FORBIDDEN")
        check(post(client, approver, "/projects", dict(title="Test", client_id="CLI-001", requirements={})),
              403, "FORBIDDEN")
        check(post(client, approver, "/projects/PRJ-003/transitions",
                   dict(expected_revision=1, to_status="planning", reason="Test")), 403, "FORBIDDEN")
        monkeypatch.setenv("P2_DEMO_AGENT_TOKEN", approver["Authorization"].split(" ", 1)[1])
        check(post(client, approver, "/approvals/AP-1/decision", decision), 403, "FORBIDDEN")
    assert seen == ["approver", "approver"]
    monkeypatch.setenv("P2_DEMO_APPROVER_TOKEN", credentials["READ"].split(" ", 1)[1])
    with TestClient(create_app()) as client:
        check(post(client, headers(credentials, "READ"), "/approvals/AP-1/decision", decision), 403, "FORBIDDEN")
        check(client.get(BASE + "/projects", headers=headers(credentials, "READ")), 403, "FORBIDDEN")


@pytest.mark.parametrize(("kind", "reason"), [
    ("INVOICE", "invoice_document_binding_missing"), ("AUTOMATION_ACTION", "unsupported_document_type"),
])
def test_missing_binding_or_unsupported_type_fails(kind, reason):
    assert document_checks.document_errors(None, {"target_type": kind}) == [{"code": reason}]


def test_email_original_canonical_payload():
    identity = dict(project_id="PRJ-003", target_type="EMAIL", target_id="EMAIL-1", target_version=1)
    payload = dict(recipients=["test@example.invalid"], subject="Synthetic subject",
                   body="Synthetic text", related_estimate_document_id=None)
    stored = dict(payload, recipients_json=payload["recipients"])

    class Result:
        def execute(self, query):
            return self
        def mappings(self):
            return self
        def one_or_none(self):
            return stored

    row = dict(identity, id="DOC-EMAIL", content_hash=content_hash(dict(identity, payload=dict(payload, project_id="PRJ-003"))))
    assert document_checks.email_issue(Result(), row) is None
    stored["body"] = "Changed"
    assert document_checks.email_issue(Result(), row) == "email_content_hash_mismatch"


def register_approver(engine, *, active=True, role="approver", principal="APPROVER"):
    with engine.begin() as db:
        add(db, m.principal, id=principal, kind="human", role=role, active=active)


def test_development_defaults_to_supabase(monkeypatch):
    monkeypatch.delenv("APP_MODE", raising=False)
    monkeypatch.delenv("P2_DB_TARGET")
    config = Config.from_environment()
    assert (config.mode, config.database_target, config.valid) == ("development", "supabase", False)
    monkeypatch.setenv("DATABASE_URL", "configured-for-test")
    assert Config.from_environment().valid
    monkeypatch.setenv("APP_MODE", "demo")
    assert Config.from_environment().database_url is None


def test_postgres_development_estimate_and_approval(estimate_db, credentials, monkeypatch):
    engine, _ = estimate_db
    register_approver(engine, principal="DEV-APPROVER")
    monkeypatch.setenv("APP_MODE", "development")
    auth = {}
    for role in ("READ", "AGENT", "OPERATOR", "APPROVER"):
        token = secrets.token_hex(24)
        monkeypatch.setenv(f"P2_{role}_TOKEN", token)
        auth[role] = {"Authorization": f"Bearer {token}"}
        with pytest.raises(ValueError, match="Sensitive"):
            safe_metadata(token)

    with TestClient(create_app()) as client:
        check(client.get(BASE + "/health"), 200)
        check(client.get(BASE + "/projects", headers=auth["READ"]), 200)
        check(client.get(BASE + "/projects", headers=headers(credentials, "READ")), 401)
        # A new token alone cannot inherit a principal from the legacy namespace.
        check(post(client, auth["AGENT"], B14.removeprefix(BASE), BODY), 403)
        monkeypatch.setenv("P2_AGENT_PRINCIPAL_ID", "AGENT")
        monkeypatch.setenv("P2_OPERATOR_PRINCIPAL_ID", "OPERATOR")
        monkeypatch.setenv("P2_APPROVER_PRINCIPAL_ID", "DEV-APPROVER")
        check(post(client, headers(credentials, "AGENT"), B14.removeprefix(BASE), BODY), 401)
        doc = check(post(client, auth["AGENT"], B14.removeprefix(BASE), BODY), 201)["data"]
        assert doc["total_krw"] == 1936000
        check(client.get(BASE + "/estimates/" + doc["document_version_id"], headers=auth["READ"]), 200)
        result = validate(client, auth["OPERATOR"], doc)
        assert result["result"] == "passed"
        pending = check(request(client, auth["AGENT"], doc, result), 201)["data"]
        check(decide(client, auth["AGENT"], doc, pending), 403)
        approved = check(decide(client, auth["APPROVER"], doc, pending), 200)["data"]
        assert approved["approved_by"] == "DEV-APPROVER"


def test_postgres_email_approval_replay_and_binding(database, credentials, approver):
    engine, client = database
    register_approver(engine)
    agent = headers(credentials, "AGENT")
    doc, other = draft(client, agent), draft(client, agent)
    path = f"/documents/{doc['document_version_id']}/validations"
    check(post(client, agent, path, dict(validate_request(doc), content_hash=HASH)), 409, "STALE_VERSION")
    result = validate(client, approver, doc)
    assert result["result"] == "passed" and result["errors"] == []
    check(request(client, agent, other, result), 422, "VALIDATION_FAILED")
    pending = check(request(client, agent, doc, result, "request"), 201)["data"]
    assert check(request(client, agent, doc, result, "request"), 201)["data"] == pending
    check(request(client, agent, doc, result), 409, "DUPLICATE_RESOURCE")
    check(post(client, agent, "/approvals", dict(document_version_id=other["document_version_id"],
        validation_id=result["validation_id"]), "request"), 409, "IDEMPOTENCY_CONFLICT")
    check(decide(client, agent, doc, pending), 403, "FORBIDDEN")
    done = check(decide(client, approver, doc, pending, key="decide"), 200)
    assert check(decide(client, approver, doc, pending, key="decide"), 200) == done
    assert done["data"]["approved_by"] == done["data"]["decided_by"] == "APPROVER"
    check(decide(client, approver, doc, pending), 409, "INVALID_TRANSITION")
    check(request(client, agent, doc, result), 409, "DUPLICATE_RESOURCE")
    with engine.connect() as db:
        status = db.scalar(select(m.document_version.c.status).where(m.document_version.c.id == doc["document_version_id"]))
        assert status == "draft"
        assert db.scalar(select(m.project.c.status).where(m.project.c.id == "PRJ-003")) == "inquiry"
        assert db.scalar(select(func.count()).select_from(m.audit_log)
                         .where(m.audit_log.c.action == "approval.decide")) == 1
    check(client.get(BASE+"/approvals", headers=headers(credentials, "READ")), 200)


def test_postgres_failed_validation_and_safe_rejection(estimate_db, credentials, approver, monkeypatch):
    engine, client = estimate_db
    register_approver(engine)
    actor = headers(credentials, "OPERATOR")
    doc = check(client.post(B14, json=BODY, headers=headers(credentials)), 201)["data"]
    passed = validate(client, actor, doc)
    assert passed["result"] == "passed"
    pending = check(request(client, actor, doc, passed), 201)["data"]
    with monkeypatch.context() as patch:
        patch.setattr(estimate_write, "pricing_date", lambda: date(2027, 1, 1))
        expired = validate(client, actor, doc)
        assert expired["errors"] == [{"code":"pricing_policy_expired"}]
    with engine.begin() as db:
        db.execute(m.chunk.update().where(m.chunk.c.id == POL).values(text="tampered"))
    # The current failed result blocks before verification, and rejection stays available.
    check(decide(client, approver, doc, pending), 422, "VALIDATION_FAILED")
    damaged = validate(client, actor, doc)
    assert damaged["result"] == "failed" and damaged["errors"] == [{"code":"estimate_evidence_unverified"}]
    rejected = check(decide(client, approver, doc, pending, "rejected"), 200)["data"]
    assert rejected["approval_status"] == "rejected" and rejected["approved_by"] is None and rejected["approved_at"] is None
    assert rejected["decided_by"] == "APPROVER"
    check(request(client, actor, doc, passed), 422, "VALIDATION_FAILED")
    with engine.connect() as db:
        assert db.scalar(select(m.validation.c.result).where(m.validation.c.id == damaged["validation_id"])) == "failed"
        assert db.scalar(select(m.estimate.c.total_krw).where(m.estimate.c.document_version_id == doc["document_version_id"])) == 1936000


def test_postgres_unverified_legacy_and_unsupported(database, credentials):
    from test_be02_postgresql import quote, item

    engine, client = database
    auth = headers(credentials, "AGENT")
    with engine.begin() as db:
        document(db, "AUTO-CHECK", "AUTOMATION_ACTION")
        add(db, m.automation_action, document_version_id="AUTO-CHECK", target_type="AUTOMATION_ACTION",
            provider="fixture", scope_json={}, payload_json={})
        ready(db, "AUTO-CHECK")
        quote(db, "LEGACY-QUOTE")
        item(db, "LEGACY-QUOTE", "LEGACY-1", "RATE-P-03", 600000)
        item(db, "LEGACY-QUOTE", "LEGACY-2", "RATE-E-01", 200000)
        ready(db, "LEGACY-QUOTE")
        documents = db.execute(select(m.document_version).where(m.document_version.c.id.in_(["AUTO-CHECK",
                              "LEGACY-QUOTE"]))).mappings().all()
    for row in documents:
        doc = dict(row, document_version_id=row["id"])
        failed = validate(client, auth, doc)
        assert failed["errors"][0]["code"] in {"unsupported_document_type", "estimate_snapshot_missing"}
        check(request(client, auth, doc, failed), 422, "VALIDATION_FAILED")


def test_postgres_revision_invalidates_old_approval_and_email_requires_approval(estimate_db, credentials, approver):
    engine, client = estimate_db
    register_approver(engine)
    auth = headers(credentials)
    first = check(client.post(B14, json=BODY, headers=headers(credentials)), 201)["data"]
    email = draft(client, auth, related=first["document_version_id"])
    assert validate(client, auth, email)["errors"] == [{"code":"related_estimate_approval_required"}]
    pending = check(request(client, auth, first, validate(client, auth, first)), 201)["data"]
    revised = check(client.post(b15(first["document_version_id"]), json=revise(), headers=headers(credentials)), 201)["data"]
    check(decide(client, approver, first, pending), 409, "STALE_VERSION")
    assert validate(client, auth, email)["errors"] == [{"code":"related_estimate_unavailable"}]
    pending_new = check(request(client, auth, revised, validate(client, auth, revised)), 201)["data"]
    check(decide(client, approver, revised, pending_new), 200)
    new_email = draft(client, auth, related=revised["document_version_id"])
    assert validate(client, auth, new_email)["result"] == "passed"


def test_postgres_principal_inactive_mismatch_and_audit_rollback(database, credentials, approver, monkeypatch):
    engine, client = database
    register_approver(engine, active=False)
    auth = headers(credentials)
    doc = draft(client, auth)
    pending = check(request(client, auth, doc, validate(client, auth, doc)), 201)["data"]
    check(decide(client, approver, doc, pending), 403, "FORBIDDEN")
    with engine.begin() as db:
        db.execute(m.principal.update().where(m.principal.c.id=="APPROVER").values(active=True, role="operator"))
    check(decide(client, approver, doc, pending), 403, "FORBIDDEN")
    with engine.begin() as db:
        db.execute(m.principal.update().where(m.principal.c.id=="APPROVER").values(role="approver"))

    def fail_audit(*args):
        raise RuntimeError("Synthetic permission log failure")

    with monkeypatch.context() as patch:
        patch.setattr(approval_service, "audit", fail_audit)
        check(decide(client, approver, doc, pending, key="rollback"), 500, "INTERNAL_ERROR")
    with engine.connect() as db:
        assert db.scalar(select(m.approval.c.approval_status).where(
            m.approval.c.id == pending["approval_id"])) == "pending"
        assert db.scalar(select(func.count()).select_from(m.idempotency_record)
                         .where(m.idempotency_record.c.key=="rollback")) == 0
    check(decide(client, approver, doc, pending, key="rollback"), 200)


def test_postgres_concurrent_approvers(database, credentials, approver):
    engine, client = database
    register_approver(engine)
    register_approver(engine, principal="SECOND")
    auth = headers(credentials)
    doc = draft(client, auth)
    pending = check(request(client, auth, doc, validate(client, auth, doc)), 201)["data"]
    second_token = secrets.token_urlsafe(32)

    def second_binding(request: Request):
        principal = "SECOND" if request.headers.get("Authorization") == "Bearer " + second_token else "APPROVER"
        return principal, "human", "approver"

    client.app.dependency_overrides[write_routes.authenticate] = second_binding
    gate = Barrier(2)

    def worker(pair):
        credentials_for_request, action = pair
        gate.wait(timeout=5)
        return decide(client, credentials_for_request, doc, pending, action)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(worker, [(approver, "approved"), ({"Authorization": "Bearer " + second_token}, "rejected")]))
    assert sorted(row.status_code for row in results) == [200, 409]
    check(next(row for row in results if row.status_code == 409), 409, "INVALID_TRANSITION")
    with engine.connect() as db:
        assert db.scalar(select(func.count()).select_from(m.audit_log)
                         .where(m.audit_log.c.action=="approval.decide")) == 1


@pytest.mark.parametrize("estimate_db", ["short-rate"], indirect=True)
def test_postgres_expired_rate_and_direct_recheck(estimate_db, credentials, approver, monkeypatch):
    engine, client = estimate_db
    register_approver(engine)
    auth = headers(credentials)
    data = dict(BODY, items=[{"rate_id":"RATE-TODAY","rate_version":1,"quantity":1,"days":1}])
    doc = check(client.post(B14,json=data,headers=headers(credentials)), 201)["data"]
    pending = check(request(client, auth, doc, validate(client, auth, doc)), 201)["data"]
    with monkeypatch.context() as patch:
        patch.setattr(estimate_write, "pricing_date", lambda: date(2026,12,3))
        blocked = check(decide(client, approver, doc, pending), 422, "VALIDATION_FAILED")
        assert blocked["error"]["details"]["reason"] == "estimate_rate_unavailable"
    with engine.begin() as db:
        db.execute(m.chunk.update().where(m.chunk.c.id == POL).values(text="tampered"))
    blocked = check(decide(client, approver, doc, pending), 422, "VALIDATION_FAILED")
    assert blocked["error"]["details"]["reason"] == "estimate_evidence_unverified"


def test_postgres_revision_and_approval_serialize(estimate_db, credentials, approver):
    engine, client = estimate_db
    register_approver(engine)
    auth = headers(credentials)
    doc = check(client.post(B14,json=BODY,headers=headers(credentials)),201)["data"]
    pending = check(request(client,auth,doc,validate(client,auth,doc)),201)["data"]
    gate = Barrier(2)

    def revision():
        gate.wait(timeout=5)
        return client.post(b15(doc["document_version_id"]), json=revise(), headers=headers(credentials))

    def decision():
        gate.wait(timeout=5)
        return decide(client, approver, doc, pending)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = pool.submit(revision), pool.submit(decision)
        revised, decided = check(first.result(), 201)["data"], second.result()
    assert decided.status_code in (200, 409)
    if decided.status_code == 409:
        check(decided, 409, "STALE_VERSION")
    with engine.connect() as db:
        assert db.scalar(select(func.count()).select_from(m.approval).where(
            m.approval.c.document_version_id == revised["document_version_id"])) == 0
        audits = db.execute(select(m.audit_log.c.action).where(m.audit_log.c.action.in_(
            ("estimate.revise", "approval.decide"))).order_by(m.audit_log.c.occurred_at)).scalars().all()
        assert audits == (["approval.decide", "estimate.revise"] if decided.status_code == 200 else ["estimate.revise"])
