"""Read-only inspector, executed with the isolated Backend's Python.

Credentials are inherited in this child process only. No SQL mutation is exposed.
The Agent runtime does not import Backend modules or gain a database write tool.
"""
import hashlib
import json
import os
from pathlib import Path
import sys


def inspect_database():
    sys.path.insert(0, str(Path.cwd()))
    from sqlalchemy import select, text
    from backend.db.connection import TEST, engine_for, verify_target
    from backend.db import models as m
    import backend.db.plan_tables  # Include the official plan tables in preservation checks.
    if os.environ.get('P2_API_DATABASE') != TEST:
        raise RuntimeError('TEST required')
    engine = engine_for(TEST, prompt=False)
    try:
        with engine.begin() as db:
            db.exec_driver_sql('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
            verify_target(db, TEST)
            if db.exec_driver_sql('SELECT current_schema()').scalar_one() != 'public':
                raise RuntimeError('public required')
            principal = dict(db.execute(select(m.principal).where(m.principal.c.id=='DEMO-AGENT')).mappings().one())
            rows = {}
            counts = {}
            for name, table in m.metadata.tables.items():
                items = [dict(row) for row in db.execute(select(table)).mappings()]
                counts[name] = len(items)
                keys = list(table.primary_key.columns.keys())
                rows[name] = {json.dumps([row[k] for k in keys], default=str): hashlib.sha256(
                    json.dumps(row,sort_keys=True,ensure_ascii=False,default=str).encode()).hexdigest() for row in items}
            connections = [dict(row) for row in db.execute(text(
                "SELECT client_port, datname, usename FROM pg_stat_activity "
                "WHERE datname=current_database() AND usename=current_user AND pid<>pg_backend_pid()"
            )).mappings()]
            audit = [dict(row) for row in db.execute(select(m.audit_log)).mappings()]
            return dict(database=TEST, database_user='p2_backend', schema='public',
                principal=principal, row_hashes=rows, counts=counts, connections=connections, audit=audit,
                revision=db.exec_driver_sql('SELECT version_num FROM alembic_version').scalar_one())
    finally:
        engine.dispose()


if __name__ == '__main__':
    try:
        print(json.dumps(inspect_database(),ensure_ascii=True,default=str))
    except Exception:
        print(json.dumps({'error':'TEST_DATABASE_INSPECTION_FAILED'}))
        sys.exit(1)
