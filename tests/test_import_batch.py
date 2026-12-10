"""Append-only imports in a disposable PostgreSQL cluster."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from backend.db import models as m
from backend.db import import_batch as loader
from backend.db.seed import seed
from backend.main import create_app
from postgres_cluster import migrate, new_engine, temporary_postgres


def put(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


def package(tmp):
    external = os.getenv("P2_IMPORT_TEST_PACKAGE")
    if external:
        return Path(external).resolve(strict=True), "P208-20261207-V01", "P208-"
    root = tmp / "example"
    (root / "load_candidate").mkdir(parents=True)
    (root / "reference").mkdir()
    registry = "reference/source_registry.csv"
    (root / registry).write_text(
        "source_id,source_type,reference_date,synthetic,terms_or_scope\n"
        "TEST-SOURCE,independent_synthetic,2026-12-07,true,isolated tests\n", encoding="utf-8")
    req = dict(video_type="video", budget_krw=1000, shoot_date="2026-12-07",
               location_label="stage", delivery_date="2026-12-09",
               deliverable_spec="one video", missing_fields=[])
    rows = {
        "clients": [dict(id=f"NEW-CLI-{i}", display_name="Synthetic", email=None, synthetic=True)
                    for i in range(3)],
        "projects": [dict(id=f"NEW-PRJ-{i}", client_id=f"NEW-CLI-{i}", project_family_id=f"NEW-FAM-{i}",
                          status="inquiry", revision=1, title="Synthetic", synthetic=True,
                          requirements_json=req) for i in range(3)],
        "rates": [dict(id=f"NEW-RATE-{i}", version=1, name="Synthetic", kind="crew", unit="person/day",
                       unit_price_krw=1000, valid_from="2026-12-01", valid_until="2026-12-31",
                       currency="KRW", synthetic=True) for i in range(9)],
    }
    files: dict[str, str] = {}
    files[registry] = sha256((root / registry).read_bytes()).hexdigest()
    row_counts: dict[str, int] = {}
    manifest = dict(batch_id="NEW-BATCH", reference_date="2026-12-07", synthetic=True,
                    source_id="TEST-SOURCE", source_type="independent_synthetic", review_status="TEST",
                    files=files,
                    row_counts=row_counts, load_candidate_records=15)
    for name, records in rows.items():
        rel = f"load_candidate/{name}.json"
        put(root / rel, records)
        files[rel] = sha256((root / rel).read_bytes()).hexdigest()
        row_counts[rel] = len(records)
    put(root / "manifest.json", manifest)
    return root, "NEW-BATCH", "NEW-"


def snapshot(engine):
    with engine.connect() as db:
        return {table.name: {tuple(row[c.name] for c in table.primary_key.columns): dict(row)
                             for row in db.execute(select(table)).mappings()}
                for table in (m.client, m.project, m.rate)}


def test_append_only_import_and_api(tmp_path, postgres_enabled, monkeypatch, capsys):
    root, batch_id, prefix = package(tmp_path)
    batches, _ = loader.parse_batch(root, batch_id, prefix)
    scratch = tmp_path / "cluster"
    scratch.mkdir()
    with temporary_postgres(scratch) as url:
        engine = new_engine(url)
        try:
            with engine.begin() as db:
                # The latest Office migration requires a separately provisioned runtime.
                db.exec_driver_sql("CREATE ROLE p2_office_runtime LOGIN NOINHERIT")
                migrate(db, "head")
                seed(db)  # Baseline in the disposable fixture only, before the import.
            before = snapshot(engine)
            assert [len(before[t]) for t in ("client", "project", "rate")] == [10, 10, 20]
            kwargs = dict(port=url.port, data_directory=scratch / "pgdata")
            args = [str(root), "--batch-id", batch_id, "--id-prefix", prefix,
                    "--port", str(url.port), "--data-directory", str(kwargs["data_directory"])]
            monkeypatch.setattr(loader, "getpass", lambda _: url.password)
            loader.main(args)
            dry = capsys.readouterr().out
            report = json.loads(dry[dry.index("{"):])
            assert report["mode"] == "dry-run"
            assert [row["planned_insert"] for row in report["tables"].values()] == [3, 3, 9]
            assert all(row["inserted"] == 0 for row in report["tables"].values())
            assert snapshot(engine) == before
            loader.main([*args, "--apply"])
            applied = capsys.readouterr().out
            assert [row["inserted"] for row in json.loads(applied[applied.index("{"):])["tables"].values()] == [3, 3, 9]
            after = snapshot(engine)
            assert all(after[t][k] == v for t, rows in before.items() for k, v in rows.items())
            assert [len(after[t]) - len(before[t]) for t in before] == [3, 3, 9]
            replay = loader.import_batch(engine, batches, apply=True, **kwargs)
            assert [row["unchanged"] for row in replay.values()] == [3, 3, 9]
            assert all(row["inserted"] == 0 for row in replay.values())

            conflict = [(table, deepcopy(rows)) for table, rows in batches]
            conflict[0][1].append(dict(conflict[0][1][0], id=prefix + "NOT-INSERTED"))
            conflict[2][1][0]["unit_price_krw"] += 1
            with pytest.raises(loader.ImportErrorDetail, match="Existing rate differs"):
                loader.import_batch(engine, conflict, apply=True, **kwargs)
            fk = [(table, []) for table, _ in batches]
            fk[0][1].append(dict(conflict[0][1][-1]))
            fk[1][1].append(dict(batches[1][1][0], id=prefix + "NEW-PROJECT",
                                 client_id=prefix + "NO-SUCH-CLIENT"))
            with pytest.raises(loader.ImportErrorDetail, match="Missing synthetic client"):
                loader.import_batch(engine, fk, apply=True, **kwargs)

            invalid_root = tmp_path / "invalid"
            shutil.copytree(root, invalid_root)
            rel = "load_candidate/rates.json"
            missing_field = loader.json_data((invalid_root / rel).read_bytes())
            del missing_field[0]["unit"]
            put(invalid_root / rel, missing_field)
            with pytest.raises(loader.ImportErrorDetail, match="SHA-256 mismatch"):
                loader.parse_batch(invalid_root, batch_id, prefix)
            manifest = loader.json_data((invalid_root / "manifest.json").read_bytes())
            manifest["files"][rel] = sha256((invalid_root / rel).read_bytes()).hexdigest()
            put(invalid_root / "manifest.json", manifest)
            with pytest.raises(loader.ImportErrorDetail, match="Invalid row fields"):
                loader.parse_batch(invalid_root, batch_id, prefix)

            # Force a PostgreSQL failure after the client insert to prove rollback.
            with engine.begin() as db:
                db.exec_driver_sql("ALTER TABLE public.rate ADD CHECK (name <> 'Forced test failure')")
            rejected = [(m.client, [conflict[0][1][-1]]), (m.project, []),
                        (m.rate, [dict(batches[2][1][0], id=prefix + "FAIL-RATE", name="Forced test failure")])]
            with pytest.raises(IntegrityError):
                loader.import_batch(engine, rejected, apply=True, **kwargs)
            assert snapshot(engine) == after

            token = uuid4().hex
            monkeypatch.setenv("APP_MODE", "development")
            monkeypatch.setenv("P2_API_DATABASE", "p2_production_manager_test")
            monkeypatch.setenv("P2_READ_TOKEN", token)
            monkeypatch.setattr("backend.main.engine_for", lambda *args, **kw: engine)
            headers = {"Authorization": "Bearer " + token}
            with TestClient(create_app()) as client:
                projects = client.get("/api/v1/projects?limit=100", headers=headers)
                assert projects.status_code == 200
                ids = {row["project_id"] for row in projects.json()["data"]["items"]}
                new_ids = {row["id"] for row in batches[1][1]}
                assert ids == new_ids | {k[0] for k in before["project"]}
                for expected in batches[1][1]:
                    detail = client.get("/api/v1/projects/" + expected["id"], headers=headers)
                    assert detail.status_code == 200
                    assert detail.json()["data"]["title"] == expected["title"]
                rates = client.get("/api/v1/rates?as_of=2026-12-07", headers=headers)
                assert rates.status_code == 200
                actual = {(r["rate_id"], r["rate_version"]): r["unit_price_krw"]
                          for r in rates.json()["data"]["items"]}
                assert len(actual) == 29
                assert all(actual[(r["id"], r["version"])] == r["unit_price_krw"] for r in batches[2][1])
                if os.getenv("P2_IMPORT_TEST_PACKAGE"):
                    print("Official batch: dry-run 0; apply +3/+3/+9; replay 0; collisions, FK, hash, required field, database rollback PASS; old rows equal; B03=200 (13), B04=200 (3/3), B13=200 (29)")
        finally:
            engine.dispose()
