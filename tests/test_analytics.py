from pathlib import Path
import os
import sys
from copy import deepcopy

from fastapi.testclient import TestClient
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select
from sqlalchemy.exc import DBAPIError, IntegrityError

from backend.db import import_analytics as loader
from backend.db.approve_analytics import review
from backend.db.analytics_tables import batch, metric
from backend.db.import_batch import ImportErrorDetail
from backend.api.run_schemas import safe_metadata
from backend.main import create_app
from postgres_cluster import migrate, new_engine, temporary_postgres


def test_analytics_contract_is_additive():
    old = create_app(reference_catalog=True, analytics_data=False).openapi()
    new = create_app(reference_catalog=True, analytics_data=True).openapi()
    assert set(new["paths"]) - set(old["paths"]) == {
        "/api/v1/analytics/batches", "/api/v1/analytics/batches/{id}"}
    assert all(new["paths"][k] == v for k, v in old["paths"].items())
    assert all(new["components"]["schemas"][k] == v for k, v in old["components"]["schemas"].items())


@pytest.mark.parametrize("value", [-1, True, "4"])
def test_non_count_rejected(value):
    with pytest.raises(ImportErrorDetail):
        loader.aggregate({"today": {"estimate": value}, "earlier": {}}, {"estimate"})


def test_hosted_apply_requires_confirmation_before_prompt(tmp_path, monkeypatch, capsys):
    zip_path = tmp_path / "test.zip"
    zip_path.write_bytes(b"test")
    ca = tmp_path / "test.crt"
    ca.touch()
    digest = loader.sha256(b"test").hexdigest()
    monkeypatch.setattr(loader, "ZIP_SHA256", digest)
    monkeypatch.setattr(loader, "build", lambda *a, **k: ({"content_hash": "a" * 64}, []))
    monkeypatch.setattr(loader, "getpass", lambda _: pytest.fail("Prompted before approval checks"))
    params = ["import_analytics", str(zip_path), "--sha256", digest, "--apply",
              "--hosted-project-ref", loader.APPROVED_PROJECT, "--ca-cert", str(ca)]
    monkeypatch.setattr(sys, "argv", params)
    with pytest.raises(SystemExit):
        loader.main()
    assert "approval hash" in capsys.readouterr().err
    monkeypatch.setattr(sys, "argv", [*params, "--batch-hash", "a" * 64])
    with pytest.raises(SystemExit):
        loader.main()
    assert "confirmation mismatch" in capsys.readouterr().err


def test_analytics_token_is_rejected_in_run_metadata(monkeypatch):
    monkeypatch.setenv("P2_ANALYTICS_READ_TOKEN", "isolated-analytics-token")
    with pytest.raises(ValueError, match="Sensitive"):
        safe_metadata("prefix-isolated-analytics-token")


