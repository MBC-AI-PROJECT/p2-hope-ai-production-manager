"""CLI guards and an opt-in preparation test on a fresh PostgreSQL cluster."""
import os
from pathlib import Path
from secrets import token_urlsafe
from socket import socket
from subprocess import DEVNULL, run

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import URL, create_engine, inspect

from backend.db import prepare_test as tool
from backend.db.connection import TEST


@pytest.mark.parametrize("arguments", [
    ("--database", "p2_production_manager"),
    ("--database", "p2_production_manager_restore"),
    ("--apply",),
    ("--apply", "--confirm", "PREPARE p2_production_manager"),
])
def test_cli_rejects_non_test_or_unconfirmed_apply(arguments, monkeypatch):
    monkeypatch.setattr(tool, "engine_for", lambda *args, **kwargs: pytest.fail(
        "Unsafe invocation attempted a database connection"))
    with pytest.raises(SystemExit) as failure:
        tool.main(arguments)
    assert failure.value.code == 2


@pytest.fixture
def isolated_test_engine(tmp_path):
    pg_bin = os.getenv("P2_TEST_PG_BIN")
    if not pg_bin:
        pytest.skip("Set P2_TEST_PG_BIN to run preparation on a fresh PostgreSQL cluster")

    def pg(program, *args):
        executable = Path(pg_bin) / (program + (".exe" if os.name == "nt" else ""))
        run([str(executable), *map(str, args)], check=True, timeout=45,
            stdout=DEVNULL, stderr=DEVNULL)

    data = tmp_path / "pgdata"
    password_file = tmp_path / "init-password"
    password = token_urlsafe(32)
    password_file.write_text(password + "\n", encoding="ascii")
    try:
        pg("initdb", "-D", data, "-U", "p2_backend", "--encoding=UTF8",
           "--no-locale", "--auth=scram-sha-256", "--pwfile", password_file)
    finally:
        password_file.unlink()

    with socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    # PostgreSQL on Unix must not open a socket shared with another cluster.
    options = f"-h 127.0.0.1 -p {port}" + (" -k ''" if os.name != "nt" else "")
    try:
        pg("pg_ctl", "-D", data, "-l", tmp_path / "postgres.log",
           "-o", options, "-t", "20", "-w", "start")
        url = URL.create("postgresql+psycopg", username="p2_backend", password=password,
                         host="127.0.0.1", port=port, database="postgres")
        settings = {"options": "-c timezone=UTC -c search_path=public", "connect_timeout": 5}
        admin = create_engine(url, isolation_level="AUTOCOMMIT", connect_args=settings)
        try:
            with admin.connect() as db:
                db.exec_driver_sql(f'CREATE DATABASE "{TEST}"')
        finally:
            admin.dispose()

        engine = create_engine(url.set(database=TEST), connect_args=settings, hide_parameters=True)
        try:
            config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
            with engine.begin() as db:
                config.attributes["connection"] = db
                command.upgrade(config, "0002_project_title")
            yield engine
        finally:
            engine.dispose()
    finally:
        if (data / "postmaster.pid").exists():
            pg("pg_ctl", "-D", data, "-m", "fast", "-t", "20", "-w", "stop")


def test_postgres_prepare_preserves_rows_repeats_and_rolls_back(isolated_test_engine, monkeypatch):
    engine = isolated_test_engine
    principal = tool.m.principal
    baseline = {"client": 10, "project": 10, "email": 10, "rate": 20,
                "source": 5, "chunk": 5, "principal": 1}
    with engine.begin() as db:
        db.execute(principal.insert(), [dict(id=key, **value)
                                       for key, value in tool.OPTIONAL_PRINCIPALS.items()])
        before = tool.records(db, tool.BASE_TABLES)
    with engine.begin() as db:
        preview = tool.prepare(db)
        assert preview["existing_rows"] == 2
        assert preview["planned"] == baseline
        assert db.exec_driver_sql("SHOW transaction_read_only").scalar_one() == "on"

    validate = tool.validate_existing

    def fail_after_writes(db, revision):
        rows = validate(db, revision)
        if revision == "0003_production_plan":
            assert len(rows["project"]) == 10
            assert any(row["id"] == "DEMO-AGENT" for row in rows["principal"])
            raise tool.PreparationError("Injected failure after preparation writes")
        return rows

    with monkeypatch.context() as patch:
        patch.setattr(tool, "validate_existing", fail_after_writes)
        with pytest.raises(tool.PreparationError, match="Injected failure"):
            with engine.begin() as db:
                tool.prepare(db, apply=True)
    with engine.connect() as db:
        assert db.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one() == "0002_project_title"
        assert not tool.PLAN_TABLES.intersection(inspect(db).get_table_names(schema="public"))
        assert tool.records(db, tool.BASE_TABLES) == before

    with engine.begin() as db:
        applied = tool.prepare(db, apply=True)
        assert applied["planned"] == baseline
        assert applied["existing_rows_preserved"]
    with engine.connect() as db:
        assert db.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one() == "0003_production_plan"
        assert tool.PLAN_TABLES <= set(inspect(db).get_table_names(schema="public"))
        after = tool.records(db, tool.BASE_TABLES)
        assert {name: len(after[name]) for name in baseline} == dict(baseline, principal=3)
        principals = {row["id"]: row for row in after["principal"]}
        assert all(principals[row["id"]] == row for row in before["principal"])
        agent = principals["DEMO-AGENT"]
        assert (agent["kind"], agent["role"], agent["active"]) == ("agent", "agent", True)

    with engine.begin() as db:
        repeated = tool.prepare(db, apply=True)
        assert repeated["planned"] == dict.fromkeys(baseline, 0)
        assert repeated["chunks"]["inserted"] == 0
        assert all(counts["inserted"] == 0 for counts in repeated["seed"].values())
        assert repeated["existing_rows_preserved"]
    with engine.connect() as db:
        for name, rows in tool.records(db, tool.BASE_TABLES).items():
            assert len(rows) == len(after[name])
            assert all(row in after[name] for row in rows)
