"""Keep the regression suite off the application's persistent database."""
import os

import pytest

from postgres_cluster import migrate, new_engine, temporary_postgres


@pytest.fixture(autouse=True)
def protect_application_database(monkeypatch):
    def unavailable(*args, **kwargs):
        raise RuntimeError("Tests must explicitly configure their disposable database")

    monkeypatch.delenv("P2_DB_PASSWORD", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("P2_ANALYTICS_DATA", raising=False)
    monkeypatch.delenv("P2_REFERENCE_CATALOG", raising=False)
    monkeypatch.setenv("P2_DB_TARGET", "local")
    monkeypatch.delenv("P2_READ_TOKEN", raising=False)
    for slot in ("AGENT", "OPERATOR", "APPROVER"):
        monkeypatch.delenv(f"P2_{slot}_TOKEN", raising=False)
        monkeypatch.delenv(f"P2_{slot}_PRINCIPAL_ID", raising=False)
    monkeypatch.setattr("backend.main.engine_for", unavailable)
    monkeypatch.setattr("backend.main.engine_for_url", unavailable)


@pytest.fixture(scope="session")
def postgres_enabled():
    if os.getenv("P2_RUN_DB_TESTS") != "1":
        pytest.skip("Set P2_RUN_DB_TESTS=1 to run PostgreSQL integration tests")


@pytest.fixture(scope="session")
def postgres_url(tmp_path_factory, postgres_enabled):
    with temporary_postgres(tmp_path_factory.mktemp("p2-regression")) as url:
        engine = new_engine(url)
        try:
            with engine.begin() as db:
                migrate(db, "0002_project_title")
        finally:
            engine.dispose()
        yield url


@pytest.fixture
def postgres_engine(postgres_url):
    engine = new_engine(postgres_url)
    try:
        yield engine
    finally:
        engine.dispose()
