"""Loopback HTTP handoff checks for the Communication Agent and Frontend."""
from socket import socket
from threading import Thread
from time import monotonic, sleep

import httpx
import pytest
import uvicorn
from sqlalchemy import func, select

from backend.db import models as m
from test_be03_write_api import assert_error, credentials, database, headers

BASE = "/api/v1"


def test_loopback_communication_agent_handoff(database, credentials, monkeypatch):
    engine, _ = database
    monkeypatch.setenv("P2_DEMO_AGENT_PRINCIPAL_ID", "DEMO-AGENT")
    with engine.begin() as db:
        db.execute(m.principal.insert().values(
            id="DEMO-AGENT", kind="agent", role="agent", active=True))

    with socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(
            "backend.main:app", access_log=False, log_level="critical"))
        worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        worker.start()
        try:
            deadline = monotonic() + 8
            while not server.started and worker.is_alive() and monotonic() < deadline:
                sleep(0.02)
            assert server.started
            with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=5,
                              trust_env=False) as client:
                read = headers(credentials, "READ")
                agent = headers(credentials, "AGENT", "communication-draft-once")
                requirements_url = BASE + "/projects/PRJ-001/requirements"
                requirements = {
                    "expected_revision": 1,
                    "requirements": {"video_type": "Synthetic campaign video"},
                    "source_email_id": "EML-001",
                }

                assert client.get(BASE + "/health").status_code == 200
                assert client.get(BASE + "/projects/PRJ-001").status_code == 401
                assert client.get(BASE + "/projects/PRJ-001", headers={
                    "Authorization": "Bearer invalid"}).status_code == 401
                detail = client.get(BASE + "/projects/PRJ-001", headers=read)
                assert detail.status_code == 200 and detail.json()["data"]["revision"] == 1
                emails = client.get(BASE + "/projects/PRJ-001/emails", headers=read)
                assert emails.status_code == 200
                assert [row["email_id"] for row in emails.json()["data"]["items"]] == ["EML-001"]

                blocked = client.patch(requirements_url, json=requirements, headers=headers(
                    credentials, "READ", "read-token-write-blocked"))
                assert_error(blocked, 403, "FORBIDDEN")
                updated = client.patch(requirements_url, json=requirements, headers=agent)
                assert updated.status_code == 200 and updated.json()["data"]["revision"] == 2
                stale = client.patch(requirements_url,
                    json={**requirements, "expected_revision": 1},
                    headers=headers(credentials, "AGENT", "communication-stale-revision"))
                assert_error(stale, 409, "STALE_VERSION")

                draft_body = {
                    "project_id": "PRJ-001", "recipients": ["client@example.invalid"],
                    "subject": "Synthetic follow-up", "body": "Draft for review.",
                    "related_estimate_document_id": None,
                }
                first = client.post(BASE + "/email-drafts", json=draft_body, headers=agent)
                assert first.status_code == 201
                replay = client.post(BASE + "/email-drafts", json=draft_body, headers=agent)
                assert replay.status_code == 201 and replay.json() == first.json()
                document_id = first.json()["data"]["document_version_id"]
                saved = client.get(BASE + "/email-drafts/" + document_id, headers=read)
                assert saved.status_code == 200
                assert saved.json()["data"]["subject"] == draft_body["subject"]
                assert saved.json()["data"]["approval_status"] is None
                assert saved.json()["data"]["approval_history"] == []

                with engine.connect() as db:
                    audit = db.execute(select(m.audit_log).where(
                        m.audit_log.c.target_id == document_id)).mappings().one()
                    assert audit["actor_id"] == "DEMO-AGENT"
                    assert audit["action"] == "email_draft.create"
                    assert db.scalar(select(func.count()).select_from(m.email_draft).where(
                        m.email_draft.c.document_version_id == document_id)) == 1
                    assert db.scalar(select(func.count()).select_from(m.send_record).where(
                        m.send_record.c.email_document_id == document_id)) == 0
                    assert db.scalar(select(func.count()).select_from(m.approval).where(
                        m.approval.c.document_version_id == document_id)) == 0
        finally:
            server.should_exit = True
            worker.join(timeout=8)
        assert not worker.is_alive()
