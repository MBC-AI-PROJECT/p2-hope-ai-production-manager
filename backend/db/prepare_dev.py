"""Preview or explicitly prepare the P2 DEV baseline without replacing existing rows."""
import argparse
from hashlib import file_digest
from pathlib import Path
import re
from typing import NotRequired, TypedDict

from sqlalchemy import inspect, select
from sqlalchemy.exc import SQLAlchemyError

from backend.db import models as m
from backend.db.connection import DEV, TEST, engine_for, verify_target
from backend.db.seed import EXPECTED, intake
from backend.rag.ingest_policies import ingest
from backend.rag.policy_documents import PolicyError, load_policies

REVISION = "0002_project_title"
CONFIRMATION = f"PREPARE {DEV}"
PRINCIPALS = {
    "DEMO-OPERATOR": {"kind": "human", "role": "operator", "active": True},
    "DEMO-AGENT": {"kind": "agent", "role": "agent", "active": True},
    "DEMO-APPROVER": {"kind": "human", "role": "approver", "active": True},
}
TABLES = tuple(sorted(name for name in m.metadata.tables if not name.startswith("production_plan")))
TARGET_TABLES = ("chunk", "principal")


class PreparationError(RuntimeError):
    pass


class PreparationReport(TypedDict):
    mode: str
    before: dict[str, int]
    planned: dict[str, int]
    after: NotRequired[dict[str, int]]
    existing_rows_preserved: NotRequired[bool]


def snapshot(db):
    result = {}
    for name in TABLES:
        table = m.metadata.tables[name]
        primary_key = tuple(table.primary_key.columns.keys())
        result[name] = {tuple(row[key] for key in primary_key): dict(row)
                        for row in db.execute(select(table)).mappings()}
    return result


def counts(rows):
    answer = {name: len(records) for name, records in rows.items()}
    answer["total"] = sum(answer.values())
    return answer


def verify_rows(rows, documents):
    for table, baseline in intake():
        existing = rows[table.name]
        if len(existing) != EXPECTED[table.name]:
            raise PreparationError(f"Unexpected initial row count in {table.name}")
        primary_key = tuple(table.primary_key.columns.keys())
        for record in baseline:
            saved = existing.get(tuple(record[key] for key in primary_key))
            if saved is None or any(saved[key] != value for key, value in record.items()):
                raise PreparationError(f"BE-01 baseline conflicts in {table.name}")

    docs = {doc.chunk_id: doc.row() for doc in documents.values()}
    for name, expected in (("chunk", docs), ("principal", PRINCIPALS)):
        for (key,), saved in rows[name].items():
            if key not in expected or any(saved[field] != value for field, value in expected[key].items()):
                raise PreparationError(f"Existing {name} conflicts with preparation")
    for name in set(TABLES) - EXPECTED.keys() - set(TARGET_TABLES):
        if rows[name]:
            raise PreparationError(f"Unexpected business activity in {name}")


def prepare(db, target, *, apply=False, confirmed=False) -> PreparationReport:
    """Run inside one caller-owned transaction. Only TEST may opt in without DEV confirmation."""
    if target not in (DEV, TEST) or (target == DEV and apply and not confirmed):
        raise PreparationError("Database target or confirmation rejected")
    db.exec_driver_sql("SET TRANSACTION ISOLATION LEVEL READ COMMITTED, READ WRITE" if apply else
                       "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
    try:
        verify_target(db, target)
    except RuntimeError:
        raise PreparationError("Database target identity mismatch") from None

    schema = db.exec_driver_sql("SELECT current_schema()").scalar_one()
    if target == DEV and schema != "public":
        raise PreparationError("DEV requires the public schema")
    expected_tables = {*TABLES, "alembic_version"}
    if set(inspect(db).get_table_names(schema=schema)) != expected_tables:
        raise PreparationError("Unexpected database table inventory")
    if apply:
        db.exec_driver_sql("SET LOCAL lock_timeout = '5s'")
        # All names come from fixed SQLAlchemy metadata or the Alembic table constant.
        names = ", ".join(db.dialect.identifier_preparer.quote(name) for name in sorted(expected_tables))
        db.exec_driver_sql("LOCK TABLE " + names + " IN SHARE ROW EXCLUSIVE MODE")
    if db.exec_driver_sql("SELECT version_num FROM alembic_version").scalars().all() != [REVISION]:
        raise PreparationError("Unexpected Alembic revision")

    documents = load_policies()
    before = snapshot(db)
    verify_rows(before, documents)
    planned = {"chunk": len(documents) - len(before["chunk"]),
               "principal": len(PRINCIPALS) - len(before["principal"])}
    summary: PreparationReport = {"mode": "apply" if apply else "dry-run", "before": counts(before), "planned": planned}
    if not apply:
        return summary

    result = ingest(db)
    for key, attributes in PRINCIPALS.items():
        if (key,) not in before["principal"]:
            db.execute(m.principal.insert().values(id=key, **attributes))

    after = snapshot(db)
    verify_rows(after, documents)
    if (result["inserted"] != planned["chunk"] or len(after["chunk"]) != len(documents)
            or len(after["principal"]) != len(PRINCIPALS)):
        raise PreparationError("Unexpected preparation result")
    for name in TABLES:
        if any(after[name].get(key) != record for key, record in before[name].items()):
            raise PreparationError(f"Existing data changed in {name}")
    summary["after"] = counts(after)
    summary["existing_rows_preserved"] = True
    return summary


def verify_backup(path, expected_hash):
    if not expected_hash or not re.fullmatch(r"[0-9a-fA-F]{64}", expected_hash):
        raise PreparationError("A valid backup SHA-256 is required")
    try:
        with path.open("rb") as stream:
            actual = file_digest(stream, "sha256").hexdigest()
    except OSError:
        raise PreparationError("Backup file is unavailable") from None
    if actual != expected_hash.lower():
        raise PreparationError("Backup SHA-256 mismatch")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", choices=[DEV], default=DEV)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm")
    parser.add_argument("--backup", type=Path)
    parser.add_argument("--backup-sha256")
    args = parser.parse_args(argv)
    try:
        if args.apply:
            if args.confirm != CONFIRMATION or args.backup is None:
                raise PreparationError("Apply requires DEV confirmation and verified backup")
            verify_backup(args.backup, args.backup_sha256)
        engine = engine_for(args.database)
        try:
            with engine.begin() as db:
                result = prepare(db, args.database, apply=args.apply, confirmed=args.apply)
        finally:
            engine.dispose()
    except PreparationError as error:
        parser.exit(1, f"ERROR: {error}\n")
    except (SQLAlchemyError, PolicyError, RuntimeError, ValueError, OSError, EOFError):
        parser.exit(1, "ERROR: database, authentication or policy precheck failed\n")
    print(result)


if __name__ == "__main__":
    main()
