"""Apply the team DEV migration and fixtures, then check B03/B06 on local HTTP."""
import argparse
from datetime import datetime, timezone
from getpass import getpass
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from threading import Thread
from time import monotonic, sleep

import httpx
import uvicorn
from sqlalchemy import func, inspect, select, text

HERE = Path(__file__).resolve().parent
WORKTREE = None
OUTPUT = HERE / "results"


class CheckFailed(Exception):
    pass


def require(condition, message):
    if not condition:
        raise CheckFailed(message)


def run_team_module(*args):
    result = subprocess.run([sys.executable, "-B", "-m", *args], cwd=WORKTREE,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    require(result.returncode == 0, f"Team module {args[0]} exited with {result.returncode}")


def check_http(fixtures, report):
    token = secrets.token_urlsafe(32)
    os.environ["P2_DEMO_READ_TOKEN"] = token
    config = uvicorn.Config("backend.main:app", host="127.0.0.1", port=0,
                            access_log=False, log_level="warning")
    server = uvicorn.Server(config)
    with config.bind_socket() as sock:
        port = sock.getsockname()[1]
        worker = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        try:
            deadline = monotonic() + 15
            while not server.started and worker.is_alive() and monotonic() < deadline:
                sleep(0.05)
            require(server.started, "Temporary HTTP server did not start")
            report["port"] = port
            with httpx.Client(base_url=f"http://127.0.0.1:{port}/api/v1/", trust_env=False, timeout=10) as client:
                def read(path):
                    response = client.get(path, headers={"Authorization": f"Bearer {token}"})
                    report["http"][path] = {"status": response.status_code}
                    require(response.status_code == 200, f"{path} returned HTTP {response.status_code}")
                    body = response.json()
                    report["http"][path]["request_id"] = body["meta"]["request_id"]
                    return body["data"]

                require(read("health")["status"] == "ok", "Health check failed")
                unsigned = client.get("projects")
                report["without_token"] = unsigned.status_code
                require(unsigned.status_code == 401, "Expected 401 without read token")
                page = read("projects")
                projects = [row["project_id"] for row in page["items"] if row["synthetic"] is True]
                expected = sorted(row["id"] for row in fixtures["project"])
                require(page["next_cursor"] is None and sorted(projects) == expected
                        and len(page["items"]) == len(expected), "Project list differs from team fixtures")
                report["B03_projects"] = len(projects)
                email_count = 0
                for project_id in projects:
                    page = read(f"projects/{project_id}/emails")
                    ids = [row["email_id"] for row in page["items"]
                           if row["project_id"] == project_id and row["synthetic"] is True]
                    expected = sorted(row["id"] for row in fixtures["email"] if row["project_id"] == project_id)
                    require(page["next_cursor"] is None and sorted(ids) == expected
                            and len(page["items"]) == len(expected), f"Email mismatch for {project_id}")
                    email_count += len(ids)
                report["B06_emails"] = email_count
        finally:
            server.should_exit = True
            worker.join(10)


def main():
    global WORKTREE, OUTPUT, DEV, engine_for, verify_target, metadata, EXPECTED, intake
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backend-root', type=Path, required=True,
                        help='Backend checkout at commit 9d59533 (not the Agent checkout)')
    parser.add_argument('--output-dir', type=Path, default=OUTPUT)
    parser.add_argument('--apply', action='store_true', help='Explicitly permit migration and seed writes')
    args = parser.parse_args()
    if not args.apply:
        parser.error('This tool writes to DEV. Review README and explicitly pass --apply; no action performed.')
    WORKTREE = args.backend_root.resolve()
    if not (WORKTREE / 'backend/db/seed.py').is_file():
        parser.error('--backend-root must contain the Backend implementation')
    OUTPUT = args.output_dir.resolve()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(WORKTREE))
    from backend.db.connection import DEV, engine_for, verify_target
    from backend.db.models import metadata
    from backend.db.seed import EXPECTED, intake
    os.chdir(WORKTREE)
    os.environ.update(APP_MODE="demo", P2_API_DATABASE=DEV)
    for role in ("OPERATOR", "AGENT", "APPROVER"):
        os.environ.pop(f"P2_DEMO_{role}_TOKEN", None)
    now = datetime.now(timezone.utc)
    report = {"started_utc": now.isoformat(), "database": DEV, "stage": "login", "http": {}}
    engine = None
    try:
        fixtures = {table.name: rows for table, rows in intake()}
        os.environ["P2_DB_PASSWORD"] = getpass("p2_backend DB password: ")
        engine = engine_for(DEV, prompt=False)
        with engine.connect() as connection:
            verify_target(connection, DEV)
            locked = connection.scalar(text("SELECT pg_try_advisory_lock(20512, 1203)"))
            require(locked, "Another validation is active on this DEV database")
            report["stage"] = "migration"
            run_team_module("alembic", "-x", f"database={DEV}", "upgrade", "head")
            report["migration"] = "PASS"
            report["stage"] = "seed"
            run_team_module("backend.db.seed", "--database", DEV)
            report["seed"] = "PASS"
            report["stage"] = "database verification"
            tables = set(inspect(connection).get_table_names(schema="public"))
            require(set(metadata.tables) | {"alembic_version"} == tables, "Unexpected public tables")
            report["public_table_count"] = len(tables)
            report["revision"] = connection.scalar(text("SELECT version_num FROM public.alembic_version"))
            require(report["revision"] == "0002_project_title", "Unexpected migration revision")
            counts = {name: connection.scalar(select(func.count()).select_from(metadata.tables[name])) for name in EXPECTED}
            report["fixture_counts"] = counts
            require(counts == EXPECTED, "Development row counts differ from the official fixture counts")
            report["stage"] = "HTTP verification"
            check_http(fixtures, report)
        report.update(status="PASS", stage="complete")
    except Exception as exc:
        report.update(status="FAIL", error=str(exc) if isinstance(exc, CheckFailed) else type(exc).__name__)
        sqlstate = getattr(getattr(exc, "orig", None), "sqlstate", None)
        if sqlstate:
            report["sqlstate"] = sqlstate
    finally:
        if engine is not None:
            engine.dispose()
        os.environ.pop("P2_DB_PASSWORD", None)
        os.environ.pop("P2_DEMO_READ_TOKEN", None)
    filename = f"local-dev-result-{now:%Y%m%dT%H%M%S%fZ}.json"
    with (OUTPUT / filename).open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2)
    print(report["status"], "|", report["stage"], "|", report.get("error", "55 rows, B03 10 projects, B06 10 emails"))
    print("Evidence:", filename)
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
