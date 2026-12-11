from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from http.cookies import SimpleCookie
from secrets import token_urlsafe
from types import SimpleNamespace
from unittest.mock import Mock

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
import pytest

from backend.api import office_hosted as service


def settings(monkeypatch, tmp_path):
    ca = tmp_path / "ca.pem"
    ca.touch()
    password = token_urlsafe(32)
    url = f"postgresql://{service.RUNTIME}.{service.PROJECT_REF}:{password}@aws-0-ap-northeast-2.pooler.supabase.com/postgres"
    monkeypatch.setenv("P2_OFFICE_MODE", "supabase")
    monkeypatch.setenv("P2_DB_TARGET", "supabase")
    monkeypatch.setenv("P2_OFFICE_SUPABASE_CA", str(ca))
    monkeypatch.setenv("P2_OFFICE_PUBLIC_ORIGIN", "https://office.example.org")
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.delenv("P2_OFFICE_PM_ENABLED", raising=False)
    monkeypatch.delenv("P2_OFFICE_READER_ENABLED", raising=False)
    return url, str(ca)


def test_service_url_restricts_role_project_and_transport(monkeypatch, tmp_path):
    url, ca = settings(monkeypatch, tmp_path)
    parsed = service.hosted_url(url + "?sslmode=disable&hostaddr=127.0.0.1", ca)
    assert parsed.query["sslmode"] == "verify-full"
    assert "hostaddr" not in parsed.query
    assert parsed.port == 5432
    for wrong in (url.replace(service.PROJECT_REF, "otherproject"),
                  url.replace(service.RUNTIME, "postgres"), url.replace(".com/", ".com:6543/"),
                  url.replace("aws-0-ap-northeast-2.pooler.supabase.com", "127.0.0.1")):
        with pytest.raises(RuntimeError, match="target"):
            service.hosted_url(wrong, ca)
    with pytest.raises(RuntimeError, match="target"):
        service.hosted_url(url, "")


def test_missing_migration_stops_startup_without_local_fallback(monkeypatch, tmp_path):
    settings(monkeypatch, tmp_path)
    db = Mock()
    db.exec_driver_sql.return_value.scalars.return_value.all.return_value = [service.PRIOR_REVISION]

    @contextmanager
    def begin():
        yield db

    engine = SimpleNamespace(begin=begin, dispose=Mock())
    connect = Mock(return_value=engine)
    monkeypatch.setattr(service, "engine_for_url", connect)
    monkeypatch.setattr(service, "verify_target", Mock())
    with pytest.raises(RuntimeError, match=service.REVISION):
        with TestClient(service.create_app()):
            pytest.fail("Server started without Office migration")
    assert db.exec_driver_sql.call_args_list[0].args == ("SET TRANSACTION READ ONLY",)
    engine.dispose.assert_called_once()
    monkeypatch.setenv("P2_DB_TARGET", "local")
    with pytest.raises(RuntimeError, match="Explicitly"):
        service.create_app()
    assert connect.call_count == 1


