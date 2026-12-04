"""Document/approval read contract and isolated PostgreSQL tests."""
from datetime import UTC, date, datetime
from decimal import Decimal
import secrets

from fastapi.testclient import TestClient
from psycopg import Error as PsycopgError
from sqlalchemy import select

from backend.api import history_repository as repo, history_schemas as h
from backend.api.core import connection
from backend.api.service import encode_cursor
from backend.db import models as m
from backend.db.connection import TEST
from backend.main import create_app
from test_be02_postgresql import HASH, add, approval, contract, document, item, payment, quote, ready
from test_be03_write_api import credentials, database, headers  # reuse isolated TEST schema fixtures

BASE = "/api/v1"
NEW = {
    "/email-drafts/{id}": "B09", "/projects/{id}/estimates": "B16",
    "/estimates/{id}": "B17", "/approvals": "B21", "/invoices": "B31",
    "/invoices/{id}": "B32",
}
AT_UTC = datetime(2026, 12, 2, tzinfo=UTC)


def local_app(monkeypatch):
    token = secrets.token_urlsafe(24)
    monkeypatch.setenv("APP_MODE", "demo")
    monkeypatch.setenv("P2_API_DATABASE", TEST)
    monkeypatch.setenv("P2_DEMO_READ_TOKEN", token)
    return create_app(), {"Authorization": "Bearer " + token}


def test_full_openapi_inventory():
    paths = create_app().openapi()["paths"]
    existing = {
        ("post", "/agent-runs"): "B35",
        ("post", "/agent-runs/{id}/events"): "B36",
        ("patch", "/agent-runs/{id}"): "B37",
        ("get", "/agent-runs"): "B38",
        ("get", "/agent-runs/{id}"): "B39",
        ("get", "/health"): "B41", ("get", "/projects"): "B03", ("get", "/projects/{id}"): "B04",
        ("get", "/projects/{id}/emails"): "B06", ("get", "/dashboard/summary"): "B40",
        ("get", "/clients"): "B01", ("get", "/rates"): "B13", ("post", "/projects"): "B02",
        ("post", "/emails"): "B05", ("patch", "/projects/{id}/requirements"): "B07",
        ("post", "/email-drafts"): "B08",
        ("post", "/email-drafts/{id}/versions"): "B10",
        ("post", "/email-drafts/{id}/simulate-send"): "B11",
        ("post", "/projects/{id}/customer-responses"): "B22",
        ("post", "/projects/{id}/client-acceptances"): "B23",
        ("get", "/contracts/{id}"): "B24",
        ("post", "/contracts/{id}/payments"): "B25",
        ("post", "/payments/{id}/confirm"): "B26",
        ("get", "/contracts/{id}/payments"): "B27",
        ("post", "/contracts/{id}/deliveries"): "B28",
        ("post", "/invoices"): "B30",
        ("post", "/invoices/{id}/versions"): "B33",
        ("post", "/invoices/{id}/payment-allocations"): "B34",
        ("post", "/projects/{id}/customer-reply-evidence"): "candidateCustomerReplyEvidence",
        ("post", "/documents/{id}/validations"): "B18", ("post", "/approvals"): "B19",
        ("post", "/approvals/{id}/decision"): "B20",
        ("post", "/projects/{id}/transitions"): "B29", ("post", "/rag/search"): "B12",
        ("post", "/projects/{id}/estimates"): "B14", ("post", "/estimates/{id}/versions"): "B15",
    }
    existing.update({
        ("post", "/projects/{id}/production-plans"): "candidateProductionPlanSave",
        ("get", "/projects/{id}/production-plans"): "candidateProductionPlanList",
        ("get", "/production-plans/{id}"): "candidateProductionPlanDetail",
        ("post", "/production-plans/{id}/reviews"): "candidateProductionPlanReview",
    })
    expected = existing | {("get", key): value for key, value in NEW.items()}
    assert {(verb, path.removeprefix(BASE)): operation["operationId"]
            for path, verbs in paths.items() for verb, operation in verbs.items()} == expected
    for path in NEW:
        operation = paths[BASE + path]["get"]
        assert operation["security"] == [{"DemoReadToken": []}]
        assert {"200", "401", "404", "409", "422", "503"} <= set(operation["responses"])


