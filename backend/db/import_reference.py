"""Append the approved STEP 08-E selection to the reference catalog."""
import argparse
from datetime import date
from getpass import GetPassWarning, getpass
from hashlib import sha256
import json
from pathlib import Path
import warnings

from alembic import command
from alembic.config import Config
from sqlalchemy import URL, create_engine, make_url, select
from sqlalchemy.exc import SQLAlchemyError

from backend.db import models as m
from backend.db.connection import TEST, engine_for_url, verify_target
from backend.db.import_batch import ImportErrorDetail, json_data, require, verified_files
from backend.db.reference_tables import PREVIOUS_REVISION, REFERENCE_REVISION, reference_item
from backend.db.seed import seed

ROOT = Path(__file__).resolve().parents[2]
DATASETS = {
    "catalog/crew_roles.json": ("crew_role", "onet", "label_ko"),
    "catalog/equipment_lensfun.json": ("equipment_model", "lensfun", "model"),
    "catalog/equipment_wikidata.json": ("equipment_model", "wikidata", "model"),
    "catalog/facilities.json": ("facility", "kocca_facilities", "name"),
    "catalog/production_types.json": ("production_type", "kocca_types", "name"),
    "observations/facility_price_observations.json": ("price_observation", "kocca_facility_prices", "facility_name"),
}
NOTICES = {
    "onet": "O*NET 31.0 Database, USDOL/ETA, CC BY 4.0. TEAM HOPE selected records and added Korean labels. "
            "USDOL/ETA has not endorsed these changes.",
    "lensfun": "Lensfun contributors, database v0.3.4, CC BY-SA 3.0. "
               "TEAM HOPE extracted model, manufacturer and mount fields and deduplicated records. "
               "Redistributed adapted Lensfun dataset retains CC BY-SA 3.0.",
    "wikidata": "Wikidata structured statements, CC0 1.0. TEAM HOPE selected model and manufacturer facts.",
    "kocca_facilities": "KOCCA facility table preview, public data portal. Original CSV was not cross-checked.",
    "kocca_types": "KOCCA production outcomes preview. Counts describe the preview sample.",
    "kocca_facility_prices": "KOCCA facility price observation. Verify pricing conditions and effective dates with the provider.",
}
REGISTRY = "reference/source_registry.json"


def load_selection(package, selection, expected_sha=None):
    raw_selection = selection.read_bytes()
    digest = sha256(raw_selection).hexdigest()
    if expected_sha:
        require(digest == expected_sha, "Selection SHA-256 mismatch")
    subset = json_data(raw_selection)
    root = package.resolve(strict=True)
    raw_manifest = (root / "manifest.json").read_bytes()
    manifest = json_data(raw_manifest)
    batch = manifest["batch"]
    require(subset["batch_id"] == batch and subset["operator_rate_count"] == 0
            and sha256(raw_manifest).hexdigest() == subset["source_manifest_sha256"]
            and manifest["synthetic"] is False and manifest["operational_import_allowed"] is False,
            "Selection does not match the reference-only manifest")
    groups = subset["datasets"]
    names = [group["file"] for group in groups]
    require(len(set(names)) == len(names) and set(names) <= DATASETS.keys(), "Unexpected or repeated dataset")
    files = verified_files(root, {"files": {p: manifest["files"][p] for p in [REGISTRY, *names]}})
    registry = {row["source_id"]: row for row in json_data(files[REGISTRY])}
    sources, items = {}, {}
    for group in groups:
        path = group["file"]
        category, dataset, name_key = DATASETS[path]
        require(group["category"] == category, "Selection category mismatch")
        ids = group["record_ids"]
        rows = json_data(files[path])
        by_id = {row["id"]: row for row in rows}
        require(len(by_id) == len(rows) and len(set(ids)) == len(ids)
                and set(ids) <= by_id.keys(), "Duplicate or missing observation ID")
        for key in ids:
            row = by_id[key]
            sid = row["source_id"]
            collected = date.fromisoformat(row["collected_date"])
            require(key.startswith("P208D-") and sid.startswith("P208D-SRC-")
                    and key not in items and row["synthetic"] is False
                    and row[name_key].strip(), "Invalid public reference row")
            src = registry[sid]
            require(row["source_url"] == src["url"] and row["license"] == src["license"],
                    "Inconsistent source provenance")
            related = sorted(set(row.get("source_ids", [])) - {sid})
            for source_id in [sid, *related]:
                source = registry[source_id]
                require(source_id.startswith("P208D-SRC-") and source["url"].startswith("https://")
                        and source["license"].strip() and source["terms"].startswith("https://"),
                        "Invalid source URL, terms or namespace")
                sources[source_id] = dict(id=source_id, project_id=None, uri=source["url"], license=source["license"],
                                          title=source["provider"], provider=source["provider"],
                                          synthetic=False, review_status="reference_only")
            details = {k: v for k, v in row.items() if k not in
                       {"id", "source_id", "source_ids", "source_url", "license", "source_revision",
                        "collected_date", "synthetic"}}
            if category == "price_observation":
                details.update(observation_date=collected.isoformat(), price_min_krw=None, price_max_krw=None,
                               use="reference_only")
            attribution = dict(terms_url=src["terms"], source_revision=src["source_revision"],
                               notice=NOTICES[dataset], related_source_ids=related,
                               related_source_urls=[registry[k]["url"] for k in related])
            items[key] = dict(id=key, category=category, name=row[name_key], source_id=sid, dataset=dataset,
                              batch_id=batch, collected_date=collected, reference_date=None,
                              review_status="reference_only", synthetic=False,
                              details=details, attribution=attribution)
    require(bool(items), "Selection is empty")
    return list(sources.values()), list(items.values()), digest