@pytest.mark.parametrize("username, role", [("fixture-admin", "ADMIN"), ("fixture-client", "CLIENT")])
def test_office_https_session_lifecycle(monkeypatch, tmp_path, username, role):
    from backend.api.office_candidate import verifier

    settings(monkeypatch, tmp_path)
    password = token_urlsafe(24)
    salt = b"x" * 16
    account = {
        "salt": salt, "verifier": verifier(password, salt), "id": username, "role": role,
        "client_id": "client-a" if role == "CLIENT" else None,
    }
    identity = {key: account[key] for key in ("id", "role", "client_id")}
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    legacy = token_urlsafe(32)
    sessions: dict[str, datetime | None] = {
        sha256(legacy.encode()).hexdigest(): now + timedelta(minutes=30)
    }
    db = Mock()

    def execute(statement, params):
        sql = " ".join(str(statement).split())
        result = Mock()
        if sql.startswith("SELECT * FROM office.account"):
            row = account if params["id"] == username else None
        elif sql.startswith("SELECT a.id,a.role,a.client_id FROM office.session"):
            assert "s.expires_at = TIMESTAMPTZ 'infinity'" in sql
            assert "clock_timestamp" not in sql
            stored = sessions.get(params["digest"], now)
            row = identity if stored is None else None
        elif sql == "DELETE FROM office.session WHERE digest=:old":
            sessions.pop(params["old"], None)
            return result
        elif sql == "DELETE FROM office.session WHERE digest=:digest":
            sessions.pop(params["digest"], None)
            return result
        elif sql.startswith("INSERT INTO office.session"):
            assert "TIMESTAMPTZ 'infinity'" in sql
            assert params["id"] == username
            sessions[params["digest"]] = None
            return result
        elif sql.startswith("SELECT id AS project_id, title, revision, status, requirements_json AS requirements FROM public.project"):
            assert "client_id=:client OR :admin" in sql
            owner = {"project-a": "client-a", "project-b": "client-b"}[params["key"]]
            assert params["client"] == account["client_id"]
            assert params["admin"] == (role == "ADMIN")
            row = {
                "project_id": params["key"],
                "title": "TEST PROJECT",
                "revision": 1,
                "status": "inquiry",
                "requirements": {
                    "video_type": None,
                    "budget_krw": 5000000,
                    "shoot_date": "2026-12-10",
                    "location_label": None,
                    "delivery_date": None,
                    "deliverable_spec": None,
                    "missing_fields": [
                        "video_type",
                        "location_label",
                        "delivery_date",
                        "deliverable_spec"
                    ]
                }
            } if params["admin"] or owner == params["client"] else None
        else:
            raise AssertionError(f"Unexpected SQL: {sql}")
        result.mappings.return_value.first.return_value = row
        return result

    db.execute.side_effect = execute

    @contextmanager
    def begin():
        yield db

    @contextmanager
    def connect():
        yield SimpleNamespace(begin=begin, execute=db.execute)

    engine = SimpleNamespace(begin=begin, connect=connect, dispose=Mock())
    monkeypatch.setattr(service, "engine_for_url", Mock(return_value=engine))
    monkeypatch.setattr(service, "verify_target", Mock())
    monkeypatch.setattr(service, "check_ready", Mock())
    prefix = "/api/v1/office"
    origin = "https://office.example.org"
    csrf = {"X-Office-Request": "1", "Origin": origin}
    cookie_name = "p2_office_session"
    with TestClient(service.create_app(), base_url=origin) as http:
        login = prefix + "/login"
        session = prefix + "/session"
        logout = prefix + "/logout"
        payload = {"username": username, "password": password}
        assert http.get(session).status_code == 401
        for invalid in ({"X-Office-Request": "1"}, {"Origin": origin},
                        {**csrf, "Origin": "null"}, {**csrf, "Origin": "https://foreign.invalid"}):
            assert http.post(login, json=payload, headers=invalid).status_code == 403
        assert http.post(login, json=dict(payload, password="different"), headers=csrf).status_code == 401
        assert http.post(login, json=dict(payload, role="ADMIN"), headers=csrf).status_code == 422
        with TestClient(http.app, base_url=origin) as old:
            old.cookies.set(cookie_name, legacy, path=prefix)
            assert old.get(session).status_code == 401
            accepted = old.post(login, json=payload, headers=csrf)
            login_cookie = SimpleCookie()
            login_cookie.load(accepted.headers["set-cookie"])
            attrs = login_cookie[cookie_name]
            assert accepted.json() == {"role": role}
            assert attrs["secure"] and attrs["httponly"] and attrs["samesite"] == "strict"
            assert attrs["path"] == prefix and not attrs["expires"] and not attrs["max-age"]
            assert http.get(session, headers={"Cookie": f"{cookie_name}={legacy}"}).status_code == 401
            for elapsed in (timedelta(minutes=31), timedelta(days=90)):
                now += elapsed
                assert old.get(session).json() == {"role": role}
            if role == "CLIENT":
                assert old.get(prefix + "/inquiries").status_code == 403
            response = old.get(prefix + "/projects/project-a")

            assert response.status_code == 200

            requirements = response.json()["requirements"]

            assert requirements["budget_krw"] == 5000000
            assert requirements["shoot_date"] == "2026-12-10"
            assert old.get(prefix + "/projects/project-b").status_code == (200 if role == "ADMIN" else 404)
            assert old.post(logout, headers={**csrf, "Origin": "https://foreign.invalid"}).status_code == 403
            logged_out = old.post(logout, headers=csrf)
            assert logged_out.json() == {"logged_out": True}
            deletion = SimpleCookie()
            deletion.load(logged_out.headers["set-cookie"])
            assert deletion[cookie_name]["max-age"] == "0" and deletion[cookie_name]["path"] == prefix
            assert old.get(session).status_code == 401
            assert http.get(session, headers={"Cookie": f"{cookie_name}={attrs.value}"}).status_code == 401
            assert http.get(session, headers={"Cookie": f"{cookie_name}=invalid"}).status_code == 401
            assert not sessions


