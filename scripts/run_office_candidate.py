"""Run the Office API against a disposable or separately managed test cluster."""
import argparse
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from getpass import getpass, GetPassWarning
from pathlib import Path
from tempfile import TemporaryDirectory
import warnings
import os

import uvicorn
from fastapi import FastAPI
from sqlalchemy import URL, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from backend.api.office_candidate import isolated, office_app, register
from backend.db.connection import TEST
from backend.db.models import client
from backend.db.seed import seed
from tests.postgres_cluster import migrate, new_engine, temporary_postgres

ROOT = Path(__file__).resolve().parents[1]
REVISION = "0003_production_plan"


def initialize(engine: Engine, directory: Path, port: int, passwords: Mapping[str, str]) -> None:
    with engine.begin() as db:
        isolated(db, directory, port)
        migrate(db, REVISION)
        seed(db)
        db.exec_driver_sql((ROOT / "backend/db/office_candidate.sql").read_text(encoding="utf8"))
        clients = list(db.scalars(select(client.c.id).order_by(client.c.id).limit(2)))
        register(db, "client-a", "CLIENT", clients[0], passwords["client-a"])
        register(db, "client-b", "CLIENT", clients[1], passwords["client-b"])
        register(db, "admin", "ADMIN", None, passwords["admin"])


@contextmanager
def candidate_cluster(
    passwords: Mapping[str, str], database_password: str | None = None,
) -> Iterator[tuple[Engine, Path, int]]:
    with TemporaryDirectory(prefix="p2-office-") as tmp:
        directory = Path(tmp) / "pgdata"
        with temporary_postgres(Path(tmp), password=database_password) as url:
            port = url.port
            if port is None:
                raise RuntimeError("Missing PostgreSQL port")
            engine = new_engine(url)
            try:
                initialize(engine, directory, port, passwords)
                yield engine, directory, port
            finally:
                engine.dispose()


@contextmanager
def candidate(passwords: Mapping[str, str]) -> Iterator[tuple[FastAPI, Engine]]:
    with candidate_cluster(passwords) as (engine, directory, port):
        yield office_app(engine, directory, port), engine


@contextmanager
def reuse_candidate(directory: Path, port: int, password: str) -> Iterator[FastAPI]:
    directory = directory.resolve()
    if port == 5432 or not 1 <= port <= 65535 or not (directory / "PG_VERSION").is_file():
        raise RuntimeError("Provide a dedicated local Office TEST cluster and its non-default port")
    # Construct the URL here. No dotenv, URL overrides, remote hosts or alternate DB names.
    url = URL.create("postgresql+psycopg", username="p2_backend", password=password,
                     host="127.0.0.1", port=port, database=TEST,
                     query={"hostaddr": "127.0.0.1"})
    engine = new_engine(url)
    try:
        try:
            with engine.begin() as db:
                db.exec_driver_sql("SET TRANSACTION READ ONLY")
                isolated(db, directory, port)
                if db.exec_driver_sql("SELECT version_num FROM public.alembic_version").scalars().all() != [REVISION]:
                    raise RuntimeError("Incompatible Office TEST migration revision")
                for sql in (
                    "SELECT id, kind, role, active FROM public.principal LIMIT 0",
                    "SELECT id, client_id, title, revision, status, requirements_json FROM public.project LIMIT 0",
                    "SELECT id, role, client_id, salt, verifier FROM office.account LIMIT 0",
                    "SELECT digest, account_id, expires_at FROM office.session LIMIT 0",
                    "SELECT message_id, project_id, author, body, created_at, request_key, request_hash FROM office.message LIMIT 0",
                ):
                    db.exec_driver_sql(sql)
        except SQLAlchemyError:
            raise RuntimeError("Could not connect to a compatible Office TEST database") from None
        app = office_app(engine, directory, port)
        if os.getenv("P2_OFFICE_BUSINESS_API_ENABLED") == "1":
            from backend.main import create_app

            # Mount after Office routes, keeping the original business authentication and error contracts.
            app.mount("/", create_app(reference_catalog=False, analytics_data=False, isolated_engine=engine))
        yield app
    finally:
        engine.dispose()


def hidden(prompt: str) -> str:
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        return getpass(prompt)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--database-only", action="store_true", help="Own a fresh test DB without serving HTTP")
    modes.add_argument("--reuse", action="store_true", help="Serve HTTP against an already initialized Office TEST DB")
    parser.add_argument("--db-port", type=int)
    parser.add_argument("--pgdata", type=Path)
    parser.add_argument("--port", type=int, default=8002, help="Loopback HTTP port")
    args = parser.parse_args()
    if args.reuse:
        if args.db_port is None or args.pgdata is None:
            parser.error("--reuse requires --db-port and --pgdata")
        try:
            with reuse_candidate(args.pgdata, args.db_port, hidden("Office TEST PostgreSQL password: ")) as app:
                uvicorn.run(app, host="127.0.0.1", port=args.port, workers=1, access_log=False)
        except RuntimeError as error:
            raise SystemExit(str(error)) from None
        return
    if args.db_port is not None or args.pgdata is not None:
        parser.error("--db-port and --pgdata are only used with --reuse")
    passwords = {name: hidden(f"Temporary password for {name}: ") for name in ("client-a", "client-b", "admin")}
    if min(map(len, passwords.values())) < 12 or len(set(passwords.values())) != 3:
        parser.error("Use three distinct temporary account passwords of at least 12 characters")
    if args.database_only:
        database_password = hidden("New Office TEST PostgreSQL password: ")
        if len(database_password) < 16 or database_password in passwords.values():
            parser.error("Use a separate database password of at least 16 characters")
        with candidate_cluster(passwords, database_password) as (_, directory, port):
            print(f"Office TEST running. DB port {port}; PGDATA {directory}", flush=True)
            try:
                input("Keep this terminal open while reusing the database. Enter stops and deletes this trial DB. ")
            except KeyboardInterrupt:
                pass
        return
    with candidate(passwords) as (app, _):
        uvicorn.run(app, host="127.0.0.1", port=args.port, workers=1, access_log=False)


if __name__ == "__main__":
    main()
