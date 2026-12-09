from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from secrets import token_urlsafe
import subprocess
import sys
from time import monotonic, sleep
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import Connection

from scripts.run_office_candidate import candidate_cluster, reuse_candidate
from tests.postgres_cluster import ephemeral_port

SERVER = """
from pathlib import Path
import sys
import uvicorn
from scripts.run_office_candidate import reuse_candidate
with reuse_candidate(Path(sys.argv[1]), int(sys.argv[2]), input()) as app:
    uvicorn.run(app, host='127.0.0.1', port=int(sys.argv[3]), access_log=False)
"""
ORIGIN = "http://127.0.0.1:5174"
CSRF = {"Origin": ORIGIN, "X-Office-Request": "1"}


@contextmanager
def running_backend(directory: Path, db_port: int, password: str) -> Iterator[httpx.Client]:
    port = ephemeral_port()
    with subprocess.Popen(
        [sys.executable, "-B", "-c", SERVER, str(directory), str(db_port), str(port)],
        stdin=subprocess.PIPE, text=True,
    ) as process:
        try:
            assert process.stdin is not None
            process.stdin.write(password + "\n")
            process.stdin.close()
            with httpx.Client(base_url=f"http://127.0.0.1:{port}/api/v1/office", trust_env=False) as client:
                deadline = monotonic() + 20
                while monotonic() < deadline and process.poll() is None:
                    try:
                        if client.get("session").status_code == 401:
                            break
                    except httpx.TransportError:
                        sleep(0.1)
                else:
                    pytest.fail("Isolated Office Backend did not start")
                yield client
        finally:
            process.terminate()
            process.wait(timeout=10)


def snapshot(db: Connection) -> tuple[object, ...]:
    return (
        db.exec_driver_sql("SELECT pg_postmaster_start_time()").scalar_one(),
        db.exec_driver_sql("SELECT version_num, xmin::text FROM public.alembic_version").one(),
        db.exec_driver_sql("SELECT id, xmin::text FROM office.account ORDER BY id").all(),
        db.exec_driver_sql("SELECT id, xmin::text FROM public.project ORDER BY id").all(),
        db.exec_driver_sql("SELECT message_id, xmin::text FROM office.message ORDER BY message_id").all(),
        db.exec_driver_sql("SELECT id, xmin::text FROM public.rate ORDER BY id").all(),
    )


def test_office_reconnect_and_csrf(postgres_enabled):
    passwords = {name: token_urlsafe(24) for name in ("client-a", "client-b", "admin")}
    password = token_urlsafe(24)
    with candidate_cluster(passwords, password) as (engine, directory, port):
        with pytest.raises(RuntimeError, match="non-default"):
            with reuse_candidate(directory, 5432, password):
                pytest.fail("Default PostgreSQL port was accepted")
        (directory.parent / "PG_VERSION").touch()
        with pytest.raises(RuntimeError, match="disposable"):
            with reuse_candidate(directory.parent, port, password):
                pytest.fail("Different PGDATA was accepted")
        with running_backend(directory, port, password) as client:
            assert client.get("inquiries").status_code == 401
            login = client.post("login", json={"username": "client-a", "password": passwords["client-a"]}, headers=CSRF)
            assert login.status_code == 200
            assert "httponly" in login.headers["set-cookie"].lower()
            assert "samesite=strict" in login.headers["set-cookie"].lower()
            assert client.get("inquiries").status_code == 403
            payload = {"title": "Disposable test", "body": "Inquiry across Backend restart"}
            key = str(uuid4())
            for headers in (
                {"Origin": "https://unrelated.invalid", "X-Office-Request": "1"},
                {"Origin": "null", "X-Office-Request": "1"},
                {"Origin": ORIGIN},
            ):
                assert client.post("inquiries", json=payload, headers={**headers, "Idempotency-Key": key}).status_code == 403
            written = client.post("inquiries", json=payload, headers={**CSRF, "Idempotency-Key": key})
            assert written.status_code == 201
            receipt = written.json()
            cookie = client.cookies.get("p2_office_session")
            assert cookie
        with engine.connect() as db:
            before = snapshot(db)
        with running_backend(directory, port, password) as client:
            client.cookies.set("p2_office_session", cookie, path="/api/v1/office")
            project = client.get("projects/" + receipt["project_id"])
            assert project.status_code == 200 and project.json()["project_id"] == receipt["project_id"]
            with engine.connect() as db:
                assert snapshot(db) == before
            with engine.begin() as db:
                db.exec_driver_sql("UPDATE office.session SET expires_at=now() WHERE account_id='client-a'")
            assert client.get("projects").status_code == 401
            login = client.post("login", json={"username": "admin", "password": passwords["admin"]},
                                headers={**CSRF, "Origin": "http://localhost:5174"})
            assert login.status_code == 200
            messages = client.get("inquiries").json()["items"]
            assert len(messages) == 1
            assert messages[0]["body"] == payload["body"]
            assert {key: messages[0][key] for key in receipt} == receipt
        with engine.begin() as db:
            assert snapshot(db) == before
            db.exec_driver_sql("ALTER TABLE office.message RENAME TO incompatible_message")
        with pytest.raises(RuntimeError, match="compatible Office TEST"):
            with reuse_candidate(directory, port, password):
                pytest.fail("Incomplete Office schema was accepted")
