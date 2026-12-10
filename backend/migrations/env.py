from alembic import context
from sqlalchemy import inspect

from backend.db.connection import DEV, TEST, engine_for, verify_target
from backend.db.models import metadata

if context.is_offline_mode():
    raise RuntimeError("Use the verified local P2 connection for migrations")

config = context.config
name = context.get_x_argument(as_dictionary=True).get("database", TEST)
provided = config.attributes.get("connection")


def migrate(connection):
    hosted = provided is not None and any(config.attributes.get(key) is True
                                         for key in ("hosted_reference", "hosted_analytics", "hosted_office"))
    verify_target(connection, name, hosted=hosted)
    tables = set(inspect(connection).get_table_names(schema="public"))
    if tables and "alembic_version" not in tables:
        raise RuntimeError("Expected an empty public schema for initial migration")
    context.configure(connection=connection, target_metadata=metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


if provided is not None:
    migrate(provided)
else:
    engine = engine_for(name)
    try:
        with engine.begin() as connection:
            migrate(connection)
    finally:
        engine.dispose()
