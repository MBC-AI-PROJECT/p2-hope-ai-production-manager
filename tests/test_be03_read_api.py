"""HTTP contract tests and opt-in PostgreSQL checks for the seven read APIs."""
from datetime import UTC, datetime
import os
import secrets

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from backend.api import repository as repo, service
from backend.api.core import connection, read_transaction
from backend.api.schemas import Failure, Page, Email, ProjectDetail, Success
from backend.db import models as m
from backend.db.connection import TEST, engine_for, verify_target
from backend.db.seed import seed
from backend.main import create_app

BASE = "/api/v1"
IDS = {"B01", "B03", "B04", "B06", "B13", "B40", "B41"}


@pytest.fixture
def configured(monkeypatch):
    token = secrets.token_urlsafe(24)
    monkeypatch.setenv("P2_DEMO_READ_TOKEN", token)
    monkeypatch.setenv("P2_API_DATABASE", TEST)
    monkeypatch.setenv("APP_MODE", "demo")
    return {"Authorization": f"Bearer {token}"}


def error(response, status, code):
    assert response.status_code == status
    parsed = Failure.model_validate(response.json())
    assert parsed.error.code == code and parsed.request_id.startswith("req_")
    return parsed.error.details


def test_openapi():
    with TestClient(create_app()) as client:
        schema = client.get("/openapi.json").json()
    original_paths = {BASE + path for path in (
        "/health", "/projects", "/projects/{id}", "/projects/{id}/emails",
        "/dashboard/summary", "/clients", "/rates",
    )}
    assert {item["get"]["operationId"] for path, item in schema["paths"].items() if path in original_paths} == IDS
    for path in ("/projects/{id}", "/projects/{id}/emails"):
        get = schema["paths"][BASE + path]["get"]
        assert get["security"] == [{"DemoReadToken": []}]
        for status in ("200", "401", "404", "422", "503"):
            assert "$ref" in get["responses"][status]["content"]["application/json"]["schema"]
        assert "HTTPValidationError" not in str(get["responses"]["422"])


def test_auth_and_framework_errors(configured, monkeypatch):
    app = create_app()
    with TestClient(app) as client:
        path = BASE + "/projects"
        assert error(client.get(path), 401, "UNAUTHENTICATED")["reason"] == "bearer_required"
        assert error(client.get(path, headers={"Authorization": "Bearer unknown"}), 401,
                     "UNAUTHENTICATED")["reason"] == "invalid_token"
        error(client.get(BASE + "/missing"), 404, "NOT_FOUND")
        error(client.put(path), 405, "METHOD_NOT_ALLOWED")
    monkeypatch.delenv("P2_DEMO_READ_TOKEN")
    with TestClient(app) as client:
        assert error(client.get(BASE + "/clients", headers=configured), 503,
                     "SERVICE_UNAVAILABLE")["reason"] == "token_not_configured"


@pytest.mark.parametrize(("env", "value"), [("P2_API_DATABASE", "other_db"), ("APP_MODE", "live")])
def test_invalid_config(configured, monkeypatch, env, value):
    monkeypatch.setenv(env, value)
    with TestClient(create_app()) as client:
        error(client.get(BASE + "/health"), 503, "SERVICE_UNAVAILABLE")
        error(client.get(BASE + "/projects", headers=configured), 503, "SERVICE_UNAVAILABLE")


def test_database_failure(configured, monkeypatch):
    marker = "SENSITIVE_TEST_MARKER"

    class Unavailable:
        def connect(self):
            raise OperationalError("private SQL", {}, RuntimeError(marker))

        def dispose(self):
            pass

    monkeypatch.setattr("backend.main.engine_for", lambda name, **options: Unavailable())
    with TestClient(create_app()) as client:
        for path in ("/health", "/projects/PRJ-001", "/projects/PRJ-001/emails"):
            response = client.get(BASE + path, headers=configured)
            error(response, 503, "SERVICE_UNAVAILABLE")
            assert marker not in response.text and "private SQL" not in response.text