def test_auth_invalid_filters_and_cursor_scope(monkeypatch):
    app, auth = local_app(monkeypatch)
    with TestClient(app) as client:
        for path in NEW:
            url = BASE + path.replace("{id}", "DOC-001")
            for request_headers in ({}, {"Authorization": "Bearer unknown"}):
                response = client.get(url, headers=request_headers)
                assert response.status_code == 401
                assert response.json()["error"]["code"] == "UNAUTHENTICATED"
        valid = encode_cursor(["approvals", "EMAIL", "PRJ-001", "pending"], "APP-001")
        for query in (
            "/approvals?target_type=ACTION", "/approvals?approval_status=unknown", "/approvals?limit=101",
            "/invoices?status=inquiry", "/invoices?cursor=broken!",
            "/approvals?target_type=EMAIL&project_id=PRJ-001&approval_status=rejected&cursor=" + valid,
            "/projects/PRJ-002/estimates?cursor=" + encode_cursor(["estimates", "PRJ-001"], "DOC-001"),
            "/invoices?contract_id=C2&cursor=" + encode_cursor(["invoices", None, "C1", None], "DOC-001"),
        ):
            response = client.get(BASE + query, headers=auth)
            assert response.status_code == 422
            assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_invoice_snapshot_and_inconsistency(monkeypatch):
    app, auth = local_app(monkeypatch)
    app.dependency_overrides[connection] = lambda: None
    invoice = dict(document_version_id="DOC-I", project_id="PRJ-003", target_type="INVOICE",
        target_id="I", target_version=1, content_hash=HASH, status="approved", materialization_status="ready",
        created_at=AT_UTC, contract_id="C", kind="final", currency="KRW", contract_total_krw=1936000,
        credited_paid_snapshot_krw=500000, amount_due_krw=1436000, payment_snapshot_hash=HASH)
    monkeypatch.setattr(repo, "invoice", lambda db, key: invoice if key == "DOC-I" else None)
    current = dict(contract_id="C", status="active", currency="KRW",
                   total_krw=1936000, confirmed_paid_krw=Decimal(900000))
    monkeypatch.setattr(repo, "current_contract", lambda db, contract, project: current)
    with TestClient(app) as client:
        response = client.get(BASE + "/invoices/DOC-I", headers=auth)
        assert response.status_code == 200
        data = h.InvoiceDetail.model_validate(response.json()["data"])
        assert data.amount_due_krw == 1436000 and data.current_contract.outstanding_krw == 1036000
        assert client.get(BASE + "/invoices/I", headers=auth).status_code == 404
        monkeypatch.setattr(repo, "current_contract", lambda db, contract, project: None)
        assert client.get(BASE + "/invoices/DOC-I", headers=auth).status_code == 409


def get(client, auth, path, expected=200):
    response = client.get(BASE + path, headers=auth)
    assert response.status_code == expected, response.json()
    return response.json().get("data")


def add_draft(db, key, project, *, version=1, finalize=True):
    add(db, m.document_version, id=key, project_id=project, target_type="EMAIL",
        target_id="EMAIL-LOGICAL", target_version=version, content_hash=HASH,
        materialization_status="assembling", status="draft")
    add(db, m.email_draft, document_version_id=key, target_type="EMAIL",
        recipients_json=["fixture@example.invalid"], subject="Synthetic draft", body="Example")
    if finalize:
        ready(db, key)


def test_postgres_draft_scope_approvals_and_pagination(database, credentials):
    engine, client = database
    auth = headers(credentials, "READ")
    with engine.begin() as db:
        add_draft(db, "EMAIL-V1", "PRJ-003")
        add_draft(db, "EMAIL-V2", "PRJ-003", version=2)
        add_draft(db, "EMAIL-V3", "PRJ-003", version=3, finalize=False)
        add(db, m.validation, id="V-ONE", document_version_id="EMAIL-V1", content_hash=HASH,
            result="passed", rule_version="fixture", errors_json=[])
        for approval_id, state in (("AP-1", "rejected"), ("AP-2", "rejected"), ("AP-3", "pending")):
            add(db, m.approval, id=approval_id, document_version_id="EMAIL-V1", target_type="EMAIL",
                target_id="EMAIL-LOGICAL", target_version=1, content_hash=HASH, validation_id="V-ONE",
                approval_status=state, requested_by="synthetic-test")
        add(db, m.client, id="HIDDEN-C", display_name="Synthetic marker", synthetic=False)
        for key, client_id, synthetic in (("MASKED-CLIENT", "HIDDEN-C", True), ("MASKED-PROJECT", "CLI-001", False)):
            add(db, m.project, id=key, client_id=client_id, title="Scope marker", project_family_id=key,
                status="inquiry", revision=1, requirements_json={}, synthetic=synthetic)
            add_draft(db, key+"-DOC", key, version=4 if synthetic else 5)
        before = db.execute(select(m.approval).order_by(m.approval.c.id)).all()

    one = get(client, auth, "/email-drafts/EMAIL-V1")
    assert one["status"] == "draft" and one["approval_status"] == "pending"
    assert [r["approval_id"] for r in one["approval_history"]] == ["AP-3", "AP-2", "AP-1"]
    two = get(client, auth, "/email-drafts/EMAIL-V2")
    assert two["approval_status"] is None and two["approval_history"] == []
    for key in ("EMAIL-V3", "EMAIL-LOGICAL", "MASKED-CLIENT-DOC", "MASKED-PROJECT-DOC"):
        get(client, auth, "/email-drafts/" + key, 404)
    get(client, auth, "/estimates/EMAIL-V1", 404)
    route = "/approvals?target_type=EMAIL&project_id=PRJ-003&approval_status=rejected&limit=1"
    first = get(client, auth, route)
    second = get(client, auth, route + "&cursor=" + first["next_cursor"])
    assert first["items"][0]["approval_id"] == "AP-1"
    assert second["items"][0]["approval_id"] == "AP-2" and second["next_cursor"] is None
    assert get(client, auth, "/approvals?target_type=INVOICE") == {"items": [], "next_cursor": None}
    get(client, auth, "/projects/UNKNOWN/estimates", 404)
    get(client, auth, "/invoices?contract_id=UNKNOWN", 404)
    with engine.connect() as db:
        assert db.execute(select(m.approval).order_by(m.approval.c.id)).all() == before


