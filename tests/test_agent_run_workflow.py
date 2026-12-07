"""Candidate Run/Event contract and isolated PostgreSQL HTTP scenarios."""
from datetime import UTC, datetime
import json
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.api import run_service
from backend.db import models as m
from backend.main import create_app
from test_be03_approval_api import approver, check, decide, post, register_approver, request, validate
from test_be03_write_api import DRAFT, credentials, database, headers
from test_customer_workflow import http_client
from test_invoice_workflow import simultaneous
from test_production_plan import plan_body, plan_db

RUNS = "/agent-runs"
INITIAL = dict(project_id="PRJ-001", workflow="intake", mode="demo", prompt_version="communication-0.3")
EVENT = dict(sequence=1, stage="calculate", event_type="tool_result", tool_name="POST /email-drafts",
             result_code="CREATED", evidence_ids=["EML-001"])


def update(client, auth, key, revision, status, *, idem="update-run", **fields):
    return client.patch("/api/v1" + RUNS + "/" + key,
                        headers={**auth, "Idempotency-Key": idem},
                        json=dict(expected_revision=revision, status=status, **fields))


def run_created(client, agent, *, project="PRJ-001", idem=None):
    return check(post(client, agent, RUNS, dict(INITIAL, project_id=project), idem), 201)["data"]["run_id"]


def event(client, agent, key, payload=None, idem=None):
    return post(client, agent, RUNS + "/" + key + "/events", EVENT if payload is None else payload, idem)


def get_run(client, reader, key):
    return client.get("/api/v1" + RUNS + "/" + key, headers=reader)


def test_agent_run_candidate_preserves_v013_and_roles(credentials, approver):
    app = create_app()
    schema = app.openapi()
    old = json.loads((Path(__file__).resolve().parents[1] / "docs/openapi-v0.13-candidate.json")
                     .read_text(encoding="utf-8"))
    for path, methods in old["paths"].items():
        assert all(schema["paths"][path][verb] == spec for verb, spec in methods.items())
    for section, entries in old["components"].items():
        assert all(schema["components"][section][key] == value for key, value in entries.items())
    assert sum(map(len, schema["paths"].values())) == 46
    assert {spec["operationId"] for methods in schema["paths"].values() for spec in methods.values()
            if spec["operationId"].startswith("B")} == {f"B{i:02}" for i in range(1, 42)}

    with TestClient(app) as client:
        for verb, path, number in (("post", RUNS, "B35"), ("post", RUNS+"/{id}/events", "B36"),
                                   ("patch", RUNS+"/{id}", "B37"), ("get", RUNS, "B38"),
                                   ("get", RUNS+"/{id}", "B39")):
            spec = schema["paths"]["/api/v1" + path][verb]
            assert spec["operationId"] == number and spec["x-contract-status"] == "candidate"
            assert spec["security"] == [{"DemoReadToken" if verb == "get" else "DemoWriteToken": []}]
        agent = headers(credentials, "AGENT")
        for auth, status in (({}, 401), (headers(credentials, "READ"), 403),
                             (headers(credentials), 403), (approver, 403)):
            check(post(client, auth, RUNS, INITIAL), status)
            check(event(client, auth, "RUN-EXAMPLE"), status)
            check(update(client, auth, "RUN-EXAMPLE", 1, "running"), status)
        for delta in ({"workflow": "unknown"}, {"mode": "auto"}, {"prompt_version": "actual@example.invalid"},
                      {"prompt_version": credentials["AGENT"].split()[1]}):
            check(post(client, agent, RUNS, dict(INITIAL, **delta)), 422, "INVALID_INPUT")
        for changes in ({"sequence": True}, {"sequence": 0}, {"sequence": "1"},
                        {"stage": "private input text"}, {"event_type": "sk-example-secret"},
                        {"tool_name": "https://example.invalid/?key=secret"},
                        {"tool_name": "POST /email-drafts?token=value"},
                        {"result_code": credentials["AGENT"].split()[1]},
                        {"evidence_ids": ["EML-001", "EML-001"]}, {"raw_input": "fixture"}):
            check(event(client, agent, "RUN-EXAMPLE", dict(EVENT, **changes)), 422, "INVALID_INPUT")
        check(update(client, agent, "RUN-EXAMPLE", 1, "needs_review"), 422, "INVALID_INPUT")
        check(client.get("/api/v1" + RUNS, headers=agent), 401, "UNAUTHENTICATED")
        check(client.get("/api/v1" + RUNS, headers=headers(credentials, "READ"), params={"status": "done"}),
              422, "VALIDATION_ERROR")


