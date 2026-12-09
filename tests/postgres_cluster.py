"""Disposable PostgreSQL clusters shared by the regression fixtures."""
from contextlib import contextmanager
import os
from pathlib import Path
from secrets import token_urlsafe
from shutil import which
from socket import socket
from subprocess import DEVNULL, run

from alembic import command
from alembic.config import Config
from sqlalchemy import URL, create_engine

from backend.db.connection import TEST, verify_target

ROOT = Path(__file__).resolve().parents[1]
SUFFIX = ".exe" if os.name == "nt" else ""
SETTINGS = {"options": "-c timezone=UTC -c search_path=public", "connect_timeout": 5}


def find_pg_bin():
    configured = os.getenv("P2_TEST_PG_BIN")
    if configured:
        candidates = [Path(configured)]
    else:
        initdb = which("initdb")
        candidates = [Path(initdb).parent] if initdb else []
        if os.name == "nt":
            installs = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "PostgreSQL"
            versions = sorted((p for p in installs.glob("*") if p.name.isdecimal()),
                              key=lambda p: int(p.name), reverse=True)
            candidates.extend(path / "bin" for path in versions)
    for path in candidates:
        if all((path / (tool + SUFFIX)).is_file() for tool in ("initdb", "pg_ctl", "postgres")):
            return path.resolve()
    raise RuntimeError("PostgreSQL binaries unavailable. Set P2_TEST_PG_BIN to the installation bin directory.")


def migrate(db, revision):
    verify_target(db, TEST)
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["connection"] = db
    command.upgrade(config, revision)


def ephemeral_port():
    with socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    if port == 5432:
        raise RuntimeError("The default PostgreSQL port is reserved for the existing service")
    return port


def verify_cluster(db, data, port):
    directory, actual_port = db.exec_driver_sql(
        "SELECT current_setting('data_directory'), inet_server_port()").one()
    if Path(directory).resolve() != data.resolve() or actual_port != port:
        raise RuntimeError("Connection is outside the disposable PostgreSQL cluster")


@contextmanager
def temporary_postgres(directory, *, password: str | None = None):
    pg_bin = find_pg_bin()

    def pg(program, *args):
        run([str(pg_bin / (program + SUFFIX)), *map(str, args)], check=True, timeout=45,
            stdout=DEVNULL, stderr=DEVNULL)

    data = directory / "pgdata"
    password_file = directory / "init-password"
    password = password if password is not None else token_urlsafe(32)
    password_file.write_text(password + "\n", encoding="ascii")
    try:
        pg("initdb", "-D", data, "-U", "p2_backend", "--encoding=UTF8",
           "--no-locale", "--auth=scram-sha-256", "--pwfile", password_file)
    finally:
        password_file.unlink()

    port = ephemeral_port()
    # Disable Unix sockets so a second cluster cannot share the system socket directory.
    options = f"-h 127.0.0.1 -p {port}" + (" -k ''" if os.name != "nt" else "")
    try:
        pg("pg_ctl", "-D", data, "-l", directory / "postgres.log",
           "-o", options, "-t", "20", "-w", "start")
        url = URL.create("postgresql+psycopg", username="p2_backend", password=password,
                         host="127.0.0.1", port=port, database="postgres",
                         query={"hostaddr": "127.0.0.1"})
        admin = create_engine(url, isolation_level="AUTOCOMMIT", connect_args=SETTINGS)
        try:
            with admin.connect() as db:
                verify_cluster(db, data, port)
                db.exec_driver_sql(f'CREATE DATABASE "{TEST}"')
        finally:
            admin.dispose()

        yield url.set(database=TEST)
    finally:
        # The only stop target is the data directory created by this invocation.
        if (data / "postmaster.pid").exists():
            pg("pg_ctl", "-D", data, "-m", "fast", "-t", "20", "-w", "stop")


def new_engine(url):
    return create_engine(url, connect_args=SETTINGS, hide_parameters=True)