def test_actual_step10a_isolated(tmp_path, postgres_enabled, monkeypatch):
    filename = os.getenv("P2_ANALYTICS_TEST_ZIP")
    if not filename:
        pytest.skip("Set P2_ANALYTICS_TEST_ZIP to the official STEP 10-A archive")
    record, metrics = loader.build(Path(filename), reviewed=True)
    assert [record[k] for k in ("attempted_count", "success_count", "failed_count", "excluded_count")] == [318, 213, 91, 14]
    assert {m["metric_key"]: m["value"] for m in metrics} == dict(budget=20, estimate=44, invoice=38, unclassified=111)
    with temporary_postgres(tmp_path) as url:
        engine = new_engine(url)
        try:
            with engine.begin() as db:
                migrate(db, "0004_reference_items")
            directory = tmp_path / "pgdata"
            assert loader.load(engine, (record, metrics), port=url.port, directory=directory) == 4
            with engine.connect() as db:
                assert db.exec_driver_sql("SELECT to_regnamespace('analytics_data')").scalar() is None
            with pytest.raises(ImportErrorDetail, match="requires --migrate"):
                loader.load(engine, (record, metrics), apply=True, port=url.port, directory=directory)
            with pytest.raises(IntegrityError):
                loader.load(engine, (record, [dict(metrics[0], value=1)]), apply=True, migrate=True, port=url.port, directory=directory)
            with engine.connect() as db:
                assert db.exec_driver_sql("SELECT to_regnamespace('analytics_data')").scalar() is None
            assert loader.load(engine, (record, metrics), apply=True, migrate=True, port=url.port, directory=directory) == 4
            assert loader.load(engine, (record, metrics), apply=True, port=url.port, directory=directory) == 0
            with pytest.raises(ImportErrorDetail, match="conflict"):
                loader.load(engine, (dict(record, content_hash="b" * 64), metrics), apply=True, port=url.port, directory=directory)
            corrupt = deepcopy(metrics)
            corrupt[-1]["value"] = 1
            with pytest.raises(ImportErrorDetail, match="conflict"):
                loader.load(engine, (record, corrupt), apply=True, port=url.port, directory=directory)
            with engine.begin() as db:
                assert db.scalar(select(func.count()).select_from(metric)) == 4
                for changes in ({"id": "test-bad", "value": 1},
                                {"id": "test-bad", "batch_id": "missing"},
                                {"id": "test-bad"}):
                    with pytest.raises(IntegrityError), db.begin_nested():
                        db.execute(metric.insert().values(**dict(metrics[0], **changes)))
                db.execute(batch.insert().values(**dict(record, batch_id="PENDING-TEST-FIXTURE",
                                                        source_key="distinct-fixture", review_status="review_required")))
            monkeypatch.setenv("APP_MODE", "development")
            monkeypatch.setenv("P2_API_DATABASE", "p2_production_manager_test")
            monkeypatch.setenv("P2_DB_TARGET", "local")
            monkeypatch.setenv("P2_ANALYTICS_LOCAL_PGDATA", str(directory))
            monkeypatch.setenv("P2_READ_TOKEN", "test-reader")
            monkeypatch.setenv("P2_ANALYTICS_READ_TOKEN", "test-analytics-reader")
            monkeypatch.setattr("backend.main.engine_for", lambda *args, **kw: engine)
            path = "/api/v1/analytics/batches"
            auth = {"Authorization": "Bearer test-analytics-reader"}
            with TestClient(create_app(analytics_data=False)) as client:
                assert client.get(path, headers=auth).status_code == 404
            with TestClient(create_app(analytics_data=True)) as client:
                assert client.get(path).status_code == 401
                assert client.get(path, headers={"Authorization": "Bearer test-reader"}).status_code == 403
                response = client.get(path, headers=auth)
                assert response.status_code == 200
                assert [row["batch_id"] for row in response.json()["data"]["items"]] == [record["batch_id"]]
                assert client.get(path + "/PENDING-TEST-FIXTURE", headers=auth).status_code == 404
                assert client.get(path + "/missing", headers=auth).status_code == 404
                response = client.get(path + "/" + loader.BATCH, headers=auth)
                assert response.status_code == 200
                assert len(response.json()["data"]["metrics"]) == 4
                assert "content_hash" not in response.json()["data"]
        finally:
            engine.dispose()


