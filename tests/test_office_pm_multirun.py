"""Offline HTTP contract checks for the process-local Gateway ledger."""
from copy import deepcopy
import json
from secrets import token_urlsafe
from threading import Lock

from fastapi import HTTPException
import httpx
import pytest

from backend.api.office_pm_gateway import COMMANDS, RUNS, Command, PMGateway
from tests.test_office_pm_gateway import fixture


@pytest.fixture
def transport(monkeypatch):
    calls = []
    reports = {}
    fault = {"message": False}
    lock = Lock()

    def dispatch(request):
        with lock:
            calls.append(request)
            if request.method == "POST":
                assert request.url.path == COMMANDS
                body = json.loads(request.content)
                run_id = f"pmhttp_{len(reports)+1:032x}"
                ids = dict(run_id=run_id, project_id=body["project_id"], message_id=body["message_id"],
                           project_revision=body["expected_project_revision"], instruction_id=body["instruction_id"],
                           poll_path=RUNS+run_id)
                post = fixture("01-post-202")
                post["data"].update(ids)
                report = fixture("02-get-200")
                report["data"].update(ids, status="RUNNING", report=None, error=None)
                reports[run_id] = report
                return httpx.Response(202, json=post)
            report = deepcopy(reports[request.url.path.rsplit("/", 1)[1]])
            if fault["message"]:
                report["data"]["message_id"] = "other"
            return httpx.Response(200, json=report)

    client = httpx.Client
    mock = httpx.MockTransport(dispatch)
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: client(transport=mock, **kwargs))
    return calls, fault


def test_new_key_gets_new_run_and_technical_replay_is_deduplicated(transport):
    calls, _ = transport
    gateway = PMGateway(token_urlsafe(32), token_urlsafe(32))
    command = Command("admin-a", "project-a", "message-a", 4, "analyze_inquiry")
    first = gateway.submit(command, "key-one")
    assert gateway.submit(command, "key-one") == first
    second = gateway.submit(command, "key-two")
    assert second["data"]["run_id"] != first["data"]["run_id"]
    assert len(calls) == 2
    assert [r.headers["Idempotency-Key"] for r in calls] == ["key-one", "key-two"]
    bodies = [json.loads(r.content) for r in calls]
    assert bodies[0]["instruction_id"] != bodies[1]["instruction_id"]
    assert {k: v for k, v in bodies[0].items() if k != "instruction_id"} == {
        k: v for k, v in bodies[1].items() if k != "instruction_id"
    }
    with pytest.raises(HTTPException) as exc:
        gateway.submit(Command("admin-a", "project-a", "message-a", 5, "analyze_inquiry"), "key-one")
    assert (exc.value.status_code, exc.value.detail) == (409, "IDEMPOTENCY_CONFLICT")
    assert len(calls) == 2


def test_only_owner_can_poll_bound_run(transport):
    calls, fault = transport
    gateway = PMGateway(token_urlsafe(32), token_urlsafe(32))
    command = Command("admin-a", "project-a", "message-a", 4, "analyze_inquiry")
    run = gateway.submit(command, "key-one")["data"]
    for admin, project, run_id, code in (
        ("admin-b", "project-a", run["run_id"], 403),
        ("admin-a", "project-b", run["run_id"], 403),
        ("admin-a", "project-a", "../wrong", 404),
    ):
        with pytest.raises(HTTPException) as exc:
            gateway.owned_run(admin, project, run_id)
        assert exc.value.status_code == code
    assert len(calls) == 1
    record, instruction = gateway.owned_run("admin-a", "project-a", run["run_id"])
    assert gateway.poll(record, instruction, run["run_id"])["data"]["status"] == "RUNNING"
    fault["message"] = True
    with pytest.raises(HTTPException) as exc:
        gateway.poll(record, instruction, run["run_id"])
    assert (exc.value.status_code, exc.value.detail) == (502, "AGENT_RESPONSE_MISMATCH")