def migrate_reference(db, hosted):
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes.update(connection=db, hosted_reference=hosted)
    command.upgrade(config, REFERENCE_REVISION)


def process(engine, sources, items, *, apply=False, migrate=False, local=None):
    if local is None:
        url = engine.url
        require(bool(url.host and url.host.endswith((".supabase.co", ".pooler.supabase.com"))),
                "Unexpected hosted connection")
    with engine.begin() as db:
        db.exec_driver_sql("SET TRANSACTION ISOLATION LEVEL READ COMMITTED" if apply else
                           "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        db.exec_driver_sql("SET LOCAL lock_timeout = '5s'")
        verify_target(db, TEST, hosted=local is None)
        require(db.exec_driver_sql("SELECT current_schema()").scalar_one() == "public", "Wrong database schema")
        if local is not None:
            port, directory = local
            found, actual, addr = db.exec_driver_sql(
                "SELECT current_setting('data_directory'), inet_server_port(), host(inet_server_addr())").one()
            require(port != 5432 and port == actual and addr == "127.0.0.1"
                    and Path(found).resolve() == directory.resolve(), "Not the specified isolated LOCAL cluster")
        if apply:
            db.exec_driver_sql("SELECT pg_advisory_xact_lock(18428, 8)")
        revisions = db.exec_driver_sql("SELECT version_num FROM public.alembic_version").scalars().all()
        require(revisions in ([PREVIOUS_REVISION], [REFERENCE_REVISION]), "Unexpected migration")
        present = db.exec_driver_sql("SELECT to_regclass('reference_data.reference_item') IS NOT NULL").scalar_one()
        require(present == (revisions == [REFERENCE_REVISION]), "Unexpected reference table state")
        if not present and apply:
            require(migrate, "Apply the reference migration with --migrate")
            migrate_reference(db, hosted=local is None)
            present = True
        if apply:
            db.exec_driver_sql("LOCK TABLE public.source, reference_data.reference_item IN SHARE ROW EXCLUSIVE MODE")
        batches = []
        report = {}
        for table, rows, exists in ((m.source, sources, True), (reference_item, items, present)):
            fresh = []
            for row in rows:
                existing = None
                if exists:
                    existing = db.execute(select(table).where(table.c.id == row["id"])).mappings().one_or_none()
                if existing is None:
                    fresh.append(row)
                else:
                    require(all(existing[key] == value for key, value in row.items()),
                            f"Existing {table.name} differs: {row['id']}")
            batches.append((table, fresh))
            report[table.name] = dict(planned_insert=len(fresh), inserted=len(fresh) if apply else 0,
                                      unchanged=len(rows) - len(fresh))
        if apply:
            seed(db, batches)
    return report


def hosted_engine(project_ref, certificate, database, prompt):
    url = make_url(prompt)
    host = url.host or ""
    pooled = host.endswith(".pooler.supabase.com") and (url.username or "").endswith("." + project_ref)
    direct = host == f"db.{project_ref}.supabase.co"
    require(project_ref.isascii() and project_ref.isalnum() and (direct or pooled)
            and url.database == database and certificate.is_file() and url.port in (None, 5432),
            "Hosted DB, project ref, port or certificate mismatch")
    secure = url.set(port=5432, query={"sslmode": "verify-full", "sslrootcert": str(certificate.resolve()),
                                      "gssencmode": "disable"})
    return engine_for_url(secure.render_as_string(hide_password=False))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("selection", type=Path)
    parser.add_argument("--port", type=int)
    parser.add_argument("--data-directory", type=Path)
    parser.add_argument("--hosted-project-ref")
    parser.add_argument("--database")
    parser.add_argument("--ca-cert", type=Path)
    parser.add_argument("--selection-sha256")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--migrate", action="store_true")
    parser.add_argument("--confirm")
    args = parser.parse_args(argv)
    engine = None
    try:
        sources, items, digest = load_selection(args.package, args.selection, args.selection_sha256)
        require(not args.migrate or args.apply, "--migrate requires --apply")
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            if args.hosted_project_ref:
                require(args.database and args.ca_cert and args.selection_sha256
                        and args.port is None and args.data_directory is None, "Incomplete hosted target configuration")
                if args.apply:
                    require(args.confirm == f"APPLY {args.hosted_project_ref} {digest}", "Hosted apply confirmation mismatch")
                engine = hosted_engine(args.hosted_project_ref, args.ca_cert, args.database,
                                       getpass("Approved Supabase session URI: "))
                local = None
            else:
                require(args.port is not None and 1 <= args.port <= 65535 and args.port != 5432
                        and args.data_directory and args.data_directory.is_dir(), "Specify an isolated LOCAL cluster")
                password = getpass("Isolated TEST p2_backend password: ")
                require(bool(password), "TEST password required")
                local = (args.port, args.data_directory)
                engine = create_engine(URL.create("postgresql+psycopg", username="p2_backend", password=password,
                                                  host="127.0.0.1", port=args.port, database=TEST,
                                                  query={"hostaddr": "127.0.0.1"}),
                                       connect_args={"options": "-c timezone=UTC -c search_path=public",
                                                     "sslmode": "disable", "gssencmode": "disable",
                                                     "connect_timeout": 5}, hide_parameters=True)
        result = process(engine, sources, items, apply=args.apply, migrate=args.migrate, local=local)
        print(json.dumps(dict(mode="apply" if args.apply else "dry-run", selection_sha256=digest, tables=result),
                         indent=2))
    except ImportErrorDetail as exc:
        parser.exit(1, f"Reference import rejected: {exc}\n")
    except (ValueError, OSError, SQLAlchemyError, RuntimeError, KeyError, TypeError, GetPassWarning, EOFError):
        parser.exit(1, "Reference import failed. Check package, target, role and hidden terminal input.\n")
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    main()