def test_operational_approval(tmp_path, postgres_enabled, monkeypatch):
    filename = os.getenv("P2_ANALYTICS_TEST_ZIP")
    if not filename:
        pytest.skip("Set P2_ANALYTICS_TEST_ZIP to the official STEP 10-A archive")
    payload = loader.build(Path(filename))
    record, metrics = payload
    with temporary_postgres(tmp_path) as url:
        engine = new_engine(url)
        directory = tmp_path / "pgdata"
        reason = "Reviewed the four aggregate counts"
        try:
            with engine.begin() as db:
                db.exec_driver_sql("CREATE ROLE anon; CREATE ROLE authenticated; CREATE ROLE app_reader; "
                                   "CREATE ROLE analytics_approver_login")
                migrate(db, loader.APPROVAL_REVISION)
                config = Config(str(loader.ROOT / "alembic.ini"))
                config.attributes["connection"] = db
                command.downgrade(config, loader.REVISION)
                migrate(db, loader.APPROVAL_REVISION)
                db.exec_driver_sql("""
                    INSERT INTO public.principal (id, kind, role, active)
                    VALUES ('REVIEWER','human','approver',true), ('REVIEW-AGENT','agent','agent',true);
                    INSERT INTO analytics_data.approval_actor VALUES ('analytics_approver_login','REVIEWER');
                    GRANT USAGE ON SCHEMA analytics_data TO app_reader, analytics_approver_login;
                    GRANT SELECT ON analytics_data.analysis_batch, analytics_data.analysis_metric
                      TO app_reader, analytics_approver_login;
                    GRANT SELECT ON analytics_data.approval_actor, analytics_data.analysis_approval
                      TO analytics_approver_login;
                    GRANT SELECT (id, kind, role, active) ON public.principal TO analytics_approver_login;
                    GRANT SELECT ON public.alembic_version TO analytics_approver_login;
                    GRANT INSERT ON analytics_data.analysis_approval TO analytics_approver_login;
                    GRANT UPDATE (review_status) ON analytics_data.analysis_batch TO analytics_approver_login;
                    ALTER TABLE analytics_data.analysis_batch ENABLE ROW LEVEL SECURITY;
                    ALTER TABLE analytics_data.analysis_metric ENABLE ROW LEVEL SECURITY;
                    CREATE POLICY backend_approved_batches ON analytics_data.analysis_batch FOR SELECT
                      TO app_reader USING (review_status = 'approved');
                    CREATE POLICY backend_approved_metrics ON analytics_data.analysis_metric FOR SELECT
                      TO app_reader USING (EXISTS (
                        SELECT 1 FROM analytics_data.analysis_batch b
                        WHERE b.batch_id = analysis_metric.batch_id AND b.review_status = 'approved'
                      ));
                    CREATE POLICY approver_batch_read ON analytics_data.analysis_batch FOR SELECT
                      TO analytics_approver_login USING (true);
                    CREATE POLICY approver_batch_publish ON analytics_data.analysis_batch FOR UPDATE
                      TO analytics_approver_login USING (review_status = 'review_required')
                      WITH CHECK (review_status = 'approved');
                    CREATE POLICY approver_metric_read ON analytics_data.analysis_metric FOR SELECT
                      TO analytics_approver_login USING (true);
                """)
                for role in ("anon", "authenticated"):
                    assert not db.exec_driver_sql(
                        "SELECT has_schema_privilege(%s, 'analytics_data', 'USAGE')", (role,)
                    ).scalar_one()
                assert db.exec_driver_sql("""
                    SELECT has_table_privilege('app_reader','analytics_data.analysis_batch','SELECT')
                       AND NOT has_table_privilege('app_reader','analytics_data.analysis_batch','UPDATE')
                       AND NOT has_table_privilege('app_reader','analytics_data.analysis_approval','INSERT')
                """).scalar_one()
            assert loader.load(engine, payload, apply=True, port=url.port, directory=directory) == 4
            with engine.begin() as db:
                db.exec_driver_sql("SET LOCAL SESSION AUTHORIZATION app_reader")
                assert not db.execute(select(batch)).first()
                assert not db.execute(select(metric)).first()
            monkeypatch.setenv("P2_DB_TARGET", "local")
            monkeypatch.delenv("P2_ANALYTICS_LOCAL_PGDATA", raising=False)
            monkeypatch.setenv("P2_API_DATABASE", url.database)
            monkeypatch.setenv("P2_READ_TOKEN", "test-reader")
            monkeypatch.setenv("P2_ANALYTICS_READ_TOKEN", "test-analytics-reader")
            monkeypatch.setattr("backend.main.engine_for", lambda *args, **kw: engine)
            path = "/api/v1/analytics/batches/" + loader.BATCH
            headers = {"Authorization": "Bearer test-analytics-reader"}
            with TestClient(create_app(analytics_data=True)) as client:
                assert client.get(path, headers=headers).status_code == 404
                with pytest.raises(ImportErrorDetail, match="human approver"), engine.begin() as db:
                    db.exec_driver_sql("SET LOCAL SESSION AUTHORIZATION analytics_approver_login")
                    review(db, payload, "REVIEW-AGENT", reason, apply=True)
                with pytest.raises(DBAPIError), engine.begin() as db:
                    db.exec_driver_sql("SET LOCAL SESSION AUTHORIZATION app_reader")
                    review(db, payload, "REVIEWER", reason, apply=True)
                with pytest.raises(ImportErrorDetail, match="differ"), engine.begin() as db:
                    db.exec_driver_sql("SET LOCAL SESSION AUTHORIZATION analytics_approver_login")
                    review(db, (dict(record, content_hash="a" * 64), metrics), "REVIEWER", reason, apply=True)
                with engine.begin() as db:
                    db.exec_driver_sql("SET LOCAL SESSION AUTHORIZATION analytics_approver_login")
                    review(db, payload, "REVIEWER", reason)
                assert client.get(path, headers=headers).status_code == 404
                with engine.begin() as db:
                    db.exec_driver_sql("SET LOCAL SESSION AUTHORIZATION analytics_approver_login")
                    review(db, payload, "REVIEWER", reason, apply=True)
                assert client.get(path).status_code == 401
                assert client.get(path, headers={"Authorization": "Bearer test-reader"}).status_code == 403
                assert client.get(path, headers=headers).status_code == 200
            with engine.begin() as db:
                db.exec_driver_sql("SET LOCAL SESSION AUTHORIZATION app_reader")
                assert db.execute(select(batch)).one().review_status == "approved"
                assert len(db.execute(select(metric)).all()) == 4
            assert loader.load(engine, payload, port=url.port, directory=directory) == 0
            assert loader.load(engine, payload, apply=True, port=url.port, directory=directory) == 0
            with pytest.raises(ImportErrorDetail, match="not awaiting"), engine.begin() as db:
                db.exec_driver_sql("SET LOCAL SESSION AUTHORIZATION analytics_approver_login")
                review(db, payload, "REVIEWER", reason, apply=True)
            with engine.begin() as db:
                evidence = db.exec_driver_sql("""
                    SELECT content_hash, approver_id, approved_at, review_result, reason
                    FROM analytics_data.analysis_approval
                """).one()
                assert evidence[:2] == (record["content_hash"], "REVIEWER")
                assert evidence.approved_at.utcoffset().total_seconds() == 0
                assert evidence[3:] == ("approved", reason)
                with pytest.raises(DBAPIError), db.begin_nested():
                    db.execute(batch.update().values(content_hash="b" * 64))
        finally:
            engine.dispose()