def test_postgres_loopback_run_with_document_and_approval_receipts(database, credentials, approver):
    engine, _ = database
    register_approver(engine)
    agent, read = headers(credentials, "AGENT"), headers(credentials, "READ")
    with http_client() as client:
        initial = check(post(client, agent, RUNS, INITIAL, "new-run"), 201)
        assert check(post(client, agent, RUNS, INITIAL, "new-run"), 201) == initial
        assert initial["data"]["status"] == "queued" and initial["data"]["revision"] == 1
        key = initial["data"]["run_id"]
        check(event(client, agent, key), 409, "INVALID_TRANSITION")
        check(update(client, agent, key, 1, "running"), 200)
        unlinked = check(post(client, agent, "/email-drafts", DRAFT), 201)["data"]
        receipt = check(post(client, agent, "/email-drafts", DRAFT, f"run:{key}:draft"), 201)
        assert check(post(client, agent, "/email-drafts", DRAFT, f"run:{key}:draft"), 201) == receipt
        doc = receipt["data"]
        registered = check(event(client, agent, key, idem="draft-event"), 201)
        assert check(event(client, agent, key, idem="draft-event"), 201) == registered
        valid = validate(client, agent, doc)
        pending = check(request(client, agent, doc, valid, f"run:{key}:approval"), 201)["data"]
        check(event(client, agent, key, dict(EVENT, sequence=2, stage="approval_request",
              tool_name="POST /approvals", result_code="WAITING_HUMAN")), 201)
        waiting = check(update(client, agent, key, 2, "waiting_human", idem="waiting"), 200)["data"]
        assert (waiting["status"], waiting["revision"], waiting["prompt_version"]) == (
            "waiting_human", 3, INITIAL["prompt_version"])
        check(decide(client, agent, doc, pending), 403, "FORBIDDEN")
        before = snapshot(engine)
        detail = check(get_run(client, read, key), 200)["data"]
        assert detail["run"] == waiting
        assert detail["output_refs_status"] == "verified_only"
        assert detail["output_refs"] == [dict(document_version_id=doc["document_version_id"],
            approval_id=pending["approval_id"], plan_version_id=None)]
        assert unlinked["document_version_id"] != detail["output_refs"][0]["document_version_id"]
        assert [row["sequence"] for row in detail["events"]] == [1, 2]
        assert detail["events"][0]["evidence_ids"] == ["EML-001"]
        listed = check(client.get("/api/v1"+RUNS, headers=read,
                                  params={"project_id": "PRJ-001", "status": "waiting_human"}), 200)["data"]
        assert listed["items"] == [waiting]
        check(get_run(client, read, key), 200)
        assert snapshot(engine) == before
        with engine.connect() as db:
            assert db.scalar(select(m.approval.c.approval_status)) == "pending"
            assert db.scalar(select(m.project.c.status).where(m.project.c.id == "PRJ-001")) == "inquiry"


def snapshot(engine):
    with engine.connect() as db:
        tables = (m.agent_run, m.agent_event, m.audit_log, m.document_version, m.approval, m.project)
        return [db.execute(select(table).order_by(*table.primary_key.columns)).all() for table in tables]


