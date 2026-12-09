import csv
from hashlib import sha256
import json

import pytest

from backend.db.import_batch import ImportErrorDetail, parse_batch
from scripts.verify_public_price_package import validate_package


def bundle(root, change=None):
    url = "https://example.org/prices"
    source = dict(source_id="S01", url=url, reuse_terms="Reference only", collected_date="2026-12-07")
    observation = dict(observation_id="OBS-01", source_id="S01", source_url=url,
                       collected_date="2026-12-07", item_name="Camera", category="equipment",
                       price_basis="daily", vat_treatment="not_stated", reuse_terms="Reference only",
                       reuse_status="pending", verification_status="verified", evidence_locator="row 1",
                       operational_state="APPROVAL_PENDING", synthetic=False, load_eligible=False,
                       unit="day", currency="KRW", observed_price_krw=None, price_min_krw=1000,
                       price_max_krw=2000, price_reference_date=None, valid_from=None, valid_until=None)
    queue = dict(observation_id="OBS-01", source_id="S01", state="APPROVAL_PENDING",
                 synthetic=False, load_eligible=False)
    files: dict[str, str] = {}
    manifest = dict(batch_id="OBS-BATCH", batch_type="PUBLIC_RATE_OBSERVATIONS_NOT_ADDITIVE_SEED",
                    synthetic=False, operational_import_allowed=False, eligible_rate_count=0,
                    source_reference_date="2026-12-07", observation_count=1, counts={"equipment": 1},
                    approval_pending_equipment=1, files=files)
    if change:
        change(manifest, observation, queue)
    for stem, rows, fields in (("load_candidate/rates", [], ["id"]),
                               ("observations/all_observations", [observation], list(observation)),
                               ("reference/source_registry", [source], list(source)),
                               ("reference/approval_queue", [queue], list(queue))):
        js, cs = f"{stem}.json", f"{stem}.csv"
        (root / js).parent.mkdir(parents=True, exist_ok=True)
        (root / js).write_text(json.dumps(rows), encoding="utf-8")
        with (root / cs).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows({k: str(v).lower() if type(v) is bool else v for k, v in row.items()} for row in rows)
        for name in (js, cs):
            files[name] = sha256((root / name).read_bytes()).hexdigest()
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def test_observation_valid_but_cannot_enter_operational_loader(tmp_path):
    bundle(tmp_path)
    report = validate_package(tmp_path, "OBS-BATCH")
    assert report["operational_rates"] == 0
    assert report["price_ranges"] == report["approval_pending"] == report["without_complete_validity"] == 1
    with pytest.raises(ImportErrorDetail, match="Non-synthetic"):
        parse_batch(tmp_path, "OBS-BATCH", "OBS-")


@pytest.mark.parametrize(("target", "key", "value", "message"), [
    (0, "operational_import_allowed", True, "zero operational approvals"),
    (1, "synthetic", True, "classification"),
    (1, "load_eligible", True, "classification"),
    (1, "price_min_krw", 3000, "price range"),
    (1, "source_id", "MISSING", "source mismatch"),
    (2, "load_eligible", True, "queue entry"),
])
def test_rejects_semantic_drift(tmp_path, target, key, value, message):
    bundle(tmp_path, lambda *parts: parts[target].update({key: value}))
    with pytest.raises(ImportErrorDetail, match=message):
        validate_package(tmp_path, "OBS-BATCH")


def test_rejects_tampering_and_rehashed_csv_mismatch(tmp_path):
    bundle(tmp_path)
    name = "observations/all_observations.csv"
    path = tmp_path / name
    path.write_bytes(path.read_bytes().replace(b"Camera", b"Lens"))
    with pytest.raises(ImportErrorDetail, match="SHA-256"):
        validate_package(tmp_path, "OBS-BATCH")
    manifest_path = tmp_path / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"][name] = sha256(path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ImportErrorDetail, match="CSV and JSON differ"):
        validate_package(tmp_path, "OBS-BATCH")
