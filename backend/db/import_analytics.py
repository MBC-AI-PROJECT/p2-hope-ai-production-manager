"""Stage STEP 10-A aggregates in the dedicated analytics schema."""
import argparse
from datetime import date
from getpass import GetPassWarning, getpass
from hashlib import sha256
from pathlib import Path
import warnings
from zipfile import BadZipFile, ZipFile

from sqlalchemy import URL, create_engine, inspect, select
from sqlalchemy.exc import SQLAlchemyError

from backend.db.analytics_tables import REVISION, batch, metric
from backend.db.connection import TEST, verify_target
from backend.db.hashing import content_hash
from backend.db.import_batch import ImportErrorDetail, json_data, require
from backend.db.import_reference import ROOT, hosted_engine
from backend.db.seed import seed

BATCH = "STEP10A-20261208-V02"
SOURCE = "STEP10A-COHORT-20261208"
APPROVED_PROJECT = "rpttezfaefshyjqcnnnu"
ZIP_SHA256 = "3860fdacce9e3cb5adda0653839c17fa722786f1dae9715fe0b511e5bf25eaf6"
APPROVAL_REVISION = "0006_analytics_approval"
STATE_KEYS = {"PARSED", "EXACT_DUPLICATE", "INVALID_OFFICE_CONTAINER", "PDF_READ_ERROR", "POSSIBLE_CONTRACT"}
TYPES = {"estimate", "unclassified", "invoice", "budget"}


def aggregate(data, allowed):
    require(set(data) == {"today", "earlier"}, "Unexpected cohort")
    result = {}
    for counts in data.values():
        for key, value in counts.items():
            require(key in allowed and type(value) is int and value >= 0, "Unapproved aggregate key or value")
            result[key] = result.get(key, 0) + value
    require(set(result) == allowed, "Incomplete aggregate")
    return result


def build(package, *, reviewed=False):
    with ZipFile(package) as archive:
        selected = ("out/raw_metrics.json", "out/dashboard_metrics_v02.json")
        for name in selected:
            require(archive.namelist().count(name) == 1 and archive.getinfo(name).file_size < 1_000_000,
                    "Invalid aggregate member")
        raw = json_data(archive.read(selected[0]))
        dashboard = json_data(archive.read(selected[1]))
    require(raw == dashboard["raw_actual_step10a"] and raw["data_origin"] == "INTERNAL_SOURCE_DERIVED",
            "Aggregate files disagree or source is ineligible")
    states = aggregate(raw["states"], STATE_KEYS)
    counts = aggregate(raw["document_types"], TYPES)
    passed = states["PARSED"]
    failed = states["INVALID_OFFICE_CONTAINER"] + states["PDF_READ_ERROR"]
    excluded = states["EXACT_DUPLICATE"] + states["POSSIBLE_CONTRACT"]
    require(min(passed, failed, excluded, *counts.values()) >= 5 and sum(counts.values()) == passed,
            "Small cell or inconsistent partition")
    # Only one whole-cohort partition is released. Drop period, failure subtype,
    # tag intersections, model labels, and all non-aggregate ZIP members.
    rows: list[dict[str, str | int]] = [dict(id=f"{BATCH}-{key}", batch_id=BATCH, category="document_type", metric_key=key,
                 value=value, unit="documents", denominator=passed, basis="all_successful_unique_files")
            for key, value in sorted(counts.items())]
    record = dict(batch_id=BATCH, source_key=SOURCE, attempted_count=sum(states.values()),
                  success_count=passed, failed_count=failed, excluded_count=excluded,
                  analysis_date=date(2026, 12, 8), collection_date=date(2026, 12, 8),
                  review_status="local_reviewed" if reviewed else "review_required")
    record["content_hash"] = content_hash({"batch": {k: str(v) if isinstance(v, date) else v
                                          for k, v in record.items() if k != "review_status"},
                                          "metrics": rows})
    return record, rows