def test_postgres_estimate_evidence_and_invoice_balance(database, credentials):
    engine, client = database
    auth = headers(credentials, "READ")
    with engine.begin() as db:
        contract(db, "FIN")
        quote(db, "EST-02")
        db.execute(m.document_version.update().where(m.document_version.c.id == "EST-02")
                   .values(target_id="FIN", target_version=2))
        item(db, "EST-02", "EST-CREW", "RATE-P-03", 600000)
        item(db, "EST-02", "EST-CAM", "RATE-E-01", 200000)
        for key, owner, synthetic in (("SAME", "PRJ-003", True), ("PRIVATE", "PRJ-003", True),
                                       ("REAL-MARKER", "PRJ-003", False)):
            add(db, m.source, id=key, project_id=owner, uri="fixture:"+key, title="Scope marker",
                synthetic=synthetic, review_status="fixture", source_hash=HASH)
            add(db, m.chunk, id=key, source_id=key, text="Scope marker", source_hash=HASH, ordinal=1)
            add(db, m.evidence_link, id=key, document_version_id="EST-02", chunk_id=key, claim="Synthetic claim")
        db.execute(m.source.update().where(m.source.c.id == "PRIVATE").values(project_id="PRJ-002"))
        ready(db, "EST-02")
        payment(db, "DEP", "FIN", 500000)
        payment(db, "PENDING-FIN", "FIN", 800000, False)
        document(db, "INV-01", "INVOICE")
        add(db, m.invoice, document_version_id="INV-01", target_type="INVOICE", contract_id="FIN",
            kind="final", currency="KRW", contract_total_krw=1936000, credited_paid_snapshot_krw=500000,
            amount_due_krw=1436000, payment_snapshot_hash=HASH)
        ready(db, "INV-01")
        approval(db, "INV-01", "INVOICE")
        add(db, m.payment_allocation, id="ALLOC", payment_id="DEP", invoice_document_id="INV-01",
            amount_krw=500000)
        payment(db, "LATER", "FIN", 400000)
        watched = (m.document_version, m.estimate, m.estimate_item, m.invoice, m.payment, m.payment_allocation)
        before = [db.execute(select(table).order_by(*table.primary_key.columns)).all() for table in watched]

    listed = get(client, auth, "/projects/PRJ-003/estimates")
    assert {(row["target_id"], row["target_version"]) for row in listed["items"]} == {("FIN", 1), ("FIN", 2)}
    legacy = client.get(BASE + "/estimates/EST-02", headers=auth)
    assert legacy.status_code == 409
    assert legacy.json()["error"]["code"] == "REVIEW_REQUIRED"
    assert legacy.json()["error"]["details"]["reason"] == "estimate_snapshot_missing"
    assert "data" not in legacy.json()
    invoice = get(client, auth, "/invoices?project_id=PRJ-003&contract_id=FIN&status=draft")["items"][0]
    assert invoice["amount_due_krw"] == 1436000 and "current_contract" not in invoice
    get(client, auth, "/invoices?project_id=PRJ-002&contract_id=FIN", 404)
    details = get(client, auth, "/invoices/INV-01")
    assert details["amount_due_krw"] == 1436000
    assert details["current_contract"]["confirmed_paid_krw"] == 900000
    assert details["current_contract"]["outstanding_krw"] == 1036000
    with engine.connect() as db:
        assert [db.execute(select(table).order_by(*table.primary_key.columns)).all() for table in watched] == before