def test_postgres_sequence_scope_legacy_and_closed_reads(database, credentials, monkeypatch):
    engine, client = database
    agent, reader = headers(credentials, "AGENT"), headers(credentials, "READ")
    check(post(client, agent, RUNS, dict(INITIAL, mode="live")), 501, "FEATURE_DISABLED")
    check(post(client, agent, RUNS, dict(INITIAL, project_id="PRJ-UNKNOWN")), 404, "NOT_FOUND")
    check(event(client, agent, "RUN-UNKNOWN"), 404, "NOT_FOUND")
    check(update(client, agent, "RUN-UNKNOWN", 1, "running"), 404, "NOT_FOUND")
    check(get_run(client, reader, "RUN-UNKNOWN"), 404, "NOT_FOUND")
    key = run_created(client, agent, idem="scope-run")
    check(post(client, agent, RUNS, dict(INITIAL, workflow="invoice_draft"), "scope-run"), 409,
          "IDEMPOTENCY_CONFLICT")
    check(update(client, agent, key, 1, "succeeded"), 409, "INVALID_TRANSITION")
    check(update(client, agent, key, 1, "running"), 200)
    check(update(client, agent, key, 1, "failed", idem="stale"), 409, "STALE_VERSION")
    check(event(client, agent, key, dict(EVENT, sequence=2)), 409, "INVALID_TRANSITION")
    for evidence in ("EML-002", "UNKNOWN", "DOC-NONEXISTENT", "APR-NONEXISTENT"):
        check(event(client, agent, key, dict(EVENT, evidence_ids=[evidence])), 422, "VALIDATION_FAILED")
    with engine.begin() as db:
        db.execute(m.principal.insert().values(id="OTHER-AGENT", kind="agent", role="agent", active=True))
        db.execute(m.agent_run.insert().values(id="LEGACY-1", status="waiting_human", revision=2, **INITIAL))
    with monkeypatch.context() as patch:
        patch.setenv("P2_DEMO_AGENT_PRINCIPAL_ID", "OTHER-AGENT")
        check(event(client, agent, key), 403, "FORBIDDEN")
        check(update(client, agent, key, 2, "failed"), 403, "FORBIDDEN")
    check(event(client, agent, key, idem="one"), 201)
    check(event(client, agent, key), 409, "DUPLICATE_RESOURCE")
    check(event(client, agent, key, dict(EVENT, result_code="CHANGED"), "one"), 409, "IDEMPOTENCY_CONFLICT")
    old = check(get_run(client, reader, "LEGACY-1"), 200)["data"]
    assert old["output_refs"] is None and old["output_refs_status"] == "REVIEW_REQUIRED"

    first = check(client.get("/api/v1" + RUNS, headers=reader,
                             params={"project_id": "PRJ-001", "limit": 1}), 200)["data"]
    cursor = first["next_cursor"]
    assert cursor
    second = check(client.get("/api/v1" + RUNS, headers=reader,
                              params={"project_id": "PRJ-001", "limit": 1, "cursor": cursor}), 200)["data"]
    assert second["items"][0]["run_id"] != first["items"][0]["run_id"] and second["next_cursor"] is None
    check(client.get("/api/v1" + RUNS, headers=reader, params={"cursor": cursor, "status": "running"}),
          422, "VALIDATION_ERROR")
    with engine.begin() as db:
        db.execute(m.project.update().where(m.project.c.id == "PRJ-001").values(status="closed"))
    check(get_run(client, reader, key), 200)
    check(post(client, agent, RUNS, INITIAL), 409, "INVALID_TRANSITION")
    check(event(client, agent, key, dict(EVENT, sequence=2)), 409, "INVALID_TRANSITION")
    check(update(client, agent, key, 2, "failed", idem="closed"), 409, "INVALID_TRANSITION")


