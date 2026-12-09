from base64 import urlsafe_b64decode
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
from hmac import compare_digest, digest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from secrets import token_urlsafe
from threading import Thread
from time import time
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text

from backend.api.office_candidate import office_app, register
from backend.api.office_pm_gateway import ACTOR, COMMANDS, REQUEST, RUNS, PMGateway, canonical, signature
from backend.api.office_pm_reader import configured_reader
from scripts.run_office_candidate import candidate_cluster

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def fixture(name):
    return json.loads((FIXTURES / f"office-pm-v34-{name}.json").read_text(encoding="utf8"))["response"]


@contextmanager
def upstream(token, key):
    state = {"commands": 0, "reads": 0, "failure": None}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send_json(self, status, payload):
            data = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def auth(self, body=None):
            raw = self.headers["X-PM-Actor-Assertion"]
            signed = self.headers["X-PM-Actor-Signature"]
            claims = json.loads(urlsafe_b64decode(raw + "=" * (-len(raw) % 4)))
            assert self.headers["Authorization"] == "Bearer " + token
            assert compare_digest(digest(key.encode(), raw.encode(), "sha256").hex(), signed)
            assert ACTOR.is_valid(claims)
            assert int(time()) < claims["exp"]
            assert claims["path"] == self.path and claims["method"] == self.command
            assert claims["idempotency_key"] == self.headers.get("Idempotency-Key")
            expected = sha256(canonical(body)).hexdigest() if body is not None else None
            assert claims["request_sha256"] == expected
            return claims

        def do_POST(self):
            assert self.path == COMMANDS
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            claims = self.auth(body)
            assert REQUEST.is_valid(body) and claims["sub"] == "admin"
            assert claims["project_ids"] == [body["project_id"]]
            state["commands"] += 1
            state["body"] = body
            state["reader_headers"] = {
                name: self.headers[name] for name in ("X-Office-Reader-Assertion", "X-Office-Reader-Signature")
            }
            if state["failure"] == "unavailable":
                state["first_assertion"] = state["reader_headers"]["X-Office-Reader-Assertion"]
                self.send_json(503, {"error": {"code": "UNAVAILABLE"}})
                return
            payload = fixture("01-post-202")
            payload["data"].update(project_id=body["project_id"], message_id=body["message_id"],
                                   project_revision=body["expected_project_revision"], instruction_id=body["instruction_id"])
            self.send_json(202, payload)

        def do_GET(self):
            body = state["body"]
            claims = self.auth()
            assert self.path.startswith(RUNS) and claims["sub"] == "admin"
            assert "X-Office-Reader-Assertion" not in self.headers
            assert "X-Office-Reader-Signature" not in self.headers
            state["reads"] += 1
            if state["failure"] == "auth":
                self.send_json(401, {"error": {"code": "UNAUTHENTICATED"}})
                return
            payload = fixture("02-get-200")
            data = payload["data"]
            bound = dict(project_id=body["project_id"], message_id=body["message_id"],
                         project_revision=body["expected_project_revision"], instruction_id=body["instruction_id"])
            data.update(bound)
            report = data["report"]
            report.update(bound, message_ids=[body["message_id"]], source_message_ids=[body["message_id"]])
            for entry in report["source_evidence"]:
                entry["source_id"] = body["message_id"]
            report["client_questions_draft"]["draft"]["project_id"] = body["project_id"]
            report.pop("context")
            if state["failure"] == "schema":
                del report["visibility"]
            if state["failure"] == "write":
                report["writes_performed"] = True
            if state["failure"] == "identity":
                report["message_id"] = "different"
            self.send_json(200, payload)

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            yield server.server_port, state
        finally:
            server.shutdown()
            worker.join(timeout=10)


