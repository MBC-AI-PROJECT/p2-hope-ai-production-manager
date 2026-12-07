"""Check that regression startup and cleanup stay inside temporary resources."""
from socket import create_connection

from fastapi.testclient import TestClient
import pytest

from backend.db.connection import TEST, verify_target
from backend.main import create_app
from postgres_cluster import find_pg_bin, new_engine, temporary_postgres, verify_cluster


def test_application_cannot_use_inherited_database_credentials(monkeypatch):
    monkeypatch.setenv("APP_MODE", "demo")
    monkeypatch.setenv("P2_API_DATABASE", TEST)
    monkeypatch.setenv("P2_DB_PASSWORD", "synthetic-unused-credential")
    app = create_app()
    with TestClient(app) as client:
        assert app.state.engine is None
        assert client.get("/api/v1/health").status_code == 503


def test_invalid_binary_directory_never_falls_back(tmp_path, monkeypatch):
    monkeypatch.setenv("P2_TEST_PG_BIN", str(tmp_path))
    with pytest.raises(RuntimeError, match="PostgreSQL binaries unavailable"):
        find_pg_bin()


def test_disposable_cluster_stops_on_test_failure(tmp_path, postgres_enabled):
    port = None
    with pytest.raises(RuntimeError, match="synthetic test failure"):
        with temporary_postgres(tmp_path) as url:
            port = url.port
            assert url.host == "127.0.0.1" and port is not None and port != 5432
            engine = new_engine(url)
            try:
                with engine.connect() as db:
                    verify_cluster(db, tmp_path / "pgdata", port)
                    verify_target(db, TEST)
                    assert db.exec_driver_sql("SELECT to_regclass('public.principal')").scalar_one() is None
            finally:
                engine.dispose()
            raise RuntimeError("synthetic test failure")
    assert not (tmp_path / "pgdata" / "postmaster.pid").exists()
    assert port is not None
    with pytest.raises(OSError):
        with create_connection(("127.0.0.1", port), timeout=1):
            pytest.fail("The disposable PostgreSQL port is still accepting connections")
