"""CLI guards and an opt-in preparation test on a fresh PostgreSQL cluster."""
import pytest
from sqlalchemy import inspect

from backend.db import prepare_test as tool
from postgres_cluster import migrate, new_engine, temporary_postgres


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
def isolated_test_engine(tmp_path, postgres_enabled):
    # The regression cluster stays at its own baseline while this tool migrates a fresh public.
    with temporary_postgres(tmp_path) as url:
        engine = new_engine(url)
        try:
            with engine.begin() as db:
                migrate(db, "0002_project_title")
            yield engine
        finally:
            engine.dispose()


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