def test_office_migration_is_single_head():
    scripts = ScriptDirectory.from_config(Config("alembic.ini"))
    assert scripts.get_heads() == [service.REVISION]
    migration = scripts.get_revision(service.REVISION)
    assert migration is not None and migration.down_revision == service.PRIOR_REVISION

def test_office_migration_requires_role_and_only_owns_new_public_policies(monkeypatch):
    from importlib import import_module

    migration = import_module("backend.migrations.versions.0007_office_service")
    db = Mock()
    monkeypatch.setattr(migration.op, "get_bind", lambda: db)
    db.exec_driver_sql.return_value.scalar_one.return_value = False
    with pytest.raises(RuntimeError, match="Provision"):
        migration.upgrade()
    assert db.exec_driver_sql.call_count == 1

    db.reset_mock()
    db.exec_driver_sql.return_value.scalar_one.return_value = True
    migration.upgrade()
    statements = "\n".join(call.args[0] for call in db.exec_driver_sql.call_args_list)
    import re
    expected = {
        ("office_runtime_client_read", "client", "SELECT"),
        ("office_runtime_project_read", "project", "SELECT"),
        ("office_runtime_project_insert", "project", "INSERT"),
        ("office_runtime_revision_read", "alembic_version", "SELECT"),
    }
    assert set(re.findall(r"CREATE POLICY (\w+) ON public\.(\w+)\s+FOR (\w+) TO p2_office_runtime",
                          statements)) == expected
    assert "revision = 1" in statements and "status = 'inquiry'" in statements
    assert not re.search(r"GRANT .*\b(?:UPDATE|BYPASSRLS|SUPERUSER|CREATEROLE|CREATEDB)\b", statements)

    db.reset_mock()
    migration.downgrade()
    sql = "\n".join(call.args[0] for call in db.exec_driver_sql.call_args_list)
    assert set(re.findall(r"DROP POLICY (\w+) ON public\.(\w+)", sql)) == {
        (policy, table) for policy, table, _ in expected
    }
    assert sql.index("IF EXISTS") < sql.index("DROP POLICY")
    assert "DROP SCHEMA office;" in sql and "CASCADE" not in sql


def test_office_requirements_revision_grant_is_transactional(tmp_path, postgres_enabled):
    from alembic import command
    from tests.postgres_cluster import migrate, new_engine, temporary_postgres

    with temporary_postgres(tmp_path) as url:
        engine = new_engine(url)
        try:
            with engine.begin() as db:
                db.exec_driver_sql("CREATE ROLE p2_office_runtime LOGIN")
                migrate(db, service.PRIOR_REVISION)
            privilege = """
                SELECT has_column_privilege('p2_office_runtime', 'public.project', 'requirements_json', 'SELECT'),
                       has_column_privilege('p2_office_runtime', 'public.project', 'requirements_json', 'INSERT')
            """

            def state(db):
                return (db.exec_driver_sql("SELECT version_num FROM public.alembic_version").scalar_one(),
                        tuple(db.exec_driver_sql(privilege).one()),
                        tuple(db.exec_driver_sql("SELECT schemaname, tablename, policyname FROM pg_policies ORDER BY 1,2,3").all()))

            with engine.connect() as db:
                before = state(db)
            assert before[:2] == (service.PRIOR_REVISION, (False, True))
            with pytest.raises(RuntimeError, match="abort verification"):
                with engine.begin() as db:
                    migrate(db, service.REVISION)
                    assert state(db) == (service.REVISION, (True, True), before[2])
                    raise RuntimeError("abort verification")
            with engine.connect() as db:
                assert state(db) == before
            with engine.begin() as db:
                migrate(db, service.REVISION)
            with engine.begin() as db:
                config = Config("alembic.ini")
                config.attributes["connection"] = db
                command.downgrade(config, service.PRIOR_REVISION)
                assert state(db) == before
        finally:
            engine.dispose()
