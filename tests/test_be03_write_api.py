"""Local contract checks and isolated PostgreSQL write integration scenarios."""
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
import os
from pathlib import Path
import secrets
from threading import Barrier
from uuid import uuid4

from alembic.migration import MigrationContext
from alembic.operations import Operations
from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb
import pytest
from sqlalchemy import event, func, select
from sqlalchemy.exc import IntegrityError, OperationalError

from backend.api import write_service
from backend.db import models as m
from backend.db.connection import TEST, engine_for, verify_target
from backend.db.hashing import content_hash
from backend.db.seed import seed
from backend.main import create_app

BASE = "/api/v1"
PROJECT = {"title": "Synthetic project", "client_id": "CLI-001", "requirements": {"budget_krw": 0}}
EMAIL = {"sender": "fixture@example.invalid", "subject": "Synthetic inquiry",
         "body": "Fixture", "source_message_id": "WRITE-TEST"}
DRAFT = {"project_id": "PRJ-001", "recipients": ["fixture@example.invalid"],
         "subject": "Synthetic draft", "body": "Fixture", "related_estimate_document_id": None}


@pytest.fixture
def credentials(monkeypatch):
    monkeypatch.setenv("APP_MODE", "demo")
    monkeypatch.setenv("P2_API_DATABASE", TEST)
    tokens = {}
    for kind in ("READ", "OPERATOR", "AGENT"):
        token = secrets.token_urlsafe(24)
        monkeypatch.setenv(f"P2_DEMO_{kind}_TOKEN", token)
        if kind != "READ":
            monkeypatch.setenv(f"P2_DEMO_{kind}_PRINCIPAL_ID", kind)
        tokens[kind] = f"Bearer {token}"
    return tokens


def headers(credentials, kind="OPERATOR", key=None):
    return {"Authorization": credentials[kind], "Idempotency-Key": key or uuid4().hex}


def assert_error(response, status, code):
    assert response.status_code == status, response.text
    assert response.json()["error"]["code"] == code
    assert response.json()["request_id"].startswith("req_")


def test_openapi_write_contract():
    app = create_app()
    paths = app.openapi()["paths"]
    for method, path, operation, status in (
        ("post", "/projects", "B02", "201"), ("post", "/emails", "B05", "201"),
        ("patch", "/projects/{id}/requirements", "B07", "200"), ("post", "/email-drafts", "B08", "201"),
    ):
        spec = paths[BASE + path][method]
        assert spec["operationId"] == operation
        assert spec["security"] == [{"DemoWriteToken": []}]
        assert any(p["name"] == "Idempotency-Key" and p["required"] for p in spec["parameters"])
        assert {status, "401", "403", "404", "409", "422", "500", "503"} <= set(spec["responses"])


def test_auth_validation_and_read_compatibility(credentials):
    with TestClient(create_app()) as client:
        path = BASE + "/projects"
        assert_error(client.post(path, json=PROJECT), 401, "UNAUTHENTICATED")
        assert_error(client.post(path, json=PROJECT, headers={"Authorization": "Bearer invalid"}),
                     401, "UNAUTHENTICATED")
        assert_error(client.post(path, json=PROJECT, headers=headers(credentials, "READ")), 403, "FORBIDDEN")
        for method, route, body, request_headers in (
            ("POST", "/projects", PROJECT, {"Authorization": credentials["OPERATOR"]}),
            ("POST", "/projects", {**PROJECT, "title": "   "}, headers(credentials)),
            ("POST", "/projects", {**PROJECT, "actor_id": "FAKE"}, headers(credentials)),
            ("POST", "/emails", EMAIL, headers(credentials)),
            ("POST", "/emails", {**EMAIL, "sender": "fixture@example.com", "client_id": "CLI-001"},
             headers(credentials)),
            ("POST", "/email-drafts", {**DRAFT, "recipients": []}, headers(credentials)),
            ("PATCH", "/projects/PRJ-001/requirements",
             {"expected_revision": True, "requirements": {}, "source_email_id": "EML-001"}, headers(credentials)),
        ):
            assert_error(client.request(method, BASE + route, json=body, headers=request_headers),
                         422, "INVALID_INPUT")
        assert_error(client.get(path + "?limit=0", headers=headers(credentials, "READ")),
                     422, "VALIDATION_ERROR")


