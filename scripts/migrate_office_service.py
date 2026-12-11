"""Authorized maintenance entry point. Inspection is read-only by default."""
import argparse
from getpass import getpass, GetPassWarning
import os
from pathlib import Path
import warnings

from alembic import command
from alembic.config import Config
from sqlalchemy.exc import SQLAlchemyError

from backend.api.office_hosted import PRIOR_REVISION, PROJECT_REF, REVISION, hosted_url
from backend.db.connection import engine_for_url, verify_target

ROOT = Path(__file__).resolve().parents[1]


def business_counts(db):
    return tuple(db.exec_driver_sql("""
        SELECT (SELECT count(*) FROM public.client),
               (SELECT count(*) FROM public.project),
               (SELECT count(*) FROM public.principal)
    """).one())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--action", choices=("check", "upgrade", "downgrade"), default="check")
    parser.add_argument("--confirm")
    parser.add_argument("--expected-counts", nargs=3, type=int, metavar=("CLIENT", "PROJECT", "PRINCIPAL"))
    args = parser.parse_args()
    if args.action != "check" and (args.expected_counts is None or min(args.expected_counts) < 0):
        parser.error("Explicit approved client, project and principal counts are required")
    if args.action != "check" and args.confirm != f"{args.action}:{PROJECT_REF}:{REVISION}":
        parser.error("Explicit matching project and revision confirmation is required")
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        dsn = getpass("Supabase maintenance PostgreSQL URI: ")
    url = hosted_url(dsn, os.getenv("P2_OFFICE_SUPABASE_CA", ""), role="postgres")
    engine = engine_for_url(url.render_as_string(hide_password=False), hide_parameters=True)
    try:
        with engine.begin() as db:
            if args.action == "check":
                db.exec_driver_sql("SET TRANSACTION READ ONLY")
            else:
                db.exec_driver_sql("SELECT pg_advisory_xact_lock(hashtextextended('p2-office-migration', 0))")
            verify_target(db, None, hosted=True)
            heads = db.exec_driver_sql("SELECT version_num FROM public.alembic_version").scalars().all()
            if len(heads) != 1 or heads[0] not in (PRIOR_REVISION, REVISION):
                raise RuntimeError("Unexpected shared database migration revision")
            current = heads[0]
            if args.action != "check":
                db.exec_driver_sql("LOCK TABLE public.client, public.project, public.principal IN SHARE MODE")
            before = business_counts(db)
            print(f"Business counts (client, project, principal): {before}")
            if args.action == "check":
                print(f"Migration revision {current}")
                role_exists = db.exec_driver_sql(
                    "SELECT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='p2_office_runtime')"
                ).scalar_one()
                print(f"Office runtime role present: {role_exists}")
                print("Read-only inspection complete")
                return
            config = Config(str(ROOT / "alembic.ini"))
            config.attributes.update(connection=db, hosted_office=True)
            if before != tuple(args.expected_counts):
                raise RuntimeError("Approved business baseline does not match")
            if args.action == "upgrade" and current == PRIOR_REVISION:
                command.upgrade(config, REVISION)
            elif args.action == "downgrade" and current == REVISION:
                command.downgrade(config, PRIOR_REVISION)
            else:
                raise RuntimeError("Requested action does not match current revision")
            if business_counts(db) != before:
                raise RuntimeError("Business counts changed during Office migration")
    except SQLAlchemyError:
        raise SystemExit("Office migration inspection or operation failed; no change was committed") from None
    finally:
        engine.dispose()
    print("Office migration transaction completed")


if __name__ == "__main__":
    main()
