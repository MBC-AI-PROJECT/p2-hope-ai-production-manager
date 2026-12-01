"""Connection settings for the two P2 databases."""
import argparse
import getpass
import os

from sqlalchemy import URL, create_engine, text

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


def verify_target(connection, name):
    found = connection.execute(text("select current_database(), current_user, current_setting('TimeZone'), current_setting('server_encoding')")).one()
    if tuple(found) != (name, "p2_backend", "UTC", "UTF8"):
        raise RuntimeError("Unexpected PostgreSQL database, user, time zone or encoding")