def test_request_models_and_cursor(configured):
    app = create_app()
    with TestClient(app) as client:
        for path in ("/projects?limit=0", "/clients?limit=101", "/projects?status=unknown",
                     "/rates?as_of=2026-02-30", "/rates?as_of=2026-12-02&kind=personnel",
                     "/rates?as_of=20261202", "/dashboard/summary?mode=live", "/projects?cursor=*&limit=2",
                     "/projects/%21", "/projects/%21/emails"):
            error(client.get(BASE + path, headers=configured), 422, "VALIDATION_ERROR")
        token = service.encode_cursor(["projects", "inquiry"], "PRJ-001")
        error(client.get(BASE + "/projects?cursor=" + token, headers=configured), 422, "VALIDATION_ERROR")
        token = service.encode_cursor(["project_emails", "PRJ-002"], "EML-002")
        error(client.get(BASE + "/projects/PRJ-001/emails?cursor=" + token, headers=configured),
              422, "VALIDATION_ERROR")


def test_communication_models(configured, monkeypatch):
    """Exercise real HTTP/DTO formatting with repository fixture responses."""
    sample = {"project_id": "PRJ-001", "client_id": "CLI-001", "project_family_id": "FAM-001",
              "revision": 3, "synthetic": True, "status": "inquiry",
              "requirements_json": {"video_type": "Fixture", "budget_krw": None,
                  "shoot_date": None, "location_label": None, "delivery_date": None,
                  "deliverable_spec": None, "missing_fields": ["budget_krw"], "shoot_days": 2}}
    inquiry = {"email_id": "EML-001", "project_id": "PRJ-001", "source_message_id": "MSG-FIXTURE",
               "sender": "fixture@example.invalid", "received_at": datetime(2026, 12, 2, tzinfo=UTC),
               "subject": "Fixture", "body": "Synthetic inquiry", "synthetic": True}

    class EmptyContracts:
        def all(self):
            return []

    monkeypatch.setattr(repo, "project", lambda db, key: sample if key == "PRJ-001" else None)
    monkeypatch.setattr(repo, "contract_totals", lambda db, key: EmptyContracts())
    monkeypatch.setattr(repo, "emails", lambda db, key, after, limit: [inquiry])
    app = create_app()
    app.dependency_overrides[connection] = lambda: None
    with TestClient(app) as client:
        b04 = client.get(BASE + "/projects/PRJ-001", headers=configured)
        detail = Success[ProjectDetail].model_validate(b04.json())
        assert detail.meta.schema_version == "1.1" and detail.meta.request_id.startswith("req_")
        assert detail.data.contract is None and detail.data.revision == 3
        assert detail.data.requirements.budget_krw is None
        assert "shoot_days" not in b04.json()["data"]["requirements"]
        b06 = client.get(BASE + "/projects/PRJ-001/emails", headers=configured)
        page = Success[Page[Email]].model_validate(b06.json())
        assert page.data.items[0].email_id == "EML-001" and page.data.next_cursor is None
        for suffix in ("", "/emails"):
            error(client.get(BASE + "/projects/UNKNOWN" + suffix, headers=configured), 404, "NOT_FOUND")


@pytest.fixture
def postgres(configured):
    if os.environ.get("P2_RUN_DB_TESTS") != "1" or not os.environ.get("P2_DB_PASSWORD"):
        pytest.skip("Dedicated PostgreSQL tests require P2_RUN_DB_TESTS=1 and local credentials")
    engine = engine_for(TEST, prompt=False)
    try:
        with engine.connect() as db:
            verify_target(db, TEST)
        yield engine
    finally:
        engine.dispose()


def test_postgres_seeded_reads(postgres, configured):
    health_app = create_app()
    with TestClient(health_app) as health_client:
        assert health_client.get(BASE + "/health").json()["data"]["status"] == "ok"
        with read_transaction(health_app.state) as active:
            assert active.exec_driver_sql("SHOW transaction_read_only").scalar_one() == "on"
            assert active.exec_driver_sql("SHOW transaction_isolation").scalar_one() == "repeatable read"
    with postgres.connect() as db, db.begin() as transaction:
        seed(db)
        app = create_app()
        app.dependency_overrides[connection] = lambda: db
        with TestClient(app) as client:
            assert_seeded_responses(client, configured)
        transaction.rollback()