def test_postgres_run_concurrency_rollback_and_terminal_state(database, credentials, monkeypatch):
    engine, client = database
    agent, reader = headers(credentials, "AGENT"), headers(credentials, "READ")

    def fail(*args):
        raise RuntimeError("Synthetic run audit failure")

    with monkeypatch.context() as patch:
        patch.setattr(run_service, "audit", fail)
        check(post(client, agent, RUNS, INITIAL, "rollback-create"), 500, "INTERNAL_ERROR")
    with engine.connect() as db:
        assert db.execute(select(m.agent_run)).all() == []
        assert db.execute(select(m.audit_log)).all() == []
    key = run_created(client, agent, idem="rollback-create")
    check(update(client, agent, key, 1, "running"), 200)
    before = snapshot(engine)
    with monkeypatch.context() as patch:
        patch.setattr(run_service, "audit", fail)
        check(event(client, agent, key, idem="event-a"), 500, "INTERNAL_ERROR")
        check(update(client, agent, key, 2, "failed", idem="fail-a", error_code="TOOL_FAILED"),
              500, "INTERNAL_ERROR")
    assert snapshot(engine) == before
    events = simultaneous(lambda idem: event(client, agent, key, idem=idem), ("event-a", "event-b"))
    assert sorted(result.status_code for result in events) == [201, 409]
    check(next(result for result in events if result.status_code == 409), 409, "DUPLICATE_RESOURCE")
    results = simultaneous(lambda idem: update(client, agent, key, 2, "failed", idem=idem,
                           error_code="TOOL_FAILED"), ("fail-a", "fail-b"))
    assert sorted(result.status_code for result in results) == [200, 409]
    check(next(result for result in results if result.status_code == 409), 409, "STALE_VERSION")
    check(update(client, agent, key, 3, "succeeded", idem="terminal"), 409, "INVALID_TRANSITION")
    check(event(client, agent, key, dict(EVENT, sequence=2)), 409, "INVALID_TRANSITION")
    fetched = check(get_run(client, reader, key), 200)["data"]
    assert len(fetched["events"]) == 1
    assert fetched["run"]["error_code"] == "TOOL_FAILED" and fetched["run"]["status"] == "failed"
    with engine.connect() as db:
        assert db.execute(select(m.agent_event.c.sequence)).scalars().all() == [1]
        assert db.scalar(select(m.project.c.status).where(m.project.c.id == "PRJ-001")) == "inquiry"


def test_postgres_output_scope_and_unverifiable_reference(database, credentials):
    engine, client = database
    agent, reader = headers(credentials, "AGENT"), headers(credentials, "READ")
    key = run_created(client, agent)
    check(update(client, agent, key, 1, "running"), 200)
    draft = dict(DRAFT, project_id="PRJ-002")
    check(post(client, agent, "/email-drafts", draft, f"run:{key}:cross-project"), 422, "VALIDATION_FAILED")
    unknown = "RUN-" + "0"*32
    check(post(client, agent, "/email-drafts", DRAFT, f"run:{unknown}:unknown"), 422, "VALIDATION_FAILED")
    check(post(client, agent, "/approvals", dict(document_version_id="DOC-UNKNOWN", validation_id="VAL-UNKNOWN"),
               f"run:{key}:invalid-approval"), 404, "NOT_FOUND")
    with engine.begin() as db:
        assert db.execute(select(m.document_version)).all() == []
        assert db.execute(select(m.approval)).all() == []
        # Isolated integrity fixture: an audit claim without the original Backend receipt is unverified.
        db.execute(m.audit_log.insert().values(id="UNVERIFIED", project_id="PRJ-001", actor_id="AGENT",
            action="agent_run.output_link", target_id=key, request_id="req_fabricated",
            occurred_at=datetime.now(UTC), details={"document_version_id": "DOC-UNKNOWN", "approval_id": "APR-UNKNOWN"}))
    result = check(get_run(client, reader, key), 200)["data"]
    assert result["output_refs"] is None and result["output_refs_status"] == "REVIEW_REQUIRED"
    stored = check(event(client, agent, key), 201)["data"]["event_id"]
    # The existing DB has no event immutability trigger. The API detects altered managed history.
    with engine.begin() as db:
        db.execute(m.agent_event.update().where(m.agent_event.c.id == stored).values(result_code="CHANGED"))
    check(get_run(client, reader, key), 409, "REVIEW_REQUIRED")


def test_postgres_run_links_actual_plan_version(plan_db, credentials):
    _, _ = plan_db
    agent, reader = headers(credentials, "AGENT"), headers(credentials, "READ")
    with http_client() as client:
        key = run_created(client, agent, project="PRJ-003")
        check(update(client, agent, key, 1, "running"), 200)
        stored = check(post(client, agent, "/projects/PRJ-003/production-plans", plan_body(),
                            f"run:{key}:plan"), 201)["data"]
        assert check(get_run(client, reader, key), 200)["data"]["output_refs"] == [
            dict(document_version_id=None, approval_id=None, plan_version_id=stored["plan_version_id"])]
