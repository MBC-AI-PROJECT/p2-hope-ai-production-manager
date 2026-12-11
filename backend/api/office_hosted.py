"""Explicit Supabase Office app. Startup is read-only and never provisions data."""
from contextlib import asynccontextmanager
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import make_url, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError

from backend.api.office_candidate import _office_app
from backend.db.connection import engine_for_url, verify_target

PROJECT_REF = "rpttezfaefshyjqcnnnu"
RUNTIME = "p2_office_runtime"
REVISION = "0008_office_requirements_read"
PRIOR_REVISION = "0007_office_service"


def hosted_url(value: str, ca: str, *, role: str = RUNTIME) -> URL:
    try:
        url = make_url(value)
        host = url.host or ""
        direct = host == f"db.{PROJECT_REF}.supabase.co" and url.username == role
        pooled = (
            re.fullmatch(r"aws-[0-9]+-ap-northeast-2\.pooler\.supabase\.com", host) is not None
            and url.username == f"{role}.{PROJECT_REF}"
        )
        if (url.drivername not in ("postgresql", "postgresql+psycopg") or not (direct or pooled)
                or url.port not in (None, 5432) or url.database != "postgres" or not url.password
                or not ca or not Path(ca).is_file()):
            raise ValueError
    except (ValueError, SQLAlchemyError, OSError):
        raise RuntimeError("Invalid Supabase Office target, role, port or CA setting") from None
    # Rebuild options rather than accepting DSN overrides for host, TLS, etc.
    return url.set(port=5432, query={"sslmode": "verify-full", "sslrootcert": str(Path(ca).resolve()),
                                     "gssencmode": "disable"})


def browser_origin(value: str) -> str:
    try:
        parsed = urlsplit(value)
        port = parsed.port
        if ((port is None or port > 0) and parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password
                and not parsed.path and not parsed.query and not parsed.fragment
                and (
    parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
    or value == "https://127.0.0.1:5176"
)
and value == f"https://{parsed.netloc}"):
            return value
    except ValueError:
        pass
    raise RuntimeError("Set P2_OFFICE_PUBLIC_ORIGIN to the exact HTTPS browser origin")


