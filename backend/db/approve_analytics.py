"""Verify and explicitly approve the reviewed STEP 10-A aggregate batch."""
import argparse
from getpass import GetPassWarning, getpass
from pathlib import Path
import warnings
from zipfile import BadZipFile

from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from backend.db.analytics_tables import batch, metric
from backend.db.import_analytics import (
    APPROVAL_REVISION, APPROVED_PROJECT, BATCH, ZIP_SHA256, build, matches_payload, sha256,
)
from backend.db.import_batch import ImportErrorDetail, require
from backend.db.import_reference import hosted_engine


def review(db, payload, approver, reason, *, apply=False):
    record, _ = payload
    params = dict(batch_id=record["batch_id"], digest=record["content_hash"],
                  approver=approver, reason=reason.strip())
    require(db.exec_driver_sql("SELECT version_num FROM public.alembic_version").scalars().all()
            == [APPROVAL_REVISION], "Approval migration required")
    require(1 <= len(params["reason"]) <= 500, "Enter an approval reason of 1–500 characters")
    require(db.scalar(text("""
        SELECT EXISTS (
            SELECT 1 FROM analytics_data.approval_actor a JOIN public.principal p ON p.id = a.principal_id
            WHERE a.db_role = session_user AND p.id = :approver
              AND p.kind = 'human' AND p.role = 'approver' AND p.active
        )
    """), params), "Active human approver and maintenance login binding required")
    query = select(batch).where(batch.c.batch_id == params["batch_id"])
    if apply:
        db.exec_driver_sql("SET LOCAL lock_timeout = '5s'")
        db.exec_driver_sql("SELECT pg_advisory_xact_lock(18428, 10)")
        query = query.with_for_update()
    before = db.execute(query).mappings().one_or_none()
    require(before is not None and before["review_status"] == "review_required", "Batch is not awaiting review")
    rows = db.execute(select(metric).where(metric.c.batch_id == params["batch_id"])
                      .order_by(metric.c.metric_key)).mappings()
    require(matches_payload(before, rows, payload), "Stored batch or metrics differ from reviewed package")
    if apply:
        db.execute(text("""
            INSERT INTO analytics_data.analysis_approval (batch_id, content_hash, approver_id, review_result, reason)
            VALUES (:batch_id, :digest, :approver, 'approved', :reason)
        """), params)
        db.execute(batch.update().where(batch.c.batch_id == params["batch_id"]).values(review_status="approved"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--project", required=True)
    parser.add_argument("--ca-cert", required=True, type=Path)
    parser.add_argument("--batch-hash", required=True)
    parser.add_argument("--approver", required=True)
    parser.add_argument("--reason", required=True, help="Non-sensitive approval reason")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm")
    args = parser.parse_args()
    engine = None
    try:
        require(args.project == APPROVED_PROJECT and args.ca_cert.is_file(), "Unexpected project or CA")
        require(sha256(args.package.read_bytes()).hexdigest() == ZIP_SHA256, "ZIP SHA-256 mismatch")
        payload = build(args.package)
        require(payload[0]["content_hash"] == args.batch_hash, "Reviewed batch hash mismatch")
        confirmation = f"APPROVE {args.project} {BATCH} {args.batch_hash} {args.approver}"
        require(not args.apply or args.confirm == confirmation, "Approval confirmation mismatch")
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            credential = getpass("Analytics maintenance Supabase URI: ")
        engine = hosted_engine(args.project, args.ca_cert, "postgres", credential)
        with engine.begin() as db:
            if not args.apply:
                db.exec_driver_sql("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            review(db, payload, args.approver, args.reason, apply=args.apply)
        print(f"{BATCH} {args.batch_hash}: {'approved' if args.apply else 'ready for approval'}")
    except ImportErrorDetail as exc:
        parser.exit(1, f"Analytics approval rejected: {exc}\n")
    except (OSError, ValueError, KeyError, EOFError, BadZipFile, GetPassWarning, SQLAlchemyError):
        parser.exit(1, "Analytics approval failed package, database or transaction validation.\n")
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    main()