def assert_seeded_responses(client, configured):
    def get(path, **params):
        response = client.get(BASE + path, headers=configured, params=params)
        assert response.status_code == 200
        return response.json()["data"]

    detail = get("/projects/PRJ-001")
    assert detail["revision"] >= 1 and detail["requirements"]["budget_krw"] == 5000000
    assert detail["contract_id"] is None and detail["contract"] is None
    assert [row["email_id"] for row in get("/projects/PRJ-001/emails")["items"]] == ["EML-001"]
    first = get("/projects", status="inquiry", limit=2)
    following = get("/projects", status="inquiry", limit=2, cursor=first["next_cursor"])
    assert first["items"][-1]["project_id"] < following["items"][0]["project_id"]
    assert get("/projects", limit=100)["next_cursor"] is None
    assert len(get("/clients")["items"]) == 10
    rates = get("/rates", as_of="2026-12-02", kind="crew")["items"]
    assert len(rates) == 10 and rates[0]["rate_id"] == "RATE-P-01" and rates[0]["rate_version"] == 1
    assert len(get("/rates", as_of="2026-12-02")["items"]) == 20
    assert get("/rates", as_of="2027-01-01")["items"] == []
    summary = get("/dashboard/summary", mode="demo")
    assert summary["project_counts"] == {"inquiry": 10}
    assert all(summary[key] == 0 for key in
               ("pending_approvals", "confirmed_paid_krw", "outstanding_krw", "failed_runs"))


def test_postgres_scope_finance_and_rollback(postgres, configured):
    from test_be02_postgresql import add, approval, contract, document, payment, ready, HASH, AT
    from uuid import uuid4

    key = "API-" + uuid4().hex
    with postgres.connect() as db, db.begin() as tx:
        seed(db)
        # Use a single test transaction so HTTP reads can see fixtures before rollback.
        add(db, m.client, id=key, display_name="Scope test", email=None, synthetic=False)
        add(db, m.project, id=key, client_id=key, project_family_id=key, status="inquiry",
            revision=1, requirements_json={}, synthetic=True)
        add(db, m.email, id=key, project_id="PRJ-001", source_message_id=key,
            sender="synthetic@example.invalid", received_at=AT, subject="Scope test", body="Fixture", synthetic=False)
        contract(db, key)
        payment(db, key+"-DEP", key, 300000)
        payment(db, key+"-SECOND", key, 200000)
        payment(db, key+"-PENDING", key, 700000, False)
        invoice_id = key+"-INV"
        document(db, invoice_id, "INVOICE")
        add(db, m.invoice, document_version_id=invoice_id, target_type="INVOICE", contract_id=key,
            kind="final", currency="KRW", contract_total_krw=1936000, credited_paid_snapshot_krw=500000,
            amount_due_krw=1436000, payment_snapshot_hash=HASH)
        ready(db, invoice_id)
        approval(db, invoice_id, "INVOICE")
        add(db, m.payment_allocation, id=key, payment_id=key+"-DEP", invoice_document_id=invoice_id,
            amount_krw=300000)
        add(db, m.payment_allocation, id=key+"-A2", payment_id=key+"-SECOND", invoice_document_id=invoice_id,
            amount_krw=200000)

        watched = (m.project, m.email, m.contract, m.payment, m.payment_allocation, m.audit_log)
        before = [db.execute(select(table).order_by(*table.primary_key.columns)).all() for table in watched]
        app = create_app()
        app.dependency_overrides[connection] = lambda: db
        with TestClient(app) as client:
            error(client.get(BASE + "/projects/" + key, headers=configured), 404, "NOT_FOUND")
            error(client.get(BASE + "/projects/" + key + "/emails", headers=configured), 404, "NOT_FOUND")
            actual = client.get(BASE + "/projects/PRJ-001/emails", headers=configured).json()["data"]
            assert [row["email_id"] for row in actual["items"]] == ["EML-001"]
            summary = client.get(BASE + "/dashboard/summary?mode=demo", headers=configured).json()["data"]
            assert summary["confirmed_paid_krw"] == 500000 and summary["outstanding_krw"] == 1436000
            assert summary["project_counts"] == {"inquiry": 10}
            detail = client.get(BASE + "/projects/PRJ-003", headers=configured).json()["data"]
            assert detail["contract_id"] == key and detail["contract"]["outstanding_krw"] == 1436000
        assert [db.execute(select(table).order_by(*table.primary_key.columns)).all() for table in watched] == before
        tx.rollback()
    with postgres.connect() as db:
        assert db.scalar(select(m.contract.c.id).where(m.contract.c.id == key)) is None