def check_ready(db) -> None:
    verify_target(db, None, hosted=True)
    revisions = db.exec_driver_sql("SELECT version_num FROM public.alembic_version").scalars().all()
    if revisions != [REVISION]:
        raise RuntimeError("Office service requires revision " + REVISION)
    safe_role = db.exec_driver_sql("""
        SELECT NOT r.rolsuper AND NOT r.rolbypassrls AND NOT r.rolcreaterole AND NOT r.rolcreatedb AND NOT r.rolreplication
              AND NOT EXISTS (SELECT 1 FROM pg_auth_members WHERE member=r.oid)
        FROM pg_roles r WHERE rolname=current_user
    """).scalar_one()
    protected = db.exec_driver_sql("""
        SELECT count(*)=3 AND bool_and(c.relrowsecurity AND c.relowner <> (current_user::regrole)::oid)
        FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='office' AND c.relkind='r' AND c.relname IN ('account','session','message')
    """).scalar_one()
    exposed = db.exec_driver_sql("""
        SELECT EXISTS (
          SELECT 1 FROM pg_roles r WHERE r.rolname IN ('anon','authenticated','service_role')
          AND (has_schema_privilege(r.oid,'office','USAGE') OR has_schema_privilege(r.oid,'office','CREATE'))
        )
    """).scalar_one()
    if not safe_role or not protected or exposed or db.exec_driver_sql(
        "SELECT NOT has_schema_privilege('office','CREATE')"
    ).scalar_one() is not True:
        raise RuntimeError("Office schema access or runtime role is unsafe")
    required_policies = {
        ("client", "office_runtime_client_read", "SELECT"),
        ("project", "office_runtime_project_read", "SELECT"),
        ("project", "office_runtime_project_insert", "INSERT"),
        ("alembic_version", "office_runtime_revision_read", "SELECT"),
    }
    policies = set(db.exec_driver_sql("""
        SELECT tablename::text, policyname::text, cmd
        FROM pg_policies WHERE schemaname='public'
          AND roles = ARRAY[current_user::name] AND permissive='PERMISSIVE'
    """))
    if not required_policies <= policies:
        raise RuntimeError("Required Office runtime RLS policies are missing")
    for table, required, denied in (
        ("office.account", ("SELECT",), ("INSERT", "UPDATE", "DELETE", "TRUNCATE")),
        ("office.session", ("SELECT", "INSERT", "DELETE"), ("UPDATE", "TRUNCATE")),
        ("office.message", ("SELECT", "INSERT"), ("UPDATE", "DELETE", "TRUNCATE")),
        ("public.client", (), ("INSERT", "UPDATE", "DELETE", "TRUNCATE")),
        ("public.project", (), ("UPDATE", "DELETE", "TRUNCATE")),
    ):
        for permission in required + denied:
            allowed = db.execute(text("SELECT has_table_privilege(:table, :permission)"),
                                 {"table": table, "permission": permission}).scalar_one()
            if allowed != (permission in required):
                raise RuntimeError("Office runtime table privileges are incomplete or excessive")
        deny_columns = [p for p in denied if p in {"INSERT", "UPDATE"}]
        for permission in deny_columns:
            if db.execute(text("SELECT has_any_column_privilege(:table, :permission)"),
                          {"table": table, "permission": permission}).scalar_one():
                raise RuntimeError("Office runtime column privileges are excessive")
    for table, required in {
        "public.client": {"SELECT": "id synthetic"},
        "public.project": {"SELECT": "id client_id title revision status requirements_json",
                           "INSERT": "id client_id project_family_id title status revision requirements_json synthetic"},
    }.items():
        for permission, columns in required.items():
            allowed = db.execute(text("""
                SELECT bool_and(has_column_privilege(:table, c, :permission))
                FROM unnest(string_to_array(:columns, ' ')) AS c
            """), {"table": table, "columns": columns, "permission": permission}).scalar_one()
            if allowed is not True:
                raise RuntimeError("Office runtime project or client grants are incomplete")
    db.exec_driver_sql("SELECT id, role, client_id, salt, verifier FROM office.account LIMIT 0")
    db.exec_driver_sql("SELECT digest, account_id, expires_at FROM office.session LIMIT 0")
    db.exec_driver_sql(
        "SELECT message_id, project_id, author, body, created_at, request_key, request_hash FROM office.message LIMIT 0"
    )


def create_app():
    if os.getenv("P2_OFFICE_MODE") != "supabase" or os.getenv("P2_DB_TARGET") != "supabase":
        raise RuntimeError("Explicitly select Supabase Office service mode")
    origin = browser_origin(os.getenv("P2_OFFICE_PUBLIC_ORIGIN", ""))
    url = hosted_url(os.getenv("DATABASE_URL", ""), os.getenv("P2_OFFICE_SUPABASE_CA", ""))
    engine = engine_for_url(url.render_as_string(hide_password=False), hide_parameters=True)

    @asynccontextmanager
    async def lifespan(_app):
        try:
            try:
                with engine.begin() as db:
                    db.exec_driver_sql("SET TRANSACTION READ ONLY")
                    check_ready(db)
            except SQLAlchemyError:
                raise RuntimeError("Office database connection or schema check failed") from None
            yield
        finally:
            engine.dispose()

    def verify_connection(db):
        try:
            verify_target(db, None, hosted=True)
        except RuntimeError:
            raise HTTPException(503, "Office database unavailable") from None

    app = _office_app(engine, verify_connection, {origin},
                      secure=True, lifespan=lifespan)

    @app.exception_handler(SQLAlchemyError)
    async def database_unavailable(_request: Request, _error: SQLAlchemyError):
        return JSONResponse({"detail": "Office database unavailable"}, status_code=503,
                            headers={"Cache-Control": "no-store"})

    return app
