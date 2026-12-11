"""Append an approved package to a known isolated LOCAL PostgreSQL TEST cluster."""
import argparse
import csv
from datetime import date
from getpass import GetPassWarning, getpass
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path, PurePosixPath
import re
import warnings

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError
from sqlalchemy import URL, create_engine, select
from sqlalchemy.exc import SQLAlchemyError

from backend.api.schemas import Identifier, Money, ProjectStatus, Requirements
from backend.api.write_schemas import Revision, SyntheticAddress, Title
from backend.db import models as m
from backend.db.connection import TEST, verify_target
from backend.db.seed import seed


class ImportErrorDetail(ValueError):
    pass


class ClientRow(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    id: Identifier
    display_name: Title
    email: SyntheticAddress | None
    synthetic: bool


class ProjectRequirements(Requirements):
    model_config = ConfigDict(strict=True, extra="forbid")
    shoot_start: date | None = None
    shoot_end: date | None = None
    shoot_days: Revision | None = None
    included_revision_rounds: int | None = Field(default=None, ge=0, le=2147483647)


class ProjectRow(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    id: Identifier
    client_id: Identifier
    project_family_id: Identifier
    status: ProjectStatus
    revision: Revision
    title: Title
    requirements_json: ProjectRequirements
    synthetic: bool


class RateRow(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    id: Identifier
    version: Revision
    kind: str
    name: Title
    unit: Title
    unit_price_krw: Money
    valid_from: date
    valid_until: date
    currency: str
    synthetic: bool


FILES = ((m.client, "clients", TypeAdapter(list[ClientRow])),
         (m.project, "projects", TypeAdapter(list[ProjectRow])),
         (m.rate, "rates", TypeAdapter(list[RateRow])))
PROTECTED_PREFIXES = ("CLI-", "PRJ-", "DEV-FAM-", "RATE-P-", "RATE-E-")


def require(test, message):
    if not test:
        raise ImportErrorDetail(message)


def json_data(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "Duplicate JSON property")
            result[key] = value
        return result

    def invalid_constant(_value):
        raise ImportErrorDetail("Nonstandard JSON number")

    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique, parse_constant=invalid_constant)


def verified_files(root, manifest):
    listing = manifest.get("files")
    require(isinstance(listing, dict) and listing, "Manifest file list is missing")
    verified = {}
    for name, digest in listing.items():
        relative = PurePosixPath(name)
        require(relative.as_posix() == name and not relative.is_absolute()
                and all(part not in ("..", ".") and ":" not in part and "\\" not in part
                        for part in relative.parts), "Invalid manifest path")
        path = (root / name).resolve(strict=True)
        require(path.is_relative_to(root) and path.is_file(), "Manifest file outside package")
        raw = path.read_bytes()
        require(sha256(raw).hexdigest() == digest, "SHA-256 mismatch: " + name)
        verified[name] = raw
    return verified


def parse_batch(root, batch_id, prefix):
    root = root.resolve(strict=True)
    require(re.fullmatch(r"[A-Z][A-Z0-9]+-", prefix), "Specify an approved identifier prefix")
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", batch_id), "Invalid batch ID")
    manifest_raw = (root / "manifest.json").read_bytes()
    manifest = json_data(manifest_raw)
    require(isinstance(manifest, dict) and manifest.get("batch_id") == batch_id, "Batch ID mismatch")
    require(manifest.get("id_prefix", prefix) == prefix, "Manifest ID prefix mismatch")
    require(manifest.get("synthetic") is True, "Non-synthetic imports require a separate provenance and access review")
    for key in ("source_id", "source_type", "reference_date", "review_status"):
        require(isinstance(manifest.get(key), str) and manifest[key].strip(), "Incomplete batch provenance")
    date.fromisoformat(manifest["reference_date"])
    files = verified_files(root, manifest)
    require("reference/source_registry.csv" in files, "Source registry missing")
    sources = list(csv.DictReader(StringIO(files["reference/source_registry.csv"].decode("utf-8-sig"))))
    matching = [row for row in sources if row.get("source_id") == manifest["source_id"]]
    require(len(matching) == 1 and (matching[0].get("terms_or_scope") or "").strip()
            and (matching[0].get("synthetic") or "").lower() == "true"
            and matching[0].get("source_type") == manifest["source_type"]
            and matching[0].get("reference_date") == manifest["reference_date"],
            "Missing or inconsistent source registry metadata")
    counts = manifest.get("row_counts")
    if not isinstance(counts, dict):
        raise ImportErrorDetail("Manifest row counts missing")
    batches = []
    for table, basename, adapter in FILES:
        name = f"load_candidate/{basename}.json"
        require(name in files, "Missing candidate file: " + name)
        try:
            rows = adapter.validate_json(json.dumps(json_data(files[name])), strict=True)
        except ValidationError:
            raise ImportErrorDetail("Invalid row fields or types: " + name) from None
        require(type(counts.get(name)) is int and len(rows) == counts[name], "Row count mismatch: " + name)
        records = []
        keys = set()
        for row in rows:
            ids = [row.id]
            if isinstance(row, ProjectRow):
                ids.append(row.project_family_id)
                require(row.status == "inquiry" and row.revision == 1, "New projects must start at inquiry revision 1")
                req = row.requirements_json
                missing = {key for key in Requirements.model_fields
                           if key != "missing_fields" and getattr(req, key) is None}
                require(len(req.missing_fields) == len(missing) and set(req.missing_fields) == missing,
                        "Inconsistent project missing_fields")
                require(req.shoot_start is None or req.shoot_date == req.shoot_start, "Inconsistent shoot start")
                if req.shoot_end is not None:
                    if req.shoot_date is None or req.shoot_end < req.shoot_date:
                        raise ImportErrorDetail("Invalid shoot end")
                    require(req.shoot_days is None or req.shoot_days == (req.shoot_end - req.shoot_date).days + 1,
                            "Invalid shoot day count")
            require(row.synthetic and all(value.startswith(prefix) and len(value) > len(prefix)
                    and not value.startswith(PROTECTED_PREFIXES) for value in ids),
                    "Identifier outside the approved namespace or protected")
            record = row.model_dump()
            if isinstance(row, ProjectRow):
                record["requirements_json"] = row.requirements_json.model_dump(mode="json", exclude_unset=True)
            if isinstance(row, RateRow):
                require(row.kind in ("crew", "equipment") and row.currency == "KRW"
                        and row.valid_from <= row.valid_until, "Invalid rate kind, currency or validity")
            key = tuple(record[col.name] for col in table.primary_key.columns)
            require(key not in keys, "Duplicate primary key in " + table.name)
            keys.add(key)
            records.append(record)
        batches.append((table, records))
    total = sum(len(rows) for _, rows in batches)
    require(total > 0 and type(manifest.get("load_candidate_records")) is int
            and total == manifest["load_candidate_records"], "Candidate total mismatch")
    return batches, {"batch_id": batch_id, "manifest_sha256": sha256(manifest_raw).hexdigest(),
                     "verified_files": len(files), "source_id": manifest["source_id"],
                     "reference_date": manifest["reference_date"], "synthetic": True}


def import_batch(engine, batches, *, apply, port, data_directory):
    with engine.begin() as db:
        db.exec_driver_sql("SET TRANSACTION ISOLATION LEVEL READ COMMITTED" if apply else
                           "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        db.exec_driver_sql("SET LOCAL lock_timeout = '5s'")
        verify_target(db, TEST)
        directory, actual_port, address, schema = db.exec_driver_sql(
            "SELECT current_setting('data_directory'), inet_server_port(), host(inet_server_addr()), current_schema()"
        ).one()
        require(port != 5432 and port == actual_port and address == "127.0.0.1"
                and schema == "public" and Path(directory).resolve() == data_directory.resolve(),
                "Connection is not the specified isolated LOCAL TEST cluster")
        revisions = db.exec_driver_sql("SELECT version_num FROM public.alembic_version").scalars().all()
        require(revisions in (["0003_production_plan"], ["0004_reference_items"], ["0005_analytics"],
                              ["0006_analytics_approval"], ["0007_office_service"], ["0008_office_requirements_read"]),
                "Unexpected TEST migration")
        if apply:
            db.exec_driver_sql("LOCK TABLE public.client, public.project, public.rate IN SHARE ROW EXCLUSIVE MODE")
        results, pending = {}, []
        clients = {row["id"] for row in batches[0][1]}
        for table, rows in batches:
            fresh = []
            for row in rows:
                match = [col == row[col.name] for col in table.primary_key.columns]
                existing = db.execute(select(table).where(*match)).mappings().one_or_none()
                if existing is None:
                    fresh.append(row)
                else:
                    require(all(existing[key] == value for key, value in row.items()),
                            f"Existing {table.name} differs for ID {row['id']}")
                if table is m.project and row["client_id"] not in clients:
                    require(db.scalar(select(m.client.c.id).where(m.client.c.id == row["client_id"],
                                                                m.client.c.synthetic.is_(True))) is not None,
                            f"Missing synthetic client for project {row['id']}")
            pending.append((table, fresh))
            results[table.name] = {"planned_insert": len(fresh), "unchanged": len(rows) - len(fresh),
                                   "inserted": len(fresh) if apply else 0}
        if apply:
            seed(db, pending)
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--batch-id", required=True)
    parser.add_argument("--id-prefix", required=True)
    parser.add_argument("--port", required=True, type=int)
    parser.add_argument("--data-directory", required=True, type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535 or args.port == 5432 or not args.data_directory.is_dir():
        parser.error("Specify the isolated cluster data directory and its non-default port")
    try:
        batches, report = parse_batch(args.package, args.batch_id, args.id_prefix)
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            password = getpass("Isolated TEST p2_backend password: ")
        require(bool(password), "TEST password required")
        engine = create_engine(URL.create("postgresql+psycopg", username="p2_backend", password=password,
                                          host="127.0.0.1", port=args.port, database=TEST,
                                          query={"hostaddr": "127.0.0.1"}),
                               connect_args={"options": "-c timezone=UTC -c search_path=public",
                                             "connect_timeout": 5, "sslmode": "disable",
                                             "gssencmode": "disable"}, hide_parameters=True)
        try:
            report["tables"] = import_batch(engine, batches, apply=args.apply, port=args.port,
                                            data_directory=args.data_directory)
        finally:
            engine.dispose()
        print(json.dumps({"mode": "apply" if args.apply else "dry-run", **report}, indent=2))
    except ImportErrorDetail as exc:
        parser.exit(1, f"Import rejected: {exc}\n")
    except (GetPassWarning, EOFError):
        parser.exit(1, "Import rejected: use a terminal with hidden password input.\n")
    except (ValueError, OSError, SQLAlchemyError):
        parser.exit(1, "Import rejected: invalid package or isolated database operation failed.\n")


if __name__ == "__main__":
    main()
