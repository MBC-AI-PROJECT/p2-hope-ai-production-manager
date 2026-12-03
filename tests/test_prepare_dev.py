"""CLI guards and isolated TEST PostgreSQL preparation checks."""
import hashlib
from importlib import import_module
import os
from uuid import uuid4

from alembic.migration import MigrationContext
from alembic.operations import Operations
import pytest
from sqlalchemy import event

from backend.db import models as m, prepare_dev as tool
from backend.db.connection import DEV, TEST, engine_for, verify_target
from backend.db.seed import seed
from backend.rag.policy_documents import PolicyError, load_policies


@pytest.mark.parametrize("arguments", [("--apply",), ("--apply", "--confirm", tool.CONFIRMATION),
    ("--database", TEST), ("--database", "p2_production_manager_restore_check")])
def test_cli_refuses_unsafe_invocation(arguments, monkeypatch):
    monkeypatch.setattr(tool, "engine_for", lambda *args: pytest.fail("Unexpected connection"))
    with pytest.raises(SystemExit) as failure:
        tool.main(arguments)
    assert failure.value.code in (1, 2)


def test_backup_fingerprint_and_confirmation(tmp_path):
    backup = tmp_path / "backup.dump"
    backup.write_bytes(b"example")
    tool.verify_backup(backup, hashlib.sha256(b"example").hexdigest().upper())
    with pytest.raises(tool.PreparationError, match="mismatch"):
        tool.verify_backup(backup, "0"*64)
    with pytest.raises(tool.PreparationError, match="confirmation"):
        tool.prepare(None, DEV, apply=True)


def test_target_mismatch_before_reads(monkeypatch):
    def mismatch(db, target):
        raise RuntimeError("Private connection diagnostics")

    class Connection:
        def exec_driver_sql(self, sql):
            assert sql.endswith("READ ONLY")

    monkeypatch.setattr(tool, "verify_target", mismatch)
    with pytest.raises(tool.PreparationError, match="identity mismatch"):
        tool.prepare(Connection(), DEV)


@pytest.fixture
def isolated():
    if os.getenv("P2_RUN_DB_TESTS") != "1" or not os.getenv("P2_DB_PASSWORD"):
        pytest.skip("Dedicated TEST credentials and opt-in required")
    engine = engine_for(TEST, prompt=False)
    schema = "prepare_dev_" + uuid4().hex
    with engine.begin() as db:
        verify_target(db, TEST)
        db.exec_driver_sql(f"CREATE SCHEMA {schema}")
    engine.dispose()

    @event.listens_for(engine, "connect")
    def configure(db, record):
        db.autocommit = True
        try:
            db.execute(f"SET search_path TO {schema}")
        finally:
            db.autocommit = False

    try:
        with engine.begin() as db:
            verify_target(db, TEST)
            with Operations.context(MigrationContext.configure(db)):
                for revision in ("0001_be02", "0002_project_title"):
                    import_module("backend.migrations.versions." + revision).upgrade()
            db.exec_driver_sql("CREATE TABLE alembic_version (version_num varchar(32) PRIMARY KEY)")
            db.exec_driver_sql("INSERT INTO alembic_version VALUES (%s)", (tool.REVISION,))
            seed(db)
        yield engine
    finally:
        with engine.begin() as db:
            verify_target(db, TEST)
            db.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
        engine.dispose()


def test_postgres_dry_run_apply_preserve_and_repeat(isolated):
    with isolated.begin() as db:
        before = tool.snapshot(db)
    with isolated.begin() as db:
        preview = tool.prepare(db, TEST)
        assert db.exec_driver_sql("SHOW transaction_read_only").scalar_one() == "on"
        assert preview["before"]["total"] == 55 and preview["planned"] == {"chunk": 5, "principal": 3}
    with isolated.begin() as db:
        assert tool.snapshot(db) == before
    with isolated.begin() as db:
        result = tool.prepare(db, TEST, apply=True)
        assert "after" in result and result["after"]["total"] == 63
        assert "existing_rows_preserved" in result and result["existing_rows_preserved"]
    with isolated.begin() as db:
        enrolled = tool.snapshot(db)
        assert {k:v for k,v in enrolled.items() if k not in tool.TARGET_TABLES} == {
            k:v for k,v in before.items() if k not in tool.TARGET_TABLES}
    with isolated.begin() as db:
        assert tool.prepare(db, TEST, apply=True)["planned"] == {"chunk": 0, "principal": 0}
    with isolated.begin() as db:
        assert tool.snapshot(db) == enrolled


@pytest.mark.parametrize("conflict", ["principal", "source", "chunk", "original"])
def test_postgres_conflicts_fail_without_writes(isolated, monkeypatch, conflict):
    with isolated.begin() as db:
        if conflict == "principal":
            db.execute(m.principal.insert().values(id="DEMO-OPERATOR", kind="human", role="viewer", active=True))
        elif conflict == "source":
            db.execute(m.source.update().where(m.source.c.id == "POL-01").values(review_status="pending"))
        elif conflict == "chunk":
            doc = load_policies()["POL-01"]
            db.execute(m.chunk.insert().values(**dict(doc.row(), text="corrupted")))
        before = tool.snapshot(db)
    if conflict == "original":
        def mismatch():
            raise PolicyError("policy file hash mismatch")
        monkeypatch.setattr(tool, "load_policies", mismatch)
    with pytest.raises((tool.PreparationError, PolicyError)):
        with isolated.begin() as db:
            tool.prepare(db, TEST, apply=True)
    with isolated.begin() as db:
        assert tool.snapshot(db) == before


def test_postgres_first_writes_are_rolled_back(isolated, monkeypatch):
    real_ingest = tool.ingest

    def fail_after_chunks(db):
        result = real_ingest(db)
        assert result["inserted"] == 5
        db.execute(m.principal.insert().values(id="DEMO-OPERATOR", kind="human", role="operator", active=True))
        raise tool.PreparationError("synthetic mid-transaction failure")

    monkeypatch.setattr(tool, "ingest", fail_after_chunks)
    with pytest.raises(tool.PreparationError, match="mid-transaction"):
        with isolated.begin() as db:
            tool.prepare(db, TEST, apply=True)
    with isolated.begin() as db:
        assert tool.counts(tool.snapshot(db))["total"] == 55