def test_postgres_draft_related_estimate_guard(database, credentials, monkeypatch):
    import pytest
    from sqlalchemy.exc import IntegrityError

    engine, client = database
    auth = headers(credentials, "READ")
    with engine.begin() as db:
        for key in ("GUARD-READY", "GUARD-ASSEMBLING"):
            quote(db, key)
            item(db, key, key+"-CREW", "RATE-P-03", 600000)
            item(db, key, key+"-CAM", "RATE-E-01", 200000)
        ready(db, "GUARD-READY")
        add_draft(db, "GUARD-OK", "PRJ-003", version=1, finalize=False)
        db.execute(m.email_draft.update().where(m.email_draft.c.document_version_id == "GUARD-OK")
                   .values(related_estimate_document_id="GUARD-READY"))
        ready(db, "GUARD-OK")
        add_draft(db, "GUARD-CROSS", "PRJ-002", version=2, finalize=False)
        # Existing DB guard must reject the invalid write. Roll back only the savepoint.
        with pytest.raises(IntegrityError) as rejected:
            with db.begin_nested():
                db.execute(m.email_draft.update().where(m.email_draft.c.document_version_id == "GUARD-CROSS")
                           .values(related_estimate_document_id="GUARD-READY"))
        original = rejected.value.orig
        assert isinstance(original, PsycopgError)
        assert original.sqlstate == "23514"
        assert "cross-project email attachment" in str(original)
        assert db.scalar(select(m.email_draft.c.related_estimate_document_id).where(
            m.email_draft.c.document_version_id == "GUARD-CROSS")) is None
        ready(db, "GUARD-CROSS")
        # Verify the real SELECT guard against actual DB rows, not mocked visibility.
        assert repo.related_estimate_visible(db, "GUARD-READY", "PRJ-003")
        assert not repo.related_estimate_visible(db, "GUARD-READY", "PRJ-002")
        assert not repo.related_estimate_visible(db, "GUARD-ASSEMBLING", "PRJ-003")
        watched = (m.document_version, m.email_draft, m.estimate)
        before = [db.execute(select(table).order_by(*table.primary_key.columns)).all() for table in watched]
    assert get(client, auth, "/email-drafts/GUARD-OK")["related_estimate_document_id"] == "GUARD-READY"
    assert get(client, auth, "/email-drafts/GUARD-CROSS")["related_estimate_document_id"] is None
    # Simulate an inconsistent repository row without disabling any DB constraints.
    # The visibility SELECT and the HTTP handler are still real.
    original = repo.email_draft
    for key, related in (("GUARD-CROSS", "GUARD-READY"), ("GUARD-OK", "GUARD-ASSEMBLING")):
        with monkeypatch.context() as patch:
            def inconsistent(db, document_id):
                row = original(db, document_id)
                return dict(row, related_estimate_document_id=related) if row is not None and document_id == key else row
            patch.setattr(repo, "email_draft", inconsistent)
            response = client.get(BASE + "/email-drafts/" + key, headers=auth)
            assert response.status_code == 409
            assert response.json()["error"]["code"] == "REVIEW_REQUIRED"
            assert response.json()["error"]["details"]["reason"] == "invalid_related_estimate"
            assert "data" not in response.json()
    with engine.connect() as db:
        assert [db.execute(select(table).order_by(*table.primary_key.columns)).all() for table in watched] == before


def test_postgres_estimate_rate_scope_guard(database, credentials):
    engine, client = database
    auth = headers(credentials, "READ")
    with engine.begin() as db:
        add(db, m.rate, id="RATE-SCOPE-MARKER", version=1, kind="crew", name="Scope marker",
            unit="day", unit_price_krw=600000, valid_from=date(2026, 12, 1),
            valid_until=date(2026, 12, 31), currency="KRW", synthetic=False)
        for key, rate_id in (("GUARD-EST-OK", "RATE-P-03"), ("GUARD-EST-BAD", "RATE-SCOPE-MARKER")):
            quote(db, key)
            item(db, key, key+"-CREW", rate_id, 600000)
            item(db, key, key+"-CAM", "RATE-E-01", 200000)
            ready(db, key)
        watched = (m.document_version, m.estimate_item, m.rate)
        before = [db.execute(select(table).order_by(*table.primary_key.columns)).all() for table in watched]
    legacy = client.get(BASE + "/estimates/GUARD-EST-OK", headers=auth)
    assert legacy.status_code == 409
    assert legacy.json()["error"]["details"]["reason"] == "estimate_snapshot_missing"
    response = client.get(BASE + "/estimates/GUARD-EST-BAD", headers=auth)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "REVIEW_REQUIRED"
    assert response.json()["error"]["details"]["reason"] == "invalid_estimate_rate_scope"
    assert "data" not in response.json()
    with engine.connect() as db:
        assert [db.execute(select(table).order_by(*table.primary_key.columns)).all() for table in watched] == before