def test_v34_http_proxy_and_candidate_reader(postgres_enabled, monkeypatch):
    passwords = {name: token_urlsafe(24) for name in ("client-a", "client-b", "admin", "other-admin")}
    upstream_token, upstream_key, reader_token, reader_key = (token_urlsafe(40) for _ in range(4))
    audience = "http://127.0.0.1:8003"
    monkeypatch.setenv("P2_OFFICE_READER_ENABLED", "1")
    monkeypatch.setenv("P2_OFFICE_READER_SERVICE_TOKEN", reader_token)
    monkeypatch.setenv("P2_OFFICE_READER_HMAC_KEY", reader_key)
    monkeypatch.setenv("P2_OFFICE_READER_AUDIENCE", audience)
    reader = configured_reader()
    assert reader is not None
    csrf = {"X-Office-Request": "1", "Origin": "http://127.0.0.1:5174"}
    prefix = "/api/v1/office"

    with candidate_cluster(passwords) as (engine, directory, port), upstream(upstream_token, upstream_key) as (agent_port, state):
        with engine.begin() as db:
            register(db, "other-admin", "ADMIN", None, passwords["other-admin"])
        app = office_app(engine, directory, port, gateway=PMGateway(upstream_token, upstream_key, port=agent_port))
        customer, admin, other, agent, guest = [TestClient(app, base_url=audience) for _ in range(5)]
        for client, username in ((customer, "client-a"), (admin, "admin"), (other, "other-admin")):
            assert client.post(prefix + "/login", headers=csrf,
                               json={"username": username, "password": passwords[username]}).status_code == 200
        received = customer.post(prefix + "/inquiries", headers={**csrf, "Idempotency-Key": str(uuid4())},
                                 json={"title": "Synthetic PM test", "body": "Synthetic Office source"})
        assert received.status_code == 201
        ids = received.json()
        command = {**ids, "expected_project_revision": 1, "command": "analyze_inquiry"}
        headers = {**csrf, "Idempotency-Key": str(uuid4())}
        path = prefix + "/pm/commands"
        assert guest.post(path, headers=headers, json=command).status_code == 401
        assert customer.post(path, headers=headers, json=command).status_code == 403
        assert admin.post(path, headers={"Idempotency-Key": headers["Idempotency-Key"]}, json=command).status_code == 403
        assert admin.post(path, headers=headers, json=dict(command, expected_project_revision=2)).status_code == 409
        assert admin.post(path, headers=headers, json=dict(command, message_id="other")).status_code == 404
        state["failure"] = "unavailable"
        assert admin.post(path, headers=headers, json=command).status_code == 502
        original_body = state["body"]
        now = int(time())
        monkeypatch.setattr("backend.api.office_pm_reader.time", lambda: now + 2)
        state["failure"] = None
        started = admin.post(path, headers=headers, json=command)
        assert state["body"] == original_body
        assert state["reader_headers"]["X-Office-Reader-Assertion"] != state["first_assertion"]
        assert started.status_code == 202, started.text
        assert "report" not in started.json()["data"]
        assert admin.post(path, headers=headers, json=command).json() == started.json()
        assert admin.post(path, headers=headers, json=dict(command, command="prepare_client_questions")).status_code == 409
        assert state["commands"] == 2
        project = prefix + "/projects/" + ids["project_id"]
        run_path = project + "/pm/runs/" + started.json()["data"]["run_id"]
        assert other.get(run_path).status_code == customer.get(run_path).status_code == 403
        assert guest.get(run_path).status_code == 401
        done = admin.get(run_path)
        assert done.status_code == 200, done.text
        report = done.json()["data"]["report"]
        assert report["visibility"] == "ADMIN_INTERNAL"
        assert report["approval"] == report["customer_delivery"] == "NOT_REQUESTED"
        assert report["writes_performed"] is False
        assert report["client_questions_draft"]["draft"]["recipients"] == []
        for failure, code in (("auth", "AGENT_UNAVAILABLE"), ("schema", "AGENT_INVALID_RESPONSE"),
                              ("identity", "AGENT_RESPONSE_MISMATCH"), ("write", "AGENT_INVALID_RESPONSE")):
            state["failure"] = failure
            response = admin.get(run_path)
            assert response.status_code == 502
            assert response.json() == {"error": {"code": code}}, failure

        assertion = state["reader_headers"]
        read_headers = {"Authorization": "Bearer " + reader_token, **assertion}
        assert customer.post(project + "/messages", headers={**csrf, "Idempotency-Key": str(uuid4())},
                             json={"body": "Unselected Office source"}).status_code == 201
        assert not set(assertion) & set(started.json()["data"])
        assert not set(assertion) & set(started.headers)
        assert agent.get(project, headers=read_headers).status_code == 200
        result = agent.get(project + "/messages", headers=read_headers)
        assert result.status_code == 200
        assert [item["message_id"] for item in result.json()["items"]] == [ids["message_id"]]
        assert result.json()["items"][0]["author"] == "client-a"
        assert agent.get(prefix + "/inquiries", headers=read_headers).status_code == 401
        assert agent.get(project + "?other=1", headers=read_headers).status_code == 403
        assert agent.get(project, headers={**read_headers, "Authorization": "Bearer invalid"}).status_code == 401
        assert agent.get(project, headers={**read_headers, "X-Office-Reader-Signature": "a" * 64}).status_code == 401
        encoded = assertion["X-Office-Reader-Assertion"]
        claims = json.loads(urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)))
        assert claims["aud"] == audience and claims["exp"] - claims["iat"] == 60
        assert claims["sub"] == "admin" and claims["project_ids"] == [ids["project_id"]]
        for field in ("message_id", "instruction_id", "expected_project_revision"):
            assert claims[field] == state["body"][field]
        for updates, expected in (({"aud": "http://127.0.0.1:8002"}, 403), ({"client_authors": ["admin"]}, 403), ({"role": "CLIENT"}, 403),
                                  ({"message_id": "other"}, 403), ({"iat": 1, "exp": 2}, 401)):
            changed = deepcopy(claims)
            changed.update(updates)
            value, mac = signature(changed, reader.key)
            response = agent.get(project, headers={**read_headers, "X-Office-Reader-Assertion": value,
                                                   "X-Office-Reader-Signature": mac})
            assert response.status_code == expected
        monkeypatch.setattr("backend.api.office_pm_reader.time", lambda: claims["exp"])
        assert agent.get(project, headers=read_headers).status_code == 401
        state["failure"] = None
        assert admin.get(run_path).status_code == 200
        with engine.connect() as db:
            assert db.execute(text("SELECT count(*) FROM office.message")).scalar_one() == 2
            assert db.execute(text("SELECT revision FROM project WHERE id=:id"), {"id": ids["project_id"]}).scalar_one() == 1
