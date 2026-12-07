"""Preview or explicitly prepare the clean TEST public schema for local Agent integration."""
import argparse
from importlib import import_module
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, select
from sqlalchemy.exc import SQLAlchemyError

from backend.db import models as m
from backend.db.connection import TEST, engine_for, verify_target
from backend.db.prepare_dev import PRINCIPALS as DEMO_PRINCIPALS
from backend.db.seed import intake
from backend.rag.ingest_policies import ingest
from backend.rag.policy_documents import PolicyError, load_policies

CONFIRMATION = f"PREPARE {TEST}"
PLAN_TABLES = {table.name for table in import_module("backend.db.plan_tables").PLAN_TABLES}
BASE_TABLES = set(m.metadata.tables) - PLAN_TABLES
PREPARED_PRINCIPALS = {"DEMO-AGENT": DEMO_PRINCIPALS["DEMO-AGENT"]}
OPTIONAL_PRINCIPALS = {key: DEMO_PRINCIPALS[key]
                       for key in ("DEMO-OPERATOR", "DEMO-APPROVER")}


class PreparationError(RuntimeError):
    pass


def records(connection, tables):
    return {name: [dict(row) for row in connection.execute(select(m.metadata.tables[name])).mappings()]
            for name in sorted(tables)}


def expected_seed():
    expected = {table.name: {tuple(row[key] for key in table.primary_key.columns.keys()): row
                             for row in rows} for table, rows in intake()}
    return expected


def validate_existing(connection, revision):
    schema = connection.exec_driver_sql("SELECT current_schema()").scalar_one()
    if schema != "public":
        raise PreparationError("TEST preparation requires the public schema")
    tables = set(inspect(connection).get_table_names(schema=schema))
    expected_tables = BASE_TABLES | {"alembic_version"}
    if revision == "0003_production_plan":
        expected_tables |= PLAN_TABLES
    if tables != expected_tables:
        raise PreparationError("Unexpected TEST public table inventory")
    versions = connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalars().all()
    if versions != [revision] or revision not in ("0002_project_title", "0003_production_plan"):
        raise PreparationError("Unexpected TEST Alembic revision")

    existing = records(connection, BASE_TABLES)
    expected = expected_seed()
    for name, rows in existing.items():
        keys = tuple(m.metadata.tables[name].primary_key.columns.keys())
        found = {tuple(row[key] for key in keys): row for row in rows}
        if name in expected:
            baseline = expected[name]
            if found and (set(found) != set(baseline) or any(
                    any(found[key].get(field) != value for field, value in row.items())
                    for key, row in baseline.items())):
                raise PreparationError(f"Existing {name} seed rows differ from the approved synthetic baseline")
            allowed = dict(baseline) if found else {}
        else:
            allowed = {}
        if name == "chunk":
            docs = load_policies()
            allowed.update({(doc.chunk_id,): doc.row() for doc in docs.values()})
        if name == "principal":
            allowed.update({(key,): dict(id=key, **value) for key, value in
                            {**PREPARED_PRINCIPALS, **OPTIONAL_PRINCIPALS}.items()})
        if any(key not in allowed or any(row[field] != value for field, value in allowed[key].items())
               for key, row in found.items()):
            raise PreparationError(f"Unexpected or conflicting existing data in {name}")
    if revision == "0003_production_plan":
        for name in PLAN_TABLES:
            if connection.exec_driver_sql(f'SELECT count(*) FROM "{name}"').scalar_one():
                raise PreparationError("Production Plan activity exists; TEST preparation is refused")
    return existing


def prepare(connection, *, apply=False):
    connection.exec_driver_sql("SET TRANSACTION ISOLATION LEVEL READ COMMITTED, READ WRITE" if apply else
                               "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
    verify_target(connection, TEST)
    revision = connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one_or_none()
    before = validate_existing(connection, revision)
    if apply:
        connection.exec_driver_sql("SET LOCAL lock_timeout = '5s'")
        names = set(BASE_TABLES) | {"alembic_version"}
        if revision == "0003_production_plan":
            names |= PLAN_TABLES
        quoted = ", ".join(connection.dialect.identifier_preparer.quote(name)
                            for name in sorted(names))
        connection.exec_driver_sql("LOCK TABLE " + quoted + " IN SHARE ROW EXCLUSIVE MODE")
        revision = connection.exec_driver_sql(
            "SELECT version_num FROM alembic_version").scalar_one_or_none()
        before = validate_existing(connection, revision)
    documents = load_policies()
    seeded = expected_seed()
    current = records(connection, BASE_TABLES)
    planned = {name: sum(1 for key in rows if not any(
        tuple(existing.get(field) for field in m.metadata.tables[name].primary_key.columns.keys()) == key
        for existing in current[name])) for name, rows in seeded.items()}
    chunk_rows = current["chunk"]
    principal_ids = {row["id"] for row in current["principal"]}
    planned["chunk"] = len(documents) - len(chunk_rows)
    planned["principal"] = len(PREPARED_PRINCIPALS.keys() - principal_ids)
    result = {"mode": "apply" if apply else "dry-run", "database": TEST,
              "schema": "public", "revision_before": revision,
              "planned": planned, "existing_rows": sum(map(len, current.values()))}
    if not apply:
        return result

    if revision == "0002_project_title":
        config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
        config.attributes["connection"] = connection
        command.upgrade(config, "0003_production_plan")
    try:
        seed_result = import_module("backend.db.seed").seed(connection)
        chunks = ingest(connection)
        for key, value in PREPARED_PRINCIPALS.items():
            saved = connection.execute(select(m.principal).where(m.principal.c.id == key)).mappings().one_or_none()
            expected = dict(id=key, **value)
            if saved is None:
                connection.execute(m.principal.insert().values(**expected))
            elif any(saved[field] != item for field, item in expected.items()):
                raise PreparationError("DEMO-AGENT principal conflicts with the approved TEST identity")
    except (ValueError, PolicyError):
        raise PreparationError("Synthetic seed or policy registration failed") from None

    validate_existing(connection, "0003_production_plan")
    after = records(connection, BASE_TABLES)
    for name, rows in before.items():
        keys = tuple(m.metadata.tables[name].primary_key.columns.keys())
        updated = {tuple(row[key] for key in keys): row for row in after[name]}
        if any(updated.get(tuple(row[key] for key in keys)) != row for row in rows):
            raise PreparationError(f"Existing rows changed in {name}")
    result.update(revision_after="0003_production_plan", seed=seed_result,
                  chunks=chunks, existing_rows_preserved=True)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", choices=[TEST], default=TEST)
    parser.add_argument("--apply", action="store_true", help="Apply only after the exact TEST confirmation")
    parser.add_argument("--confirm")
    args = parser.parse_args(argv)
    if args.apply and args.confirm != CONFIRMATION:
        parser.error(f"--apply requires --confirm '{CONFIRMATION}'")
    engine = engine_for(TEST)
    try:
        with engine.begin() as connection:
            result = prepare(connection, apply=args.apply)
    except PreparationError as error:
        parser.exit(1, f"ERROR: {error}\n")
    except (SQLAlchemyError, PolicyError, RuntimeError, ValueError, OSError):
        parser.exit(1, "ERROR: TEST identity, schema, migration or seed precheck failed\n")
    finally:
        engine.dispose()
    print(result)


if __name__ == "__main__":
    main()
