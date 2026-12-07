"""Validate a public observation package without connecting to a database."""
import argparse
from collections import Counter
import csv
from datetime import date
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from urllib.parse import urlsplit

from backend.db.import_batch import ImportErrorDetail, json_data, require, verified_files


def rows_for(files, stem):
    require(f"{stem}.json" in files and f"{stem}.csv" in files, "Missing paired file: " + stem)
    rows = json_data(files[f"{stem}.json"])
    require(isinstance(rows, list) and all(isinstance(row, dict) for row in rows), "Invalid JSON rows: " + stem)
    reader = csv.DictReader(StringIO(files[f"{stem}.csv"].decode("utf-8-sig"), newline=""))
    require(reader.fieldnames and len(set(reader.fieldnames)) == len(reader.fieldnames), "Invalid CSV header: " + stem)
    csv_rows = list(reader)
    expected = [{key: "" if value is None else str(value).lower() if type(value) is bool else str(value)
                 for key, value in row.items()} for row in rows]
    require(csv_rows == expected, "CSV and JSON differ: " + stem)
    return rows


def index(rows, key):
    values = {}
    for row in rows:
        value = row.get(key)
        require(isinstance(value, str) and value.strip() and value not in values, "Missing or duplicate " + key)
        values[value] = row
    return values


def exact_date(value):
    require(isinstance(value, str) and date.fromisoformat(value).isoformat() == value, "Invalid ISO date")
    return date.fromisoformat(value)


def public_url(value):
    require(isinstance(value, str), "Missing source URL")
    url = urlsplit(value)
    require(url.scheme in ("https", "http") and url.hostname and not (url.username or url.password),
            "Invalid public source URL")


def nonnegative(value):
    return type(value) is int and value >= 0


def validate_package(root, expected_batch):
    root = root.resolve(strict=True)
    raw = (root / "manifest.json").read_bytes()
    manifest = json_data(raw)
    require(isinstance(manifest, dict) and manifest.get("batch_id") == expected_batch, "Batch ID mismatch")
    require(manifest.get("batch_type") == "PUBLIC_RATE_OBSERVATIONS_NOT_ADDITIVE_SEED"
            and manifest.get("synthetic") is False and manifest.get("operational_import_allowed") is False
            and type(manifest.get("eligible_rate_count")) is int and manifest["eligible_rate_count"] == 0,
            "Expected a non-synthetic observation-only batch with zero operational approvals")
    exact_date(manifest.get("source_reference_date"))
    files = verified_files(root, manifest)
    require(rows_for(files, "load_candidate/rates") == [], "Operational candidates must be empty")

    sources = index(rows_for(files, "reference/source_registry"), "source_id")
    for source in sources.values():
        public_url(source.get("url"))
        require(isinstance(source.get("reuse_terms"), str) and source["reuse_terms"].strip(),
                "Missing source terms")
        exact_date(source.get("collected_date"))

    observations = index(rows_for(files, "observations/all_observations"), "observation_id")
    require(observations, "No observations")
    counts = Counter()
    fixed = 0
    for row in observations.values():
        source = sources.get(row.get("source_id"))
        require(source is not None and row.get("source_url") == source["url"]
                and row.get("collected_date") == source["collected_date"], "Observation source mismatch")
        require(row.get("synthetic") is False and row.get("load_eligible") is False
                and row.get("currency") == "KRW", "Observation classification or currency mismatch")
        category = row.get("category")
        require(category in ("crew", "equipment", "equipment_package", "other_cost"), "Unknown category")
        for key in ("item_name", "price_basis", "vat_treatment", "reuse_terms", "reuse_status",
                    "verification_status", "evidence_locator", "operational_state"):
            require(isinstance(row.get(key), str) and row[key].strip(), "Missing " + key)
        require(all(key in row for key in ("observed_price_krw", "price_min_krw", "price_max_krw",
                                         "price_reference_date", "valid_from", "valid_until", "unit")),
                "Missing nullable observation field")
        price, low, high = (row[key] for key in ("observed_price_krw", "price_min_krw", "price_max_krw"))
        if price is not None:
            require(nonnegative(price) and low is None and high is None, "Invalid fixed-price observation")
            fixed += 1
        else:
            require(nonnegative(low) and nonnegative(high) and low <= high, "Invalid price range")
        for key in ("price_reference_date", "valid_from", "valid_until"):
            if row[key] is not None:
                exact_date(row[key])
        if row["valid_from"] is not None and row["valid_until"] is not None:
            require(row["valid_from"] <= row["valid_until"], "Invalid validity period")
        counts[category] += 1

    queue = index(rows_for(files, "reference/approval_queue"), "observation_id")
    waiting = {key for key, row in observations.items() if row["operational_state"] == "APPROVAL_PENDING"}
    require(len(observations) == manifest.get("observation_count") and dict(counts) == manifest.get("counts")
            and set(queue) == waiting and len(queue) == manifest.get("approval_pending_equipment"),
            "Manifest counts or approval queue do not match")
    for key, row in queue.items():
        obs = observations[key]
        require(obs["category"] in ("equipment", "equipment_package") and row.get("source_id") == obs["source_id"]
                and row.get("state") == "APPROVAL_PENDING" and row.get("synthetic") is False
                and row.get("load_eligible") is False, "Invalid approval queue entry")
    return {"batch_id": expected_batch, "manifest_sha256": sha256(raw).hexdigest(), "verified_files": len(files),
            "source_registry_entries": len(sources),
            "observation_sources": len({row["source_id"] for row in observations.values()}),
            "observations": len(observations), "categories": dict(counts),
            "fixed_prices": fixed, "price_ranges": len(observations) - fixed,
            "without_complete_validity": sum(row["valid_from"] is None or row["valid_until"] is None
                                            for row in observations.values()),
            "approval_pending": len(queue), "operational_rates": 0}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--batch-id", required=True)
    args = parser.parse_args(argv)
    try:
        result = validate_package(args.package, args.batch_id)
    except ImportErrorDetail as exc:
        parser.exit(1, f"Package rejected: {exc}\n")
    except (OSError, ValueError, TypeError):
        parser.exit(1, "Package rejected: invalid or missing package data.\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
