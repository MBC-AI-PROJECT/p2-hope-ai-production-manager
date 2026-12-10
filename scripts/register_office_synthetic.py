"""Provision only the three approved Office QA identities as maintenance."""
from getpass import getpass, GetPassWarning
import os
import warnings

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.api.office_candidate import register
from backend.api.office_hosted import REVISION, hosted_url
from backend.db.connection import engine_for_url, verify_target


def main():
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        url = hosted_url(getpass("Office maintenance PostgreSQL URI: "),
                         os.getenv("P2_OFFICE_SUPABASE_CA", ""), role="postgres")
        a = input("Existing synthetic client ID for STEP37-QA-A: ").strip()
        b = input("Existing synthetic client ID for STEP37-QA-B: ").strip()
        if not a or not b or a == b:
            raise SystemExit("Two distinct synthetic client IDs are required")
        accounts = (("STEP37-QA-A", "CLIENT", a), ("STEP37-QA-B", "CLIENT", b),
                    ("STEP37-QA-ADMIN", "ADMIN", None))
        passwords = [getpass(f"{name} password: ") for name, _, _ in accounts]
    if len(set(passwords)) != 3 or any(not 12 <= len(value) <= 256 for value in passwords):
        raise SystemExit("Use separate passwords of 12–256 characters")
    engine = engine_for_url(url.render_as_string(hide_password=False), hide_parameters=True)
    try:
        with engine.begin() as db:
            verify_target(db, None, hosted=True)
            if db.exec_driver_sql("SELECT version_num FROM public.alembic_version").scalars().all() != [REVISION]:
                raise SystemExit("Office migration revision mismatch")
            clients = set(db.execute(text("SELECT id FROM public.client WHERE synthetic AND id IN (:a,:b)"),
                                     {"a": a, "b": b}).scalars())
            if clients != {a, b}:
                raise SystemExit("Synthetic client validation failed")
            for (name, role, owner), password in zip(accounts, passwords, strict=True):
                register(db, name, role, owner, password)
    except SQLAlchemyError:
        raise SystemExit("Office QA registration failed; transaction rolled back") from None
    finally:
        engine.dispose()
    print("Three Office QA accounts registered")


if __name__ == "__main__":
    main()
