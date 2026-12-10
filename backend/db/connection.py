"""Connection settings for the two P2 databases."""
import argparse
import getpass
import os

from sqlalchemy import URL, create_engine, make_url, text

DEV = "p2_production_manager"
TEST = "p2_production_manager_test"


def database(parser, *, test_only=False):
    parser.add_argument("--database", choices=[TEST] if test_only else [DEV, TEST], default=TEST)
    return parser.parse_args().database


def engine_for(name, *, prompt=True):
    if name not in (DEV, TEST):
        raise ValueError("Unrecognized P2 database")
    password = os.environ.get("P2_DB_PASSWORD")
    if not password:
        if not prompt:
            raise RuntimeError("P2_DB_PASSWORD is unavailable")
        password = getpass.getpass("p2_backend DB password: ")
    return create_engine(URL.create("postgresql+psycopg", username="p2_backend",
                                    password=password, host="localhost", port=5432, database=name),
                         connect_args={"options": "-c timezone=UTC -c search_path=public", "connect_timeout": 5})


def engine_for_url(database_url, *, hide_parameters=False):
    url = make_url(database_url)
    if url.drivername not in ("postgresql", "postgresql+psycopg"):
        raise ValueError("DATABASE_URL must use PostgreSQL")
    if not all((url.host, url.database, url.username, url.password)):
        raise ValueError("DATABASE_URL must include the PostgreSQL connection settings")
    if url.query.get("sslmode", "require") not in ("require", "verify-ca", "verify-full"):
        raise ValueError("DATABASE_URL requires TLS")
    url = url.set(drivername="postgresql+psycopg")
    return create_engine(
        url,
        pool_pre_ping=True,
        hide_parameters=hide_parameters,
        connect_args={"options": "-c timezone=UTC -c search_path=public", "connect_timeout": 5,
                      "sslmode": url.query.get("sslmode", "require")},
    )


def verify_target(connection, name, *, hosted=False):
    expected_role = "p2_backend"
    if hosted:
        url = connection.engine.url
        name = url.database
        expected_role = url.username
        if url.host.endswith(".pooler.supabase.com"):
            expected_role = expected_role.rsplit(".", 1)[0]
    found = connection.execute(text("select current_database(), current_user, current_setting('TimeZone'), current_setting('server_encoding')")).one()
    if tuple(found) != (name, expected_role, "UTC", "UTF8"):
        raise RuntimeError("Unexpected PostgreSQL database, user, time zone or encoding")