def test_hash_uses_canonical_request_and_server_actor(credentials, monkeypatch):
    seen = []

    def fake_write(request, actor, key, digest, status, operation, payload):
        seen.append((actor, key, digest))
        return {"data": {"project_id": "PRJ-TEST", "status": "inquiry", "revision": 1},
                "meta": {"request_id": request.state.request_id, "schema_version": "1.1"}}

    monkeypatch.setattr(write_service, "run_write", fake_write)
    with TestClient(create_app()) as client:
        for body in (PROJECT, dict(reversed(tuple(PROJECT.items())))):
            response = client.post(BASE + "/projects", json=body, headers=headers(credentials, "AGENT", "same"))
            assert response.status_code == 201
    assert seen == [(("AGENT", "agent", "agent"), "same", content_hash(PROJECT))] * 2


def test_duplicate_json_keys_rejected(credentials, monkeypatch):
    def must_not_write(*args, **kwargs):
        pytest.fail("Duplicate JSON must not reach the write service")

    monkeypatch.setattr(write_service, "run_write", must_not_write)
    raw_bodies = (
        '{"title":"First","title":"Second","client_id":"CLI-001","requirements":{}}',
        '{"title":"Synthetic","client_id":"CLI-001","requirements":{"budget_krw":1,"budget_krw":2}}',
    )
    with TestClient(create_app()) as client:
        for raw in raw_bodies:
            response = client.post(BASE + "/projects", content=raw,
                                   headers={**headers(credentials), "Content-Type": "application/json"})
            assert_error(response, 422, "INVALID_INPUT")


def test_database_errors_hide_secrets(credentials, monkeypatch):
    class Unavailable:
        def begin(self):
            raise OperationalError("private SQL", {}, RuntimeError("PRIVATE_TEST_MARKER"))

        def dispose(self):
            pass

    monkeypatch.setattr("backend.main.engine_for", lambda *args, **kwargs: Unavailable())
    with TestClient(create_app()) as client:
        response = client.post(BASE + "/projects", json=PROJECT, headers=headers(credentials))
        assert_error(response, 503, "SERVICE_UNAVAILABLE")
        assert "PRIVATE_TEST_MARKER" not in response.text and "private SQL" not in response.text


@pytest.fixture
def database(credentials, monkeypatch):
    if os.getenv("P2_RUN_DB_TESTS") != "1" or not os.getenv("P2_DB_PASSWORD"):
        pytest.skip("Dedicated PostgreSQL tests require P2_RUN_DB_TESTS=1 and local credentials")
    engine = engine_for(TEST, prompt=False)
    schema = "be03_write_" + uuid4().hex
    with engine.begin() as connection:
        verify_target(connection, TEST)
        connection.exec_driver_sql(f"CREATE SCHEMA {schema}")
    engine.dispose()

    @event.listens_for(engine, "connect")
    def isolate(connection, record):
        connection.autocommit = True
        try:
            connection.execute(f"SET search_path TO {schema}")
        finally:
            connection.autocommit = False

    try:
        with engine.begin() as db:
            verify_target(db, TEST)
            directory = Path(__file__).resolve().parents[1] / "backend/migrations/versions"
            migration = import_module("backend.migrations.versions.0002_project_title")
            for name in ("0001_tables.sql", "0001_guards.sql"):
                db.exec_driver_sql((directory / name).read_text(encoding="utf-8"),
                                   execution_options={"no_parameters": True})
            db.execute(m.client.insert().values(id="LEGACY", display_name="Synthetic", synthetic=True))
            for key, value in (("LEGACY-TITLE", " Legacy "), ("LEGACY-FALLBACK", " "),
                               ("LEGACY-NONSTRING", 42)):
                db.exec_driver_sql(
                    "INSERT INTO project(id,client_id,project_family_id,status,revision,requirements_json,synthetic) "
                    "VALUES (%s,'LEGACY',%s,'inquiry',1,%s,false)",
                    (key, key, Jsonb({"video_type": value})))
            with Operations.context(MigrationContext.configure(db)):
                migration.upgrade()
                import_module("backend.migrations.versions.0003_production_plan").upgrade()
            assert dict(db.execute(select(m.project.c.id, m.project.c.title)).all()) == {
                "LEGACY-TITLE": "Legacy", "LEGACY-FALLBACK": "LEGACY-FALLBACK",
                "LEGACY-NONSTRING": "LEGACY-NONSTRING"}
            with pytest.raises(IntegrityError):
                with db.begin_nested():
                    db.execute(m.project.update().where(m.project.c.id == "LEGACY-TITLE").values(title=" "))
            seed(db)
            db.execute(m.principal.insert(), [
                {"id": "OPERATOR", "kind": "human", "role": "operator", "active": True},
                {"id": "AGENT", "kind": "agent", "role": "agent", "active": True},
            ])
        monkeypatch.setattr("backend.main.engine_for", lambda *args, **kwargs: engine)
        with TestClient(create_app()) as client:
            yield engine, client
    finally:
        with engine.begin() as db:
            verify_target(db, TEST)
            db.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
        engine.dispose()


