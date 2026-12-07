"""Synthetic HTTP integration for Production Plan; writes use the isolated TEST fixture."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import date
from importlib import import_module
import secrets
import json
from pathlib import Path
from threading import Barrier
from typing import TypedDict

from alembic.migration import MigrationContext
from alembic.operations import Operations
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select
import pytest

from backend.api import estimate_write
from backend.db import models as m, plan_tables as t
from backend.main import create_app
from test_be03_write_api import credentials, database, headers
from test_be05_estimate_api import B14, BODY, POL, EstimateItemBody, b15, expect, revise

PID = "PRJ-003"
BASE = "/api/v1"
PLANS = f"{BASE}/projects/{PID}/production-plans"
TRANSITION = f"{BASE}/projects/{PID}/transitions"
REQUIREMENTS = {"video_type": "Synthetic video", "budget_krw": 2000000,
                "shoot_date": "2026-12-05", "delivery_date": "2026-12-08",
                "location_label": "Synthetic studio", "deliverable_spec": "Synthetic clip", "missing_fields": []}


class PlanOptionBody(TypedDict):
    option_id: str
    items: list[EstimateItemBody]
    producer_fee: str
    contingency: str


class PlanReferenceBody(TypedDict):
    ref_id: str
    claim_path: str
    kind: str
    target_id: str


class PlanProducerBody(TypedDict):
    schema_version: str
    decision: str
    can_submit_estimate: bool
    blockers: list[str]
    source_refs: list[str]
    options: list[PlanOptionBody]


class PlanBody(TypedDict):
    expected_project_revision: int
    expected_plan_version: int
    snapshot_id: str
    source_email_ids: list[str]
    source_refs: list[PlanReferenceBody]
    producer_result: PlanProducerBody


def plan_body() -> PlanBody:
    alternatives: list[PlanOptionBody] = [
        {"option_id": name, "items": deepcopy(BODY["items"]), "producer_fee": "not_required",
         "contingency": "not_required"} for name in ("A", "B")]
    alternatives[1]["items"][0]["quantity"] = 1
    refs: list[PlanReferenceBody] = [
        {"ref_id": f"REF-{i}-{j}", "claim_path": f"/options/{i}/items/{j}", "kind": "project", "target_id": PID}
        for i in range(2) for j in range(2)]
    return {"expected_project_revision": 1, "expected_plan_version": 0, "snapshot_id": "SYNTH-SNAPSHOT-1",
            "source_email_ids": [], "source_refs": refs, "producer_result": {
                "schema_version": "p0-synthetic-candidate", "decision": "GO", "can_submit_estimate": False,
                "blockers": [], "source_refs": [ref["ref_id"] for ref in refs], "options": alternatives}}


def setup_plan_project(engine, credentials, monkeypatch):
    monkeypatch.setattr(estimate_write, "pricing_date", lambda: date(2026, 12, 2))
    token = secrets.token_urlsafe(24)
    credentials["APPROVER"] = "Bearer " + token
    monkeypatch.setenv("P2_DEMO_APPROVER_TOKEN", token)
    monkeypatch.setenv("P2_DEMO_APPROVER_PRINCIPAL_ID", "PLAN-APPROVER")
    with engine.begin() as db:
        db.execute(m.principal.insert().values(id="PLAN-APPROVER", kind="human", role="approver", active=True))
        db.execute(m.project.update().where(m.project.c.id == PID)
                   .values(status="planning", requirements_json=REQUIREMENTS, revision=1))


def save_plan(client, auth, payload=None):
    return expect(client.post(PLANS, json=payload or plan_body(), headers=headers(auth, "AGENT")), 201)["data"]


def review_body(saved):
    return dict(expected_project_revision=1, content_hash=saved["content_hash"], selected_option_id="A",
                decision="accepted", reason="Synthetic reviewer selected A",
                cost_exclusions={"contingency": "Fixed synthetic scope",
                                 "producer_fee": "No separate synthetic Producer service"})


def review_path(saved):
    return BASE + "/production-plans/" + saved["plan_version_id"] + "/reviews"


def attach_review(client, auth, saved):
    return expect(client.post(review_path(saved), json=review_body(saved), headers=headers(auth, "APPROVER")),
                  201)["data"]


def transition_body(saved, review):
    return dict(expected_revision=1, to_status="estimating", reason="Synthetic transition",
                plan_version_id=saved["plan_version_id"], plan_review_id=review["review_id"])


def enter_estimating(client, auth, saved, review):
    return expect(client.post(TRANSITION, json=transition_body(saved, review), headers=headers(auth)), 200)


def test_candidate_contract_and_invalid_inputs(credentials):
    from backend.api.plan_schemas import ProducerResult, SavePlan
    from pydantic import ValidationError

    result = SavePlan.model_validate(plan_body()).producer_result
    assert isinstance(result, ProducerResult)
    assert result.can_submit_estimate is False
    for key, value in (("expected_project_revision", True), ("expected_plan_version", "0"), ("actor", "APPROVER")):
        with pytest.raises(ValidationError):
            SavePlan.model_validate(dict(plan_body(), **{key: value}))
    duplicate_json = '{"expected_project_revision": 1,"expected_project_revision": 1}'
    app = create_app()
    with TestClient(app) as client:
        expect(client.post(PLANS, json=plan_body()), 401, "UNAUTHENTICATED")
        expect(client.post(PLANS, content=duplicate_json,
                           headers={**headers(credentials), "Content-Type": "application/json"}), 422, "INVALID_INPUT")
        expect(client.post(f"{BASE}/production-plans/PLANV-FAKE/reviews",
                           json=review_body({"content_hash": "1" * 64}),
                           headers=headers(credentials, "AGENT")), 403, "FORBIDDEN")


@pytest.fixture
def plan_db(database, credentials, monkeypatch):
    engine, client = database
    setup_plan_project(engine, credentials, monkeypatch)
    return engine, client


def test_postgres_plan_review_transition_and_estimate(plan_db, credentials):
    from backend.rag.ingest_policies import ingest
    engine, client = plan_db
    with engine.begin() as db:
        ingest(db)
        db.execute(m.project.update().where(m.project.c.id == PID).values(status="estimating"))
    expect(client.post(B14, json=BODY, headers=headers(credentials)), 409, "REVIEW_REQUIRED")
    with engine.begin() as db:
        db.execute(m.project.update().where(m.project.c.id == PID).values(status="planning"))
    payload = plan_body()
    payload["source_refs"][0].update({"kind": "email", "target_id": "EML-003"})
    payload["source_refs"][1].update({"kind": "rag", "target_id": POL})
    payload["source_email_ids"] = ["EML-003"]
    auth = headers(credentials, "AGENT", key="plan-once")
    saved = expect(client.post(PLANS, json=payload, headers=auth), 201)
    assert expect(client.post(PLANS, json=payload, headers=auth), 201) == saved
    expect(client.post(PLANS, json=dict(payload, snapshot_id="OTHER"), headers=auth), 409, "IDEMPOTENCY_CONFLICT")
    saved = saved["data"]
    detail = expect(client.get(review_path(saved).removesuffix("/reviews"),
                               headers=headers(credentials, "READ")), 200)["data"]
    assert detail["input_current"] and detail["review"] is None
    review = attach_review(client, credentials, saved)
    assert enter_estimating(client, credentials, saved, review)["data"]["revision"] == 2
    changed = deepcopy(BODY)
    changed["items"][0]["quantity"] = 5
    expect(client.post(B14, json=changed, headers=headers(credentials)), 422, "VALIDATION_FAILED")
    quote = expect(client.post(B14, json=BODY, headers=headers(credentials)), 201)["data"]
    assert quote["total_krw"] == 1936000
    expect(client.post(b15(quote["document_version_id"]), json=dict(revise(), items=changed["items"]),
                       headers=headers(credentials)), 422, "VALIDATION_FAILED")
    with engine.connect() as db:
        link = db.execute(select(t.estimate_link)).mappings().one()
        assert (link["review_id"], link["plan_hash"]) == (review["review_id"], saved["content_hash"])


@pytest.mark.parametrize("condition", ["no-go", "policy", "expired", "missing", "email", "requirements", "version", "hash"])
def test_postgres_plan_eligibility_fail_closed(plan_db, credentials, monkeypatch, condition):
    engine, client = plan_db
    payload = plan_body()
    if condition == "no-go":
        payload["producer_result"]["decision"] = "NO-GO"
    if condition == "policy":
        payload["producer_result"]["options"][0]["contingency"] = "unresolved"
    if condition == "missing":
        with engine.begin() as db:
            db.execute(m.project.update().where(m.project.c.id == PID)
                       .values(requirements_json=dict(REQUIREMENTS, budget_krw=None)))
    if condition == "expired":
        with engine.begin() as db:
            rate = db.execute(select(m.rate).where(m.rate.c.id == "RATE-E-01")).mappings().one()
            db.execute(m.rate.insert().values(**dict(rate, id="SHORT-RATE", valid_until=date(2026, 12, 3))))
        for option in payload["producer_result"]["options"]:
            option["items"][1]["rate_id"] = "SHORT-RATE"
    saved = save_plan(client, credentials, payload)
    body = review_body(saved)
    status = 409
    if condition == "hash":
        body["content_hash"] = "0" * 64
    if condition == "expired":
        monkeypatch.setattr(estimate_write, "pricing_date", lambda: date(2026, 12, 29))
        status = 422
    if condition == "email":
        expect(client.post(BASE + "/emails", json=dict(project_id=PID, sender="test@example.invalid",
                     source_message_id="PLAN-NEW-EMAIL", subject="Synthetic", body="Synthetic"),
                     headers=headers(credentials)), 201)
    if condition == "requirements":
        with engine.begin() as db:
            db.execute(m.project.update().where(m.project.c.id == PID)
                       .values(revision=2, requirements_json=dict(REQUIREMENTS, budget_krw=1000000)))
    if condition == "version":
        review = attach_review(client, credentials, saved)
        save_plan(client, credentials, dict(payload, expected_plan_version=1, snapshot_id="SECOND"))
        expect(client.post(TRANSITION, json=transition_body(saved, review), headers=headers(credentials)),
               409, "STALE_VERSION")
    expect(client.post(review_path(saved), json=body, headers=headers(credentials, "APPROVER")), status)


def test_postgres_refs_and_save_race(plan_db, credentials):
    _, client = plan_db
    for kind, value in (("project", "PRJ-002"), ("email", "UNKNOWN"), ("rag", "UNKNOWN")):
        invalid = plan_body()
        invalid["source_refs"][0].update({"kind": kind, "target_id": value})
        expect(client.post(PLANS, json=invalid, headers=headers(credentials)), 422, "VALIDATION_FAILED")
    gate = Barrier(2)
    def submit(_):
        gate.wait(timeout=5)
        return client.post(PLANS, json=plan_body(), headers=headers(credentials))
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(submit, range(2)))
    assert sorted(r.status_code for r in responses) == [201, 409]
    saved = next(r.json()["data"] for r in responses if r.status_code == 201)
    review_gate = Barrier(2)
    def decide(_):
        review_gate.wait(timeout=5)
        return client.post(review_path(saved), json=review_body(saved),
                           headers=headers(credentials, "APPROVER"))
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(decide, range(2)))
    assert sorted(r.status_code for r in responses) == [201, 409]
    review = next(r.json()["data"] for r in responses if r.status_code == 201)
    transition_gate = Barrier(2)
    def transition(_):
        transition_gate.wait(timeout=5)
        return client.post(TRANSITION, json=transition_body(saved, review), headers=headers(credentials))
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(transition, range(2)))
    assert sorted(r.status_code for r in responses) == [200, 409]


def test_postgres_plan_migration_roundtrip_and_save_rollback(plan_db, credentials, monkeypatch):
    from backend.api import plan_service
    engine, client = plan_db
    migration = import_module("backend.migrations.versions.0003_production_plan")
    with engine.begin() as db, Operations.context(MigrationContext.configure(db)):
        migration.downgrade()
        assert not set(table.name for table in t.PLAN_TABLES) & set(inspect(db).get_table_names())
        migration.upgrade()
        assert set(table.name for table in t.PLAN_TABLES) <= set(inspect(db).get_table_names())

    def fail_audit(*args, **kwargs):
        raise RuntimeError("Synthetic rollback fixture")

    auth = headers(credentials, key="retry")
    with monkeypatch.context() as patch:
        patch.setattr(plan_service, "audit", fail_audit)
        expect(client.post(PLANS, json=plan_body(), headers=auth), 500, "INTERNAL_ERROR")
    with engine.connect() as db:
        assert db.execute(select(t.plan)).all() == []
        assert db.execute(select(t.evidence)).all() == []
    expect(client.post(PLANS, json=plan_body(), headers=auth), 201)


def test_postgres_tcp_workflow(plan_db, credentials):
    """Exercise the candidate workflow through a loopback-only Uvicorn server."""
    from socket import socket
    from threading import Thread
    from time import monotonic, sleep

    import httpx
    import uvicorn

    from backend.rag.ingest_policies import ingest

    engine, _ = plan_db
    with engine.begin() as db:
        ingest(db)
    with socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(create_app(), access_log=False, log_level="critical"))
        worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        worker.start()
        try:
            deadline = monotonic() + 5
            while not server.started and worker.is_alive() and monotonic() < deadline:
                sleep(0.02)
            assert server.started
            with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=5, trust_env=False) as client:
                saved = save_plan(client, credentials)
                review = attach_review(client, credentials, saved)
                enter_estimating(client, credentials, saved, review)
                estimate = expect(client.post(B14, json=BODY, headers=headers(credentials)), 201)["data"]
                modified = expect(client.post(b15(estimate["document_version_id"]), json=revise(),
                                              headers=headers(credentials)), 201)["data"]
                assert modified["total_krw"] == estimate["total_krw"] == 1936000
                assert modified["target_version"] == 2
        finally:
            server.should_exit = True
            worker.join(timeout=8)
        assert not worker.is_alive()

PREVIEW_CASES = json.loads(Path(__file__).with_name("producer-v0.1-preview-expected.json")
                           .read_text(encoding="utf-8"))["cases"]


@pytest.mark.parametrize("case", PREVIEW_CASES, ids=lambda case: case["case_id"])
def test_producer_preview_roundtrip_and_block(case, plan_db, credentials):
    engine, client = plan_db
    payload = case["request"]
    original = payload["producer_result"]
    project = original["project_id"]
    with engine.begin() as db:
        values = dict(status="planning", revision=original["project_revision"], requirements_json=REQUIREMENTS)
        if db.scalar(select(m.project.c.id).where(m.project.c.id == project)) is None:
            # Supply only the route owner in this isolated schema. Registry IDs remain mock inputs.
            db.execute(m.project.insert().values(id=project, client_id="CLI-001",
                       project_family_id="PRODUCER-TEST-FAMILY", title="Synthetic preview host",
                       synthetic=True, **values))
        else:
            db.execute(m.project.update().where(m.project.c.id == project).values(**values))
    response = client.post(f"{BASE}/projects/{project}/production-plans", json=payload,
                           headers=headers(credentials, "AGENT"))
    saved = expect(response, 201)["data"]
    detail = expect(client.get(review_path(saved).removesuffix("/reviews"),
                               headers=headers(credentials, "READ")), 200)["data"]
    assert detail["producer_result"] == original
    assert detail["source_registry"] == payload["source_registry"]
    blockers = detail["producer_diagnostics"]["blockers"]
    assert "contingency_policy_pending" in blockers and "producer_fee_policy_pending" in blockers
    if original["decision"] != "GO":
        assert "producer_decision_blocked" in blockers
    if any(ref["review_status"] == "mock_only" for ref in payload["source_registry"]):
        assert "mock_evidence_not_live" in blockers
    attempt = dict(review_body(saved), expected_project_revision=original["project_revision"])
    rejected = expect(client.post(review_path(saved), json=attempt, headers=headers(credentials, "APPROVER")),
                      409, "REVIEW_REQUIRED")
    assert rejected["error"]["details"]["reason"] == "producer_preview_review_required"
    with engine.connect() as db:
        assert db.execute(select(t.review)).all() == []
        assert db.execute(select(t.estimate_link)).all() == []


def test_postgres_candidate_requires_human_exclusion_reasons(plan_db, credentials):
    engine, client = plan_db
    saved = save_plan(client, credentials)
    incomplete = review_body(saved)
    incomplete.pop("cost_exclusions")
    rejected = expect(client.post(review_path(saved), json=incomplete,
                                  headers=headers(credentials, "APPROVER")), 422, "VALIDATION_FAILED")
    assert rejected["error"]["details"]["reason"] == "explicit_cost_exclusions_required"
    attach_review(client, credentials, saved)
    with engine.connect() as db:
        assert db.execute(select(t.review.c.review_context)).scalar_one()["cost_exclusions"] == (
            review_body(saved)["cost_exclusions"])
