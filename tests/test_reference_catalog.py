"""Run the approved reference selection against a disposable LOCAL cluster."""
from collections import Counter
from pathlib import Path
import secrets

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import func, make_url, select

from backend.db import import_reference as importer, models as m
from backend.db.reference_tables import REFERENCE_REVISION, reference_item
from backend.db.seed import seed
from backend.main import create_app
from postgres_cluster import migrate, new_engine, temporary_postgres


def test_reference_adds_only_candidate_operations():
    baseline = create_app(reference_catalog=False).openapi()
    candidate = create_app(reference_catalog=True).openapi()
    assert set(candidate["paths"]) - set(baseline["paths"]) == {
        "/api/v1/reference-items", "/api/v1/reference-items/{id}"}
    assert all(candidate["paths"][p] == v for p, v in baseline["paths"].items())
    assert all(candidate["components"]["schemas"][k] == v
               for k, v in baseline["components"]["schemas"].items())


def snapshots(engine):
    with engine.connect() as db:
        result = {}
        for table in (m.project, m.rate, m.client, m.email, m.document_version, m.source, m.chunk):
            result[table.name] = [dict(row) for row in db.execute(
                select(table).order_by(*table.primary_key.columns)).mappings()]
        return result


def test_hosted_target_requires_matching_project_and_tls(tmp_path, monkeypatch):
    cert = tmp_path / "test.crt"
    cert.touch()
    monkeypatch.setattr(importer, "engine_for_url", make_url)
    parse = "postgresql://role.project123:fixture@aws-0-example.pooler.supabase.com:5432/postgres?sslmode=disable"
    spec = importer.hosted_engine("project123", cert, "postgres", parse)
    assert spec.query["sslmode"] == "verify-full"
    assert spec.query["sslrootcert"] == str(cert.resolve())
    with pytest.raises(importer.ImportErrorDetail, match="Hosted DB"):
        importer.hosted_engine("otherproject", cert, "postgres", parse)


def test_step08e_real_package_local(tmp_path, postgres_enabled, monkeypatch):
    package = Path("data/imports/step08d")
    selection = Path("data/imports/step08e-reference-selection.candidate.json")
    if not package.is_dir() or not selection.is_file():
        pytest.skip("Requires the ignored STEP 08-D package and approved LOCAL selection")
    sources, items, _ = importer.load_selection(package, selection)
    assert len(sources) == 8 and len(items) == 293
    assert Counter(row["category"] for row in items) == {
        "crew_role": 11, "equipment_model": 240, "facility": 24,
        "production_type": 8, "price_observation": 10,
    }
    reader, agent = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    with temporary_postgres(tmp_path) as url:
        engine = new_engine(url)
        try:
            with engine.begin() as db:
                migrate(db, "0003_production_plan")
                seed(db)
            before = snapshots(engine)
            opts = dict(local=(url.port, tmp_path / "pgdata"))
            dry = importer.process(engine, sources, items, **opts)
            assert dry["reference_item"] == dict(planned_insert=293, inserted=0, unchanged=0)
            assert dry["source"] == dict(planned_insert=8, inserted=0, unchanged=0)
            assert snapshots(engine) == before
            with engine.connect() as db:
                assert db.exec_driver_sql("SELECT to_regclass('reference_data.reference_item')").scalar() is None

            conflict = dict(sources[0], id="POL-01")
            with pytest.raises(importer.ImportErrorDetail, match="Existing source differs"):
                importer.process(engine, [*sources, conflict], items, apply=True, migrate=True, **opts)
            with engine.connect() as db:
                assert db.exec_driver_sql("SELECT to_regclass('reference_data.reference_item')").scalar() is None
                assert db.exec_driver_sql("SELECT version_num FROM public.alembic_version").scalar() == "0003_production_plan"

            applied = importer.process(engine, sources, items, apply=True, migrate=True, **opts)
            assert applied["reference_item"]["inserted"] == 293 and applied["source"]["inserted"] == 8
            repeated = importer.process(engine, sources, items, apply=True, **opts)
            assert repeated["reference_item"] == dict(planned_insert=0, inserted=0, unchanged=293)
            assert repeated["source"] == dict(planned_insert=0, inserted=0, unchanged=8)
            after = snapshots(engine)
            assert {k: v for k, v in after.items() if k != "source"} == {
                k: v for k, v in before.items() if k != "source"}
            assert all(row in after["source"] for row in before["source"])
            with engine.connect() as db:
                assert db.exec_driver_sql("SELECT version_num FROM public.alembic_version").scalar() == REFERENCE_REVISION
                assert db.scalar(select(func.count()).select_from(reference_item)) == 293
                assert db.exec_driver_sql("""
                    SELECT count(*) FROM pg_constraint c
                    WHERE c.conrelid = 'reference_data.reference_item'::regclass
                    AND c.confrelid = 'public.source'::regclass AND c.contype = 'f'
                    """).scalar() == 1

            monkeypatch.setenv("APP_MODE", "development")
            monkeypatch.setenv("P2_API_DATABASE", "p2_production_manager_test")
            monkeypatch.setenv("P2_READ_TOKEN", reader)
            monkeypatch.setenv("P2_AGENT_TOKEN", agent)
            monkeypatch.setattr("backend.main.engine_for", lambda *a, **kw: engine)
            headers = {"Authorization": "Bearer " + reader}
            route = "/api/v1/reference-items"
            with TestClient(create_app(reference_catalog=True)) as client:
                for auth in ({}, {"Authorization": "Bearer wrong"}, {"Authorization": "Bearer " + agent}):
                    assert client.get(route, headers=auth).status_code == 401
                obs = client.get(route, params={"category": "price_observation"}, headers=headers)
                assert obs.status_code == 200 and len(obs.json()["data"]["items"]) == 10
                price = obs.json()["data"]["items"][0]
                assert not price["synthetic"] and price["details"]["price_valid_from"] is None
                assert price["details"]["amount_krw"] > 0 and price["details"]["use"] == "reference_only"
                query = {"category": "equipment_model", "q": "canon", "limit": 2}
                result = client.get(route, params=query, headers=headers)
                assert result.status_code == 200
                first = result.json()["data"]
                assert len(first["items"]) == 2 and first["next_cursor"]
                assert all("canon" in row["name"].lower() for row in first["items"])
                second = client.get(route, params=dict(query, cursor=first["next_cursor"]), headers=headers)
                assert second.status_code == 200 and second.json()["data"]["items"][0]["id"] > first["items"][-1]["id"]
                assert client.get(route, params=dict(query, cursor=first["next_cursor"], q="sony"),
                                  headers=headers).status_code == 422
                for dataset, license_text in (("lensfun", "CC BY-SA 3.0"), ("onet", "CC BY 4.0")):
                    key = next(row["id"] for row in items if row["dataset"] == dataset)
                    reply = client.get(f"{route}/{key}", headers=headers)
                    assert reply.status_code == 200
                    actual = reply.json()["data"]
                    assert actual["id"] == key and license_text in actual["source"]["license"]
                    assert actual["source"]["notice"] and actual["source"]["terms_url"].startswith("https://")
                assert client.get(f"{route}/P208D-NOT-FOUND", headers=headers).status_code == 404
                for path, count in (("/projects?limit=100", 10), ("/rates?as_of=2026-12-07", 20)):
                    reply = client.get("/api/v1" + path, headers=headers)
                    assert reply.status_code == 200 and len(reply.json()["data"]["items"]) == count
                assert client.get("/api/v1/projects/PRJ-001", headers=headers).status_code == 200
        finally:
            engine.dispose()
