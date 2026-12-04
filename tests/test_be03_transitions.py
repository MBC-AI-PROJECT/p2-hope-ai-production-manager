"""B29 state gates, HTTP contract and isolated TEST PostgreSQL checks."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import func, select

from backend.api import transition_service as service
from backend.api.core import ApiError
from backend.api.write_schemas import ProjectTransition
from backend.db import models as m
from backend.finance.estimate import MAX_DB_INT
from backend.main import create_app
from test_be02_postgresql import add
from test_be03_write_api import credentials, database, headers


def url(key="PRJ-001"):
    return f"/api/v1/projects/{key}/transitions"


def body(target="planning", revision=1, **extras):
    return dict(expected_revision=revision, to_status=target, reason="Synthetic transition", **extras)


def expect(response, status, code=None):
    assert response.status_code == status, response.json()
    result = response.json()
    if code is not None:
        assert result["error"]["code"] == code
    return result


def test_http_contract_and_operator_gate(credentials, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("invalid request reached write transaction")

    monkeypatch.setattr("backend.api.write_service.run_write", unexpected)
    with TestClient(create_app()) as client:
        operation = client.get("/openapi.json").json()["paths"]["/api/v1/projects/{id}/transitions"]["post"]
        assert operation["operationId"] == "B29" and operation["security"] == [{"DemoWriteToken": []}]
        assert {"200", "401", "403", "404", "409", "422"} <= set(operation["responses"])
        expect(client.post(url(), json=body()), 401, "UNAUTHENTICATED")
        expect(client.post(url(), json=body(), headers={"Authorization": "Bearer unknown"}), 401, "UNAUTHENTICATED")
        for actor in ("READ", "AGENT"):
            expect(client.post(url(), json=body(), headers=headers(credentials, actor)), 403, "FORBIDDEN")
        expect(client.post(url(), json=body(), headers={"Authorization": credentials["OPERATOR"]}), 422, "INVALID_INPUT")
        for payload in (body("unknown"), body(revision=True), body(revision=MAX_DB_INT+1),
                        dict(body(), reason="  "), dict(body(), actor_id="OTHER")):
            expect(client.post(url(), json=payload, headers=headers(credentials)), 422, "INVALID_INPUT")
        expect(client.post(url(), content='{"to_status":"planning","to_status":"confirmed"}',
                           headers={**headers(credentials), "Content-Type": "application/json"}), 422, "INVALID_INPUT")


COMPLETE = {"video_type": "Synthetic", "budget_krw": 0, "shoot_date": "2026-12-02",
            "location_label": "Synthetic site", "delivery_date": "2026-12-05",
            "deliverable_spec": "Synthetic video"}


def test_required_checks_actual_values():
    assert service.missing_requirements(dict(COMPLETE, missing_fields=["budget_krw"])) == []
    assert service.missing_requirements(dict(COMPLETE, budget_krw=None,
                                               location_label=" ", missing_fields=[])) == ["budget_krw", "location_label"]
    for changes in ({"budget_krw": True}, {"shoot_date": "20261202"}, {"delivery_date": 1}):
        with pytest.raises(ApiError) as failure:
            service.missing_requirements(dict(COMPLETE, **changes))
        assert failure.value.status == 409


@pytest.mark.parametrize(("start", "target", "missing"), [
    ("inquiry", "needs_info", True), ("inquiry", "planning", False), ("needs_info", "planning", False),
])
def test_allowed_transition_uses_audit_and_single_update(monkeypatch, start, target, missing):
    stored: dict[str, object] = {**COMPLETE, "missing_fields": ["budget_krw"] if not missing else []}
    if missing:
        stored["budget_krw"] = None
    project = dict(project_id="PRJ-001", client_id="CLI-001", project_family_id="FAM",
                   title="Test", status=start, revision=1, requirements_json=stored, synthetic=True)
    updates, history = [], []

    class FakeDB:
        def execute(self, statement):
            assert statement.is_update and statement.table is m.project
            updates.append(statement.compile().params)

    monkeypatch.setattr(service, "require_project", lambda db, key, update: project)
    monkeypatch.setattr(service, "audit", lambda *args: history.append(args))
    result = service.transition_project(FakeDB(), "OPERATOR", "TRACE",
                 ProjectTransition.model_validate(body(target)), "PRJ-001")
    assert (result.status, result.revision) == (target, 2)
    assert len(updates) == len(history) == 1
    assert updates[0]["status"] == target and updates[0]["revision"] == 2
    assert history[0][1:4] == ("OPERATOR", "TRACE", "project.transition")
    assert history[0][-1]["missing_fields"] == (["budget_krw"] if missing else [])
    assert project["revision"] == 1 and project["requirements_json"] == stored


@pytest.mark.parametrize(("start", "target", "revision", "reason", "code"), [
    ("inquiry", "inquiry", 1, None, "INVALID_TRANSITION"),
    ("inquiry", "estimating", 1, None, "INVALID_TRANSITION"),
    ("planning", "estimating", 1, "production_plan_evidence_unavailable", None),
    ("estimating", "awaiting_internal_approval", 1, "project_estimate_required", "INVALID_TRANSITION"),
    ("awaiting_client", "confirmed", 1, None, "INVALID_TRANSITION"),
    ("confirmed", "in_production", 1, "active_contract_required", "INVALID_TRANSITION"),
    ("in_production", "delivered", 1, "active_contract_required", "INVALID_TRANSITION"),
    ("awaiting_payment", "closed", 1, "active_contract_required", "INVALID_TRANSITION"),
    ("closed", "planning", 1, None, "INVALID_TRANSITION"),
    ("cancelled", "inquiry", 1, None, "INVALID_TRANSITION"),
    ("inquiry", "planning", MAX_DB_INT, "project_revision_limit", "INVALID_TRANSITION"),
])
def test_blocked_gates(monkeypatch, start, target, revision, reason, code):
    def locked(db, key, *, update):
        assert update
        return {"project_id": key, "status": start, "revision": revision, "requirements_json": COMPLETE}

    class NoEstimate:
        def scalars(self, statement):
            return self

        def all(self):
            return []

    monkeypatch.setattr(service, "require_project", locked)
    with pytest.raises(ApiError) as failure:
        service.transition_project(NoEstimate(), "OPERATOR", "TRACE",
            ProjectTransition.model_validate(body(target, revision, evidence_id="GENERIC")), "PRJ-001")
    assert failure.value.status == 409
    assert (failure.value.reason, failure.value.code) == (reason, code)


def test_postgres_transition_replay_b07_and_audit(database, credentials):
    engine, client = database
    auth = headers(credentials, "OPERATOR", "b29-once")
    with engine.begin() as db:
        original = db.scalar(select(m.project.c.requirements_json).where(m.project.c.id == "PRJ-001"))
        db.execute(m.project.update().where(m.project.c.id == "PRJ-001")
                   .values(requirements_json=dict(original, budget_krw=None, missing_fields=[])))
        db.execute(m.project.update().where(m.project.c.id == "PRJ-002").values(synthetic=False))
        add(db, m.source, id="TRANSITION-SOURCE", project_id="PRJ-001", uri="synthetic:fixture",
            synthetic=True, title="Test evidence", review_status="synthetic_local")
    expect(client.post(url("MISSING"), json=body(), headers=headers(credentials)), 404, "NOT_FOUND")
    expect(client.post(url("PRJ-002"), json=body(), headers=headers(credentials)), 404, "NOT_FOUND")
    expect(client.post(url(), json=body(), headers=headers(credentials)), 409, "INVALID_TRANSITION")
    expect(client.post(url(), json=body("needs_info", evidence_id="POL-01"),
                       headers=headers(credentials)), 422, "VALIDATION_FAILED")
    payload = body("needs_info", evidence_id="TRANSITION-SOURCE")
    first = expect(client.post(url(), json=payload, headers=auth), 200)
    assert first["data"]["revision"] == 2 and first["data"]["status"] == "needs_info"
    assert first["meta"]["schema_version"] == "1.1"
    assert expect(client.post(url(), json=payload, headers=auth), 200) == first
    expect(client.post(url(), json=dict(payload, reason="Changed"), headers=auth), 409, "IDEMPOTENCY_CONFLICT")
    expect(client.post(url(), json=body(), headers=headers(credentials)), 409, "STALE_VERSION")

    b07 = {"expected_revision": 2, "source_email_id": "EML-001", "requirements": {"budget_krw": 50000}}
    updated = expect(client.patch("/api/v1/projects/PRJ-001/requirements", json=b07,
                                  headers=headers(credentials, "AGENT")), 200)["data"]
    assert updated["revision"] == 3 and updated["status"] == "needs_info"
    result = expect(client.post(url(), json=body(revision=3), headers=headers(credentials)), 200)
    assert result["data"]["status"] == "planning" and result["data"]["revision"] == 4
    rejected = expect(client.post(url(), json=body("estimating", 4, evidence_id="TRANSITION-SOURCE"),
                                headers=headers(credentials)), 409, "REVIEW_REQUIRED")
    assert rejected["error"]["details"]["reason"] == "production_plan_evidence_unavailable"
    for path, revision_payload in (
        ("/api/v1/projects/PRJ-001/estimates", {}),
    ):
        estimate = dict(items=[dict(rate_id="RATE-P-01", rate_version=1, quantity=1, days=1)],
                        fee_bps=1000, tax_bps=1000, evidence_ids=["EXAMPLE"], **revision_payload)
        expect(client.post(path, json=estimate, headers=headers(credentials)), 409, "INVALID_TRANSITION")
    with engine.connect() as db:
        selected = db.execute(select(m.audit_log).where(m.audit_log.c.action == "project.transition")
                              .order_by(m.audit_log.c.occurred_at)).mappings().all()
        assert len(selected) == 2
        assert selected[0]["request_id"] == first["meta"]["request_id"] and selected[0]["actor_id"] == "OPERATOR"
        assert selected[0]["details"]["missing_fields"] == ["budget_krw"]
        assert [(row["details"]["from_status"], row["details"]["to_status"], row["details"]["revision"])
                for row in selected] == [("inquiry", "needs_info", 2), ("needs_info", "planning", 4)]


def test_postgres_competing_revision_and_rollback(database, credentials, monkeypatch):
    engine, client = database
    barrier = Barrier(2)

    def request(index):
        barrier.wait(timeout=5)
        return client.post(url(), json=body(), headers=headers(credentials, key=f"b29-race-{index}"))

    with ThreadPoolExecutor(max_workers=2) as pool:
        replies = list(pool.map(request, (1, 2)))
    assert sorted(r.status_code for r in replies) == [200, 409]
    expect(next(r for r in replies if r.status_code == 409), 409, "STALE_VERSION")
    assert expect(next(r for r in replies if r.status_code == 200), 200)["data"]["revision"] == 2

    def fail(*args, **kwargs):
        raise RuntimeError("Synthetic audit failure")

    with monkeypatch.context() as patch:
        patch.setattr(service, "audit", fail)
        expect(client.post(url("PRJ-003"), json=body(), headers=headers(credentials, key="rollback")),
               500, "INTERNAL_ERROR")
    with engine.connect() as db:
        assert tuple(db.execute(select(m.project.c.status, m.project.c.revision)
                                .where(m.project.c.id == "PRJ-003")).one()) == ("inquiry", 1)
        assert db.scalar(select(func.count()).select_from(m.audit_log)
                         .where(m.audit_log.c.action == "project.transition")) == 1
        assert db.scalar(select(func.count()).select_from(m.idempotency_record)
                         .where(m.idempotency_record.c.key == "rollback")) == 0
    expect(client.post(url("PRJ-003"), json=body(), headers=headers(credentials, key="rollback")), 200)