def test_postgres_create_replay_duplicate_and_audit(database, credentials):
    engine, client = database
    fixed = headers(credentials, key="project-once")
    url = BASE + "/projects"
    first = client.post(url, json=PROJECT, headers=fixed)
    assert first.status_code == 201
    key = first.json()["data"]["project_id"]
    assert client.post(url, json=PROJECT, headers=fixed).json() == first.json()
    assert_error(client.post(url, json={**PROJECT, "title": "Different"}, headers=fixed), 409,
                 "IDEMPOTENCY_CONFLICT")
    assert_error(client.post(url, json={**PROJECT, "client_id": "MISSING"}, headers=headers(credentials)),
                 404, "NOT_FOUND")
    assert client.get(url+"/"+key, headers=headers(credentials, "READ")).json()["data"]["title"] == PROJECT["title"]

    result = client.post(BASE+"/emails", json={**EMAIL, "client_id": "CLI-001"}, headers=headers(credentials, "AGENT"))
    assert result.status_code == 201
    created = result.json()["data"]
    assert client.get(url+"/"+created["project_id"], headers=headers(credentials, "READ")).json()["data"]["title"] == EMAIL["subject"]
    assert_error(client.post(BASE+"/emails", json={**EMAIL, "client_id": "CLI-001"}, headers=headers(credentials)),
                 409, "DUPLICATE_RESOURCE")
    existing = client.post(BASE+"/emails", json={**EMAIL, "project_id": key, "source_message_id": "WRITE-EXISTING"},
                           headers=headers(credentials))
    assert existing.status_code == 201 and existing.json()["data"]["project_id"] == key

    with engine.begin() as db:
        audit = db.execute(select(m.audit_log).where(m.audit_log.c.target_id == created["email_id"])).mappings().one()
        assert audit["actor_id"] == "AGENT" and audit["request_id"] == result.json()["meta"]["request_id"]
        count = db.scalar(select(func.count()).select_from(m.project).where(m.project.c.synthetic.is_(True)))
        assert count == 12
        db.execute(m.principal.update().where(m.principal.c.id == "OPERATOR").values(active=False))
    assert_error(client.post(url, json=PROJECT, headers=fixed), 403, "FORBIDDEN")
    with engine.begin() as db:
        db.execute(m.principal.update().where(m.principal.c.id == "OPERATOR").values(active=True, role="viewer"))
    assert_error(client.post(url, json=PROJECT, headers=fixed), 403, "FORBIDDEN")


def test_postgres_requirements_and_draft(database, credentials):
    engine, client = database
    route = BASE + "/projects/PRJ-001/requirements"
    payload = {"expected_revision": 1, "requirements": {"budget_krw": None}, "source_email_id": "EML-001"}
    assert_error(client.patch(route, json={**payload, "source_email_id": "EML-002"},
                              headers=headers(credentials)), 422, "VALIDATION_FAILED")
    response = client.patch(route, json=payload, headers=headers(credentials, "AGENT"))
    assert response.status_code == 200
    assert response.json()["data"]["revision"] == 2
    assert response.json()["data"]["requirements"]["budget_krw"] is None
    assert_error(client.patch(route, json=payload, headers=headers(credentials)), 409, "STALE_VERSION")

    result = client.post(BASE+"/email-drafts", json=DRAFT, headers=headers(credentials, "AGENT"))
    assert result.status_code == 201
    data = result.json()["data"]
    hash_input = {k: data[k] for k in ("target_type", "target_id", "target_version")}
    assert data["content_hash"] == content_hash(dict(hash_input, project_id="PRJ-001", payload=DRAFT))
    with engine.begin() as db:
        saved = db.scalar(select(m.project.c.requirements_json).where(m.project.c.id == "PRJ-001"))
        assert saved["shoot_days"] == 2 and saved["shoot_end"] == "2026-12-07"
        assert saved["included_revision_rounds"] == 1 and "budget_krw" in saved["missing_fields"]
        assert db.scalar(select(m.document_version.c.materialization_status).where(
            m.document_version.c.id == data["document_version_id"])) == "ready"
        for table in (m.approval, m.send_record):
            assert db.scalar(select(func.count()).select_from(table)) == 0
        from test_be02_postgresql import quote
        quote(db, "OTHER-PROJECT-ESTIMATE")
        db.execute(m.project.update().where(m.project.c.id == "PRJ-001").values(status="closed"))
    assert_error(client.post(BASE+"/email-drafts", json={**DRAFT, "related_estimate_document_id": "OTHER-PROJECT-ESTIMATE"},
                             headers=headers(credentials)), 422, "VALIDATION_FAILED")
    assert_error(client.patch(route, json={**payload, "expected_revision": 2}, headers=headers(credentials)),
                 409, "INVALID_TRANSITION")