def load(engine, payload, *, port=None, directory=None, apply=False, hosted=False, migrate=False):
    record, rows = payload
    if hosted:
        url = engine.url
        host = url.host or ""
        valid_host = (host == f"db.{APPROVED_PROJECT}.supabase.co"
                      or host.endswith(".pooler.supabase.com")
                      and (url.username or "").endswith("." + APPROVED_PROJECT))
        require(valid_host and url.database == "postgres" and url.query.get("sslmode") == "verify-full"
                and bool(url.query.get("sslrootcert")), "Unexpected hosted transport")
    with engine.begin() as db:
        db.exec_driver_sql("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY" if not apply else
                           "SET TRANSACTION ISOLATION LEVEL READ COMMITTED, READ WRITE")
        verify_target(db, TEST, hosted=hosted)
        require(db.exec_driver_sql("SELECT current_schema()").scalar_one() == "public", "Unexpected DB schema")
        if hosted:
            from backend.db.models import project
            require(record["review_status"] == "review_required", "Hosted records must await review")
            require(db.scalar(select(project.c.id).where(project.c.id == "PRJ-001")) is not None,
                    "Protected project missing")
        else:
            actual, found, address = db.exec_driver_sql(
                "SELECT inet_server_port(), current_setting('data_directory'), host(inet_server_addr())").one()
            require(directory is not None and actual == port != 5432 and address == "127.0.0.1"
                    and Path(found).resolve() == directory.resolve(), "Unexpected isolated cluster")
        if apply:
            db.exec_driver_sql("SET LOCAL lock_timeout = '5s'")
            db.exec_driver_sql("SELECT pg_advisory_xact_lock(18428, 10)")
        revisions = db.exec_driver_sql("SELECT version_num FROM public.alembic_version").scalars().all()
        require(revisions in (["0004_reference_items"], [REVISION], [APPROVAL_REVISION]), "Unexpected migration")
        if revisions == ["0004_reference_items"]:
            require(not inspect(db).has_schema("analytics_data"), "Unexpected pre-existing analytics schema")
            if not apply:
                return len(rows)
            require(migrate, "Applying from 0004 requires --migrate")
        if apply and migrate and revisions != [APPROVAL_REVISION]:
            from alembic import command
            from alembic.config import Config
            config = Config(str(ROOT / "alembic.ini"))
            config.attributes.update(connection=db, hosted_analytics=hosted)
            command.upgrade(config, APPROVAL_REVISION)
        inspector = inspect(db)
        for table in (batch, metric):
            columns = inspector.get_columns(table.name, schema=table.schema)
            require({column["name"] for column in columns} == set(table.c.keys()), "Unexpected analytics table shape")
            pk = inspector.get_pk_constraint(table.name, schema=table.schema)
            require(pk["constrained_columns"] == list(table.primary_key.columns.keys()), "Unexpected analytics primary key")
        fk = inspector.get_foreign_keys(metric.name, schema=metric.schema)
        require(any(k["constrained_columns"] == ["batch_id"] and k["referred_table"] == batch.name
                    and k["referred_schema"] == batch.schema and k["referred_columns"] == ["batch_id"] for k in fk),
                "Unexpected analytics foreign key")
        if apply:
            db.exec_driver_sql("SET LOCAL lock_timeout = '5s'")
            db.exec_driver_sql("LOCK TABLE analytics_data.analysis_batch, analytics_data.analysis_metric "
                               "IN SHARE ROW EXCLUSIVE MODE")
        prior = db.execute(select(batch).where(batch.c.batch_id == record["batch_id"])).mappings().one_or_none()
        if prior is not None:
            saved = db.execute(select(metric).where(metric.c.batch_id == record["batch_id"])
                               .order_by(metric.c.metric_key)).mappings().all()
            require(matches_payload(prior, saved, payload), "Analytics batch conflict")
            return 0
        require(db.scalar(select(batch.c.batch_id).where(batch.c.source_key == record["source_key"])) is None,
                "Overlapping cohort already registered")
        if apply:
            seed(db, ((batch, [record]), (metric, rows)))
    return len(rows)


def matches_payload(prior, saved, payload):
    record, rows = payload
    return ({k: v for k, v in prior.items() if k != "review_status"}
            == {k: v for k, v in record.items() if k != "review_status"}
            and list(map(dict, saved)) == rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--sha256", required=True, help="Independently verified ZIP digest")
    parser.add_argument("--port", type=int)
    parser.add_argument("--data-directory", type=Path)
    parser.add_argument("--hosted-project-ref")
    parser.add_argument("--ca-cert", type=Path)
    parser.add_argument("--batch-hash")
    parser.add_argument("--migrate", action="store_true")
    parser.add_argument("--confirm")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--local-reviewed", action="store_true", help="Mark reviewed for isolated LOCAL API testing only")
    args = parser.parse_args()
    engine = None
    try:
        require(sha256(args.package.read_bytes()).hexdigest() == args.sha256, "ZIP SHA-256 mismatch")
        payload = build(args.package, reviewed=args.local_reviewed)
        hosted = args.hosted_project_ref is not None
        digest = payload[0]["content_hash"]
        require(not args.migrate or args.apply, "--migrate requires --apply")
        if hosted:
            require(args.hosted_project_ref == APPROVED_PROJECT and args.ca_cert and args.ca_cert.is_file()
                    and args.port is None and args.data_directory is None and not args.local_reviewed
                    and args.sha256 == ZIP_SHA256 and args.batch_hash == digest,
                    "Missing or invalid hosted project, certificate, batch approval hash or review mode")
            require(not args.apply or args.confirm == f"APPLY {APPROVED_PROJECT} {BATCH} {digest}",
                    "Hosted apply confirmation mismatch")
        else:
            require(args.port and 0 < args.port <= 65535 and args.port != 5432
                    and args.data_directory and args.data_directory.is_dir(),
                    "Provide the disposable LOCAL cluster identity")
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            credential = getpass("Approved Supabase URI: " if hosted else "Isolated TEST password: ")
        if hosted:
            engine = hosted_engine(APPROVED_PROJECT, args.ca_cert, "postgres", credential)
        else:
            engine = create_engine(URL.create("postgresql+psycopg", host="127.0.0.1", port=args.port,
                                          database=TEST, username="p2_backend", password=credential,
                                          query={"hostaddr": "127.0.0.1"}),
                               connect_args={"options": "-c timezone=UTC -c search_path=public",
                                             "sslmode": "disable", "connect_timeout": 5}, hide_parameters=True)
        added = load(engine, payload, port=args.port, directory=args.data_directory, apply=args.apply,
                     hosted=hosted, migrate=args.migrate)
        print(f"Batch {BATCH}, content hash {digest}")
        print(f"{'inserted' if args.apply else 'planned'} metrics: {added}")
    except ImportErrorDetail as exc:
        parser.exit(1, f"Analytics import rejected: {exc}\n")
    except (ValueError, TypeError, KeyError, OSError, SQLAlchemyError, RuntimeError, BadZipFile, GetPassWarning, EOFError):
        parser.exit(1, "Analytics import failed package or isolated target validation.\n")
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    main()
