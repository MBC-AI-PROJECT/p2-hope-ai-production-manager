from secrets import token_urlsafe

from fastapi import HTTPException
from fastapi.testclient import TestClient
import pytest

from backend.api.office_pm_gateway import configured_gateway
from backend.api.office_pm_response import validate_response
from scripts.run_office_candidate import candidate_cluster, reuse_candidate
from tests.test_office_pm_gateway import fixture


def test_real_pm_mode_requires_matching_report_provenance(monkeypatch):
    monkeypatch.setenv("P2_OFFICE_PM_ENABLED", "1")
    monkeypatch.setenv("P2_PM_SERVICE_TOKEN", token_urlsafe(32))
    monkeypatch.setenv("P2_PM_ACTOR_HMAC_KEY", token_urlsafe(32))
    monkeypatch.setenv("P2_OFFICE_PM_EXECUTION_MODE", "openai_live")
    gateway = configured_gateway()
    assert gateway is not None
    payload = fixture("02-get-200")
    with pytest.raises(HTTPException) as error:
        validate_response(payload, "GET", gateway.execution_mode)
    assert error.value.status_code == 502
    data = payload["data"]
    report = data["report"]
    data["source"] = report["source"] = report["provenance"]["model"] = "openai_live"
    report["llm_called"] = True
    report["execution"] = {"source": "openai_live", "provider_requests": 1}
    validate_response(payload, "GET", gateway.execution_mode)
    report["llm_called"] = False
    with pytest.raises(HTTPException) as error:
        validate_response(payload, "GET", gateway.execution_mode)
    assert error.value.status_code == 502


def test_business_api_mount_uses_office_test_db_and_own_auth(postgres_enabled, monkeypatch):
    passwords = {name: token_urlsafe(24) for name in ("client-a", "client-b", "admin")}
    password = token_urlsafe(24)
    reader = token_urlsafe(32)
    monkeypatch.setenv("P2_OFFICE_BUSINESS_API_ENABLED", "1")
    monkeypatch.setenv("P2_READ_TOKEN", reader)
    monkeypatch.setenv("P2_DB_TARGET", "supabase")
    monkeypatch.setenv("DATABASE_URL", "unused-hosted-settings")
    with candidate_cluster(passwords, password) as (engine, directory, port):
        with reuse_candidate(directory, port, password) as app, TestClient(app) as http:
            assert http.get("/api/v1/health").status_code == 200
            assert http.get("/api/v1/projects").status_code == 401
            assert http.post("/api/v1/office/login", headers={"X-Office-Request": "1"},
                             json={"username": "admin", "password": passwords["admin"]}).status_code == 200
            assert http.get("/api/v1/projects").status_code == 401
            office = http.get("/api/v1/office/projects").json()["items"]
            business = http.get("/api/v1/projects", headers={"Authorization": "Bearer " + reader})
            assert business.status_code == 200
            with engine.connect() as db:
                expected = set(db.exec_driver_sql("SELECT id FROM public.project").scalars())
            assert {item["project_id"] for item in office} == expected
            assert {item["project_id"] for item in business.json()["data"]["items"]} == expected
            # A reader token or Office admin cookie cannot authorize business writes.
            denied = http.post("/api/v1/approvals/test/decision", headers={"Authorization": "Bearer " + reader},
                               json={})
            assert denied.status_code in (401, 403)
            assert "error" in denied.json()