def test_postgres_draft_requires_ready_estimate(database, credentials):
    from test_be02_postgresql import quote, item, ready

    engine, client = database
    estimate_id = "READY-CHECK"
    with engine.begin() as db:
        quote(db, estimate_id)
    request = {**DRAFT, "project_id": "PRJ-003", "related_estimate_document_id": estimate_id}
    fixed = headers(credentials, key="ready-check")
    response = client.post(BASE + "/email-drafts", json=request, headers=fixed)
    assert_error(response, 422, "VALIDATION_FAILED")
    assert response.json()["error"]["details"]["reason"] == "estimate_not_ready"
    with engine.begin() as db:
        assert db.scalar(select(func.count()).select_from(m.email_draft)) == 0
        assert db.scalar(select(func.count()).select_from(m.idempotency_record).where(
            m.idempotency_record.c.key == "ready-check")) == 0
        item(db, estimate_id, "READY-CREW", "RATE-P-03", 600000)
        item(db, estimate_id, "READY-CAM", "RATE-E-01", 200000)
        ready(db, estimate_id)
    # The failed operation was rolled back; the same key can now succeed.
    response = client.post(BASE + "/email-drafts", json=request, headers=fixed)
    assert response.status_code == 201
    with engine.begin() as db:
        assert db.scalar(select(m.email_draft.c.related_estimate_document_id).where(
            m.email_draft.c.document_version_id == response.json()["data"]["document_version_id"])) == estimate_id
        assert db.scalar(select(func.count()).select_from(m.send_record)) == 0
        assert db.scalar(select(func.count()).select_from(m.approval)) == 0


def test_postgres_races_and_rollback(database, credentials, monkeypatch):
    engine, client = database

    def race(operation):
        barrier = Barrier(2)

        def worker(index):
            barrier.wait(timeout=5)
            return operation(index)

        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(worker, range(2)))

    replies = race(lambda _: client.post(BASE+"/projects", json=PROJECT, headers=headers(credentials, key="race")))
    assert all(result.status_code == 201 for result in replies)
    assert replies[0].json() == replies[1].json()

    patch = {"expected_revision": 1, "requirements": {"budget_krw": 10}, "source_email_id": "EML-001"}
    replies = race(lambda index: client.patch(BASE+"/projects/PRJ-001/requirements",
                   json={**patch, "requirements": {"budget_krw": index}}, headers=headers(credentials)))
    assert sorted(res.status_code for res in replies) == [200, 409]
    assert_error(next(res for res in replies if res.status_code == 409), 409, "STALE_VERSION")

    def fail_log(*args, **kwargs):
        raise RuntimeError("TEST_ROLLBACK_MARKER")

    key = "follow-rollback"
    request = {**EMAIL, "client_id": "CLI-001"}
    with monkeypatch.context() as patcher:
        patcher.setattr(write_service, "audit", fail_log)
        response = client.post(BASE+"/emails", json=request, headers=headers(credentials, key=key))
        assert_error(response, 500, "INTERNAL_ERROR")
        assert "TEST_ROLLBACK_MARKER" not in response.text
    with engine.begin() as db:
        assert db.scalar(select(func.count()).select_from(m.project).where(m.project.c.synthetic.is_(True))) == 11
        assert db.scalar(select(func.count()).select_from(m.email).where(m.email.c.source_message_id == EMAIL["source_message_id"])) == 0
        assert db.scalar(select(func.count()).select_from(m.idempotency_record).where(m.idempotency_record.c.key == key)) == 0
    assert client.post(BASE+"/emails", json=request, headers=headers(credentials, key=key)).status_code == 201
