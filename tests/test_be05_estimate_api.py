"""API contract checks and isolated TEST PostgreSQL estimate scenarios."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier
from typing import TypedDict

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from backend.api import estimate_write as service
from backend.api.estimate_schemas import CreateEstimate
from backend.db import models as m
from backend.db.hashing import content_hash
from backend.finance.estimate import MAX_DB_INT
from backend.main import create_app
from backend.rag.policy_documents import load_policies
from backend.rag.ingest_policies import ingest
from test_be02_postgresql import add, contract
from test_be03_write_api import credentials, database, headers

POL = load_policies()["POL-01"].chunk_id
MISC = load_policies()["POL-03"].chunk_id

class EstimateItemBody(TypedDict):
    rate_id: str
    rate_version: int
    quantity: int
    days: int


class EstimateBody(TypedDict):
    items: list[EstimateItemBody]
    fee_bps: int
    tax_bps: int
    evidence_ids: list[str]


B14 = "/api/v1/projects/PRJ-003/estimates"
BODY: EstimateBody = {"items": [
    {"rate_id": "RATE-P-03", "rate_version": 1, "quantity": 2, "days": 1},
    {"rate_id": "RATE-E-01", "rate_version": 1, "quantity": 2, "days": 1}],
    "fee_bps": 1000, "tax_bps": 1000, "evidence_ids": [POL]}


def b15(document):
    return f"/api/v1/estimates/{document}/versions"


def revise():
    return dict(BODY, expected_target_version=1, change_reason="Synthetic scope revision")


def expect(response, status, code=None):
    assert response.status_code == status, response.json()
    if code:
        assert response.json()["error"]["code"] == code
    return response.json()


def test_openapi_and_permissions(credentials):
    app = create_app()
    with TestClient(app) as client:
        for path, op in (("/api/v1/projects/{id}/estimates", "B14"),
                         ("/api/v1/estimates/{id}/versions", "B15")):
            spec = app.openapi()["paths"][path]["post"]
            assert spec["operationId"] == op and spec["security"] == [{"DemoWriteToken": []}]
            assert {"201", "401", "403", "404", "409", "422", "503"} <= spec["responses"].keys()
        for url, body in ((B14, BODY), (b15("DOC-EXAMPLE"), revise())):
            expect(client.post(url, json=body), 401, "UNAUTHENTICATED")
            expect(client.post(url, json=body, headers={"Authorization": "Bearer invalid"}), 401, "UNAUTHENTICATED")
            expect(client.post(url, json=body, headers=headers(credentials, "READ")), 403, "FORBIDDEN")
            expect(client.post(url, json=body, headers={"Authorization": credentials["AGENT"]}), 422, "INVALID_INPUT")


@pytest.mark.parametrize("bad", [-1, True, 1.5, 1.0, "1"])
def test_http_strict_input(credentials, bad):
    with TestClient(create_app()) as client:
        for field in ("quantity", "days", "rate_version"):
            item = dict(BODY["items"][0], **{field: bad})
            expect(client.post(B14, json=dict(BODY, items=[item]), headers=headers(credentials)), 422, "INVALID_INPUT")
        for field in ("fee_bps", "tax_bps"):
            expect(client.post(B14, json=dict(BODY, **{field: bad}), headers=headers(credentials)), 422, "INVALID_INPUT")
        expect(client.post(b15("DOC-EXAMPLE"), json=dict(revise(), expected_target_version=bad),
                           headers=headers(credentials)), 422, "INVALID_INPUT")


def test_client_prices_actor_and_duplicate_json_rejected(credentials, monkeypatch):
    def unexpected(*args):
        pytest.fail("invalid body reached a database operation")

    monkeypatch.setattr("backend.api.write_service.run_write", unexpected)
    with TestClient(create_app()) as client:
        for field in ("unit_price_krw", "amount_krw"):
            body = dict(BODY, items=[dict(BODY["items"][0], **{field: 1})])
            expect(client.post(B14, json=body, headers=headers(credentials)), 422, "INVALID_INPUT")
        for field in ("total_krw", "actor"):
            expect(client.post(B14, json=dict(BODY, **{field: 1}), headers=headers(credentials)), 422, "INVALID_INPUT")
        expect(client.post(B14, json=dict(BODY, evidence_ids=[]), headers=headers(credentials)), 422, "INVALID_INPUT")
        expect(client.post(B14, content='{"fee_bps":1000,"fee_bps":1}', headers={
            **headers(credentials), "Content-Type": "application/json"}), 422, "INVALID_INPUT")


def test_expired_demo_policy_is_blocked_before_db(monkeypatch):
    monkeypatch.setattr(service, "pricing_date", lambda: date(2027, 1, 1))
    with pytest.raises(service.ApiError) as error:
        service.persist(None, "TEST", "TEST", CreateEstimate.model_validate(BODY), "PRJ-003", "EST-T", 1)
    assert error.value.status == 422 and error.value.reason == "demo_policy_outside_validity"


@pytest.fixture
def estimate_db(database, monkeypatch, credentials, request):
    engine, client = database
    monkeypatch.setattr(service, "pricing_date", lambda: date(2026, 12, 2))
    from test_production_plan import attach_review, enter_estimating, setup_plan_project, save_plan, plan_body
    setup_plan_project(engine, credentials, monkeypatch)
    with engine.begin() as db:
        assert ingest(db) == {"inserted": 5, "unchanged": 0}
        assert ingest(db) == {"inserted": 0, "unchanged": 5}
        for name, owner, status in (("CROSS", "PRJ-002", "synthetic_local"), ("UNREVIEWED", None, "pending")):
            add(db, m.source, id=name, project_id=owner, uri=f"synthetic:{name}", synthetic=True, title=name,
                source_hash="a"*64, review_status=status)
            add(db, m.chunk, id=name, source_id=name, source_hash="a"*64, ordinal=1, text="Synthetic fixture")
        rate = dict(db.execute(select(m.rate).where(m.rate.c.id == "RATE-E-01")).mappings().one())
        for updates in ({"id": "EXPIRED", "valid_until": date(2026, 12, 1)},
                        {"id": "NON-SYNTH", "synthetic": False}):
            add(db, m.rate, **dict(rate, **updates))
        plan = plan_body()
        if getattr(request, "param", None) == "short-rate":
            add(db, m.rate, id="RATE-TODAY", version=1, kind="crew", name="Synthetic",
                unit="day", unit_price_krw=100000, valid_from=date(2026, 12, 1),
                valid_until=date(2026, 12, 2), currency="KRW", synthetic=True)
            plan["producer_result"]["options"][0]["items"] = [
                {"rate_id": "RATE-TODAY", "rate_version": 1, "quantity": 1, "days": 1}]
            plan["source_refs"] = [ref for ref in plan["source_refs"] if ref["claim_path"] != "/options/0/items/1"]
            plan["producer_result"]["source_refs"] = [ref["ref_id"] for ref in plan["source_refs"]]
    saved = save_plan(client, credentials, plan)
    review = attach_review(client, credentials, saved)
    enter_estimating(client, credentials, saved, review)
    return engine, client


def fields(db, table, where):
    return db.execute(select(table).where(where)).mappings().one()


def test_postgres_create_revise_roundtrip_and_race(estimate_db, credentials):
    engine, client = estimate_db
    request_headers = headers(credentials, "AGENT", key="once")
    created = expect(client.post(B14, json=BODY, headers=request_headers), 201)
    assert expect(client.post(B14, json=BODY, headers=request_headers), 201) == created
    changed = dict(BODY, items=[dict(BODY["items"][0], quantity=3)])
    expect(client.post(B14, json=changed, headers=request_headers), 409, "IDEMPOTENCY_CONFLICT")
    first = created["data"]
    key = first["document_version_id"]
    assert tuple(first[k] for k in ("subtotal_krw", "fee_krw", "taxable_krw", "tax_krw", "total_krw")) == (
        1600000, 160000, 1760000, 176000, 1936000)
    read = headers(credentials, "READ")
    detail = expect(client.get("/api/v1/estimates/" + key, headers=read), 200)["data"]
    assert [row["unit_price_krw"] for row in detail["items"]] == [600000, 200000]
    assert detail["evidence_refs"][0]["claim"] == "reference_only"
    canonical = {k: v for k, v in detail.items() if k not in ("created_at", "materialization_status", "content_hash")}
    for ref in canonical["evidence_refs"]:
        ref["source_hash"] = canonical["scope"]["evidence_source_hashes"][ref["chunk_id"]]
    assert first["content_hash"] == content_hash(canonical)
    with engine.begin() as db:
        add(db, m.validation, id="EST-VALID", document_version_id=key, content_hash=first["content_hash"],
            result="passed", rule_version="fixture", errors_json=[])
        add(db, m.approval, id="EST-APP", document_version_id=key, validation_id="EST-VALID",
            target_type="ESTIMATE", target_id=first["target_id"], target_version=1, content_hash=first["content_hash"],
            approval_status="pending", requested_by="synthetic-test")
        old_doc = fields(db, m.document_version, m.document_version.c.id == key)
        old_approval = fields(db, m.approval, m.approval.c.id == "EST-APP")
        audit = fields(db, m.audit_log, m.audit_log.c.target_id == key)
        assert audit["actor_id"] == "AGENT" and audit["request_id"] == created["meta"]["request_id"]
        assert audit["details"]["content_hash"] == first["content_hash"]

    gate = Barrier(2)

    def worker(index):
        gate.wait(timeout=5)
        return client.post(b15(key), json=revise(), headers=headers(credentials, key=f"revise-{index}"))

    with ThreadPoolExecutor(max_workers=2) as pool:
        replies = list(pool.map(worker, (1, 2)))
    success = next(reply for reply in replies if reply.status_code == 201)
    expect(next(reply for reply in replies if reply.status_code != 201), 409, "STALE_VERSION")
    new = success.json()["data"]
    assert new["target_id"] == first["target_id"] and new["target_version"] == 2 and new["status"] == "draft"
    expect(client.post(b15(key), json=revise(), headers=headers(credentials)), 409, "STALE_VERSION")
    collection = expect(client.get(B14, headers=read), 200)["data"]["items"]
    assert {row["document_version_id"] for row in collection} == {key, new["document_version_id"]}
    new_detail = expect(client.get("/api/v1/estimates/" + new["document_version_id"], headers=read), 200)["data"]
    assert new_detail["scope"]["change_reason"] == revise()["change_reason"]
    with engine.connect() as db:
        assert fields(db, m.document_version, m.document_version.c.id == key) == old_doc
        assert fields(db, m.approval, m.approval.c.id == "EST-APP") == old_approval
        assert db.scalar(select(func.count()).select_from(m.approval)) == 1
        assert db.scalar(select(m.project.c.revision).where(m.project.c.id == "PRJ-003")) == 2


def test_postgres_domain_failures_and_partial_write_rollback(estimate_db, credentials, monkeypatch):
    engine, client = estimate_db
    cases = [dict(BODY, items=[dict(BODY["items"][0], rate_id=key)])
             for key in ("MISSING", "EXPIRED", "NON-SYNTH")]
    cases += [dict(BODY, items=[dict(BODY["items"][0], **updates)]) for updates in
              ({"rate_version": 99}, {"quantity": MAX_DB_INT, "days": MAX_DB_INT})]
    cases += [dict(BODY, evidence_ids=refs) for refs in
              (["MISSING"], [POL, "CROSS"], [POL, "UNREVIEWED"],
               [MISC], [POL, POL])]
    cases.extend((dict(BODY, fee_bps=500), dict(BODY, tax_bps=0)))
    for body in cases:
        expect(client.post(B14, json=body, headers=headers(credentials)), 422, "VALIDATION_FAILED")
    expect(client.post(b15("MISSING"), json=revise(), headers=headers(credentials)), 404, "NOT_FOUND")
    expect(client.post(B14.replace("PRJ-003", "PRJ-001"), json=BODY, headers=headers(credentials)),
           409, "INVALID_TRANSITION")

    with engine.connect() as db:
        baseline = {table: db.scalar(select(func.count()).select_from(table))
                    for table in (m.audit_log, m.idempotency_record)}
    def fail_audit(*args, **kwargs):
        raise RuntimeError("Synthetic failure before transaction commit")

    with monkeypatch.context() as patch:
        patch.setattr(service, "audit", fail_audit)
        expect(client.post(B14, json=BODY, headers=headers(credentials, key="retry")), 500, "INTERNAL_ERROR")
    with engine.connect() as db:
        for table in (m.document_version, m.estimate, m.estimate_item, m.evidence_link, m.audit_log, m.idempotency_record):
            assert db.scalar(select(func.count()).select_from(table)) == baseline.get(table, 0)
    expect(client.post(B14, json=BODY, headers=headers(credentials, key="retry")), 201)
    with engine.begin() as db:
        contract(db, "CONTRACT-ALREADY")
    expect(client.post(B14, json=BODY, headers=headers(credentials)), 409, "INVALID_TRANSITION")


def test_postgres_policy_text_tampering(estimate_db, credentials):
    engine, client = estimate_db
    with engine.begin() as db:
        db.execute(m.chunk.update().where(m.chunk.c.id == POL).values(text="Fake text with correct source hash"))
    expect(client.post(B14, json=BODY, headers=headers(credentials)), 422, "VALIDATION_FAILED")
    with engine.connect() as db:
        assert db.scalar(select(func.count()).select_from(m.document_version)) == 0
    with engine.begin() as db:
        db.execute(m.chunk.update().where(m.chunk.c.id == POL).values(text=load_policies()["POL-01"].text))
    data = expect(client.post(B14, json=BODY, headers=headers(credentials)), 201)["data"]
    detail = expect(client.get("/api/v1/estimates/" + data["document_version_id"],
                               headers=headers(credentials, "READ")), 200)["data"]
    assert detail["scope"]["evidence_text_hashes"][POL] == load_policies()["POL-01"].text_hash
    with engine.begin() as db:
        db.execute(m.chunk.update().where(m.chunk.c.id == POL).values(text="Changed after creation"))
    expect(client.post(b15(data["document_version_id"]), json=revise(), headers=headers(credentials)),
           422, "VALIDATION_FAILED")


def test_postgres_ingest_conflict_rollback(database):
    engine, _ = database
    from backend.rag.policy_documents import PolicyError
    doc = load_policies()["POL-05"]
    with engine.begin() as db:
        add(db, m.chunk, **dict(doc.row(), text="Wrong existing text"))
    with pytest.raises(PolicyError):
        with engine.begin() as db:
            ingest(db)
    with engine.connect() as db:
        assert db.scalar(select(func.count()).select_from(m.chunk)) == 1
