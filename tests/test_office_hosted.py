from contextlib import contextmanager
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


def test_office_https_cookie_and_origin_with_database_fixture(monkeypatch, tmp_path):
    from backend.api.office_candidate import verifier

    settings(monkeypatch, tmp_path)
    password = token_urlsafe(24)
    salt = b"x" * 16
    db = Mock()
    db.execute.return_value.mappings.return_value.first.return_value = {
        "salt": salt, "verifier": verifier(password, salt), "id": "fixture-admin", "role": "ADMIN",
    }

    @contextmanager
    def begin():
        yield db

    monkeypatch.setattr(service, "engine_for_url", Mock(return_value=SimpleNamespace(begin=begin, dispose=Mock())))
    monkeypatch.setattr(service, "verify_target", Mock())
    monkeypatch.setattr(service, "check_ready", Mock())
    with TestClient(service.create_app(), base_url="https://office.example.org") as http:
        login = "/api/v1/office/login"
        payload = {"username": "fixture-admin", "password": password}
        csrf = {"X-Office-Request": "1"}
        assert http.post(login, json=payload, headers=csrf).status_code == 403
        csrf["Origin"] = "https://office.example.org"
        assert http.post(login, json=dict(payload, password="different"), headers=csrf).status_code == 401
        accepted = http.post(login, json=payload, headers=csrf)
        assert accepted.status_code == 200
        cookie = accepted.headers["Set-Cookie"].lower()
        assert all(part in cookie for part in ("secure", "httponly", "samesite=strict", "max-age=1800"))
        assert http.post("/api/v1/office/logout", headers=csrf).status_code == 200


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
