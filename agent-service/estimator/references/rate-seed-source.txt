"""Replay only the BE-01 development intake fixtures in a single transaction."""
import argparse
import csv
from datetime import date, datetime
from hashlib import sha256
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from backend.db import models as m
from backend.db.connection import database, engine_for, verify_target

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
DEV = DATA / "synthetic" / "development"
RATE_VERSIONS = {"v0.1": 1}
EXPECTED = {"client": 10, "project": 10, "email": 10, "rate": 20, "source": 5}


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["synthetic"] != "true":
                raise ValueError("Seed expects synthetic records only")
            yield row


def intake():
    clients = [dict(id=r["client_id"], display_name=r["name"], email=r["email"] or None, synthetic=True)
               for r in csv_rows(DEV / "clients.csv")]
    projects = []
    for r in csv_rows(DEV / "projects.csv"):
        fields = dict(video_type=r["project_type"] or None, budget_krw=int(r["requested_budget_krw"]),
                      shoot_date=r["shoot_start"] or None, location_label=r["location_code"] or None,
                      delivery_date=r["delivery_due"] or None, deliverable_spec=r["deliverable"] or None)
        requirements = dict(**fields, missing_fields=[key for key, value in fields.items() if value is None],
                            shoot_end=r["shoot_end"], shoot_days=int(r["shoot_days"]),
                            included_revision_rounds=int(r["included_revision_rounds"]))
        projects.append(dict(id=r["project_id"], client_id=r["client_id"],
                             project_family_id=r["project_family_id"], status="inquiry",
                             revision=1, requirements_json=requirements, synthetic=True))
    emails = [dict(id=r["email_id"], project_id=r["project_id"], source_message_id=r["source_message_id"],
                   sender=r["sender"], received_at=datetime.fromisoformat(r["received_at"]),
                   subject=r["subject"], body=r["body"], synthetic=True) for r in csv_rows(DEV / "emails.csv")]
    rates = [dict(id=r["rate_id"], version=RATE_VERSIONS[r["version"]],
                  kind={"personnel": "crew", "equipment": "equipment"}[r["kind"]],
                  name=r["name"], unit=r["unit"], unit_price_krw=int(r["unit_price_krw"]),
                  valid_from=date.fromisoformat(r["valid_from"]), valid_until=date.fromisoformat(r["valid_until"]),
                  currency=r["currency"], synthetic=True) for r in csv_rows(DEV / "rates.csv")]
    sources = []
    policy_ids = {f"POL-{number:02}" for number in range(1, 6)}
    for r in csv_rows(DATA / "metadata" / "source_registry.csv"):
        if r["source_id"] not in policy_ids:
            continue
        path = (DATA / r["local_path"]).resolve(strict=True)
        if not path.is_relative_to(DATA / "synthetic" / "policies") or sha256(path.read_bytes()).hexdigest() != r["sha256"]:
            raise ValueError("Policy path or hash does not match source registry")
        sources.append(dict(id=r["source_id"], project_id=None, uri=path.relative_to(ROOT).as_posix(),
                            license=r["usage_terms"] or None, synthetic=True, title=r["title"],
                            provider=r["provider"] or None, source_hash=r["sha256"], review_status=r["review_status"],
                            reference_date=date.fromisoformat(r["reference_date"]) if r["reference_date"] else None,
                            collected_at=datetime.fromisoformat(r["collected_at"]) if r["collected_at"] else None,
                            unit=r["unit"] or None, update_cycle=r["update_cycle"] or None))
    batches = ((m.client, clients), (m.project, projects), (m.email, emails), (m.rate, rates), (m.source, sources))
    for table, rows in batches:
        keys = list(table.primary_key.columns.keys())
        if len(rows) != EXPECTED[table.name] or len({tuple(r[k] for k in keys) for r in rows}) != len(rows):
            raise ValueError(f"Unexpected count or duplicate input keys for {table.name}")
    return batches


def seed(connection, batches=None):
    results = {}

    for table, rows in intake() if batches is None else batches:
        keys = list(table.primary_key.columns)
        added = 0

        for row in rows:
            statement = (
                insert(table)
                .values(**row)
                .on_conflict_do_nothing(index_elements=keys)
                .returning(*keys)
            )

            inserted_row = connection.execute(statement).first()

            if inserted_row is not None:
                added += 1

            match = [key == row[key.name] for key in keys]

            current = connection.execute(
                select(table).where(*match).with_for_update()
            ).mappings().one()

            if any(current[key] != value for key, value in row.items()):
                raise ValueError(
                    f"Seed conflict on {table.name} key "
                    f"{tuple(row[key.name] for key in keys)}"
                )

        results[table.name] = {
            "inserted": added,
            "unchanged": len(rows) - added
        }

    return results


def main():
    name = database(argparse.ArgumentParser(description=__doc__))
    engine = engine_for(name)
    try:
        with engine.begin() as connection:
            verify_target(connection, name)
            results = seed(connection)
        print(results)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
