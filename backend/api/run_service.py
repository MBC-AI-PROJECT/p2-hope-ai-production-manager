"""Run/event state and receipt-backed output attribution in the demo ledger."""
from datetime import UTC
import re
from uuid import uuid4

from sqlalchemy import func, or_, select

from backend.api import run_schemas as s, service as reads
from backend.api.core import ApiError
from backend.api.write_service import audit, require_project
from backend.db import models as m, plan_tables
from backend.db.hashing import content_hash
from backend.finance.estimate import MAX_DB_INT

R, E, L = m.agent_run, m.agent_event, m.audit_log
TRANSITIONS = {
    "queued": ("running", "cancelled"),
    "running": ("waiting_human", "succeeded", "failed", "cancelled"),
}
EVENT_STATES = ("running", "waiting_human")
LINKABLE_STATES = ("running",)
RUN_KEY = re.compile(r"^run:(RUN-[0-9a-f]{32}):[A-Za-z0-9][A-Za-z0-9_.:-]{0,90}$")
DOCUMENT_ACTIONS = {
    "email_draft.create": "EMAIL", "email_draft.revise": "EMAIL",
    "estimate.create": "ESTIMATE", "estimate.revise": "ESTIMATE",
    "invoice.create": "INVOICE", "invoice.revise": "INVOICE",
}
OUTPUT_ACTIONS = (*DOCUMENT_ACTIONS, "approval.request", "production_plan.save")
OUTPUT_OPERATIONS = {"B08", "B10", "B14", "B15", "B19", "B30", "B33", "candidateProductionPlanSave"}


def create(db, actor, trace, payload, key):
    if payload.mode == "live":
        raise ApiError(501, "live_agent_runs_disabled")
    require_project(db, payload.project_id)
    run_id = "RUN-" + uuid4().hex
    db.execute(R.insert().values(id=run_id, status="queued", revision=1, **payload.model_dump()))
    audit(db, actor, trace, "agent_run.create", run_id, payload.project_id,
          {"status": "queued", "revision": 1, "mode": payload.mode, "workflow": payload.workflow})
    return s.RunCreated(run_id=run_id, status="queued", revision=1)


def owner(db, row):
    owners = db.scalars(select(L.c.actor_id).where(L.c.project_id == row["project_id"],
        L.c.target_id == row["id"], L.c.action == "agent_run.create").limit(2)).all()
    return owners[0] if len(owners) == 1 else None


def check_owner(db, row, actor):
    registered = owner(db, row)
    if registered is None:
        raise ApiError(409, "run_owner_requires_review")
    if registered != actor:
        raise ApiError(403)


def locked_run(db, actor, key):
    project = db.scalar(select(R.c.project_id).where(R.c.id == key))
    if project is None:
        raise ApiError(404)
    require_project(db, project)
    row = db.execute(select(R).where(R.c.id == key, R.c.project_id == project)
                     .with_for_update()).mappings().one_or_none()
    if row is None:
        raise ApiError(404)
    check_owner(db, row, actor)
    if row["mode"] != "demo":
        raise ApiError(501, "live_agent_runs_disabled")
    return row


def verify_evidence(db, project_id, ids):
    if not ids:
        return
    source, chunk, email = m.source, m.chunk, m.email
    allowed_source = (source.c.synthetic.is_(True), source.c.review_status == "synthetic_local",
                      or_(source.c.project_id == project_id, source.c.project_id.is_(None)))
    visible = set(db.scalars(select(source.c.id).where(source.c.id.in_(ids), *allowed_source)
                             .with_for_update(read=True)))
    visible.update(db.scalars(select(chunk.c.id).join(source, source.c.id == chunk.c.source_id)
                             .where(chunk.c.id.in_(ids), *allowed_source).with_for_update(read=True)))
    visible.update(db.scalars(select(email.c.id).where(email.c.id.in_(ids), email.c.synthetic.is_(True),
        email.c.project_id == project_id).with_for_update(read=True)))
    if visible != set(ids):
        raise ApiError(422, "invalid_agent_event_evidence", code="VALIDATION_FAILED")


def record_event(db, actor, trace, payload, key):
    row = locked_run(db, actor, key)
    if row["status"] not in EVENT_STATES:
        raise ApiError(409, "run_not_accepting_events", code="INVALID_TRANSITION")
    last = db.scalar(select(func.max(E.c.sequence)).where(E.c.run_id == key)) or 0
    if last >= MAX_DB_INT:
        raise ApiError(409, "event_sequence_limit", code="INVALID_TRANSITION")
    if payload.sequence <= last and db.scalar(select(E.c.id).where(
            E.c.run_id == key, E.c.sequence == payload.sequence)) is not None:
        raise ApiError(409, "agent_event_sequence_exists", code="DUPLICATE_RESOURCE")
    if payload.sequence != last + 1:
        raise ApiError(409, "agent_event_sequence_out_of_order", code="INVALID_TRANSITION")
    verify_evidence(db, row["project_id"], payload.evidence_ids)
    event_id = "EVENT-" + uuid4().hex
    values = dict(id=event_id, run_id=key, **payload.model_dump())
    values["created_at"] = db.scalar(E.insert().values(**values).returning(E.c.created_at))
    audit(db, actor, trace, "agent_run.event", event_id, row["project_id"],
          {"run_id": key, "sequence": payload.sequence, "snapshot_hash": event_hash(values)})
    return s.RunEventCreated(event_id=event_id)


def run_view(db, row):
    records = db.scalars(select(L.c.details).where(
        L.c.project_id == row["project_id"], L.c.target_id == row["id"], L.c.action == "agent_run.update",
        L.c.details["revision"].as_string() == str(row["revision"])).limit(2)).all()
    if len(records) > 1 or (records and (not isinstance(records[0], dict)
            or records[0].get("status") != row["status"])):
        raise ApiError(409, "run_status_audit_mismatch")
    error = records[0].get("error_code") if records else None
    return reads.dto(s.RunView, dict(row, run_id=row["id"], error_code=error))


def update(db, actor, trace, payload, key):
    row = locked_run(db, actor, key)
    revision = row["revision"]
    if payload.expected_revision != revision:
        raise ApiError(409, code="STALE_VERSION")
    if payload.status not in TRANSITIONS.get(row["status"], ()) or revision >= MAX_DB_INT:
        raise ApiError(409, "agent_run_transition_not_allowed", code="INVALID_TRANSITION")
    updated = db.execute(R.update().where(R.c.id == key).values(status=payload.status, revision=revision + 1)
                         .returning(*R.c)).mappings().one()
    audit(db, actor, trace, "agent_run.update", key, row["project_id"],
          {"previous_status": row["status"], "status": payload.status,
           "previous_revision": revision, "revision": revision + 1, "error_code": payload.error_code})
    return run_view(db, updated)


def visible_runs():
    from backend.api.repository import PROJECTS, SYNTHETIC

    return select(R).select_from(PROJECTS.join(R, R.c.project_id == m.project.c.id)).where(*SYNTHETIC)


def list_runs(db, project_id, status, limit, cursor):
    scope = ["agent_runs", project_id, status]
    after = reads.decode_cursor(scope, cursor)
    query = visible_runs()
    if project_id is not None:
        reads.require_project(db, project_id)
        query = query.where(R.c.project_id == project_id)
    if status is not None:
        query = query.where(R.c.status == status)
    if after is not None:
        query = query.where(R.c.id > after)
    rows = db.execute(query.order_by(R.c.id).limit(limit + 1)).mappings().all()
    return reads.paginated(rows, limit, scope, "id", lambda row: run_view(db, row))


def origin_receipt(db, actor, trace):
    rows = db.execute(select(L).where(L.c.actor_id == actor, L.c.request_id == trace,
        L.c.action.in_(OUTPUT_ACTIONS)).limit(2)).mappings().all()
    return rows[0] if len(rows) == 1 else None


def output_from_receipt(db, receipt, project_id):
    action, target = receipt["action"], receipt["target_id"]
    details = receipt["details"]
    if receipt["project_id"] != project_id or not isinstance(details, dict):
        return None
    if action == "production_plan.save":
        version = plan_tables.version
        exists = db.scalar(select(version.c.id).where(version.c.id == target, version.c.project_id == project_id,
            version.c.synthetic.is_(True), version.c.content_hash == details.get("content_hash")))
        return {"plan_version_id": target} if exists else None

    document, approval = m.document_version, m.approval
    query = select(document.c.id).where(document.c.project_id == project_id,
                                      document.c.materialization_status == "ready")
    if action == "approval.request":
        query = query.join(approval, approval.c.document_version_id == document.c.id).where(
            approval.c.id == target, approval.c.requested_by == receipt["actor_id"],
            approval.c.validation_id == details.get("validation_id"),
            approval.c.content_hash == document.c.content_hash,
            approval.c.target_id == document.c.target_id, approval.c.target_type == document.c.target_type,
            approval.c.target_version == document.c.target_version)
        key = db.scalar(query)
        return ({"document_version_id": key, "approval_id": target}
                if key and details.get("document_version_id") == key else None)
    exists = db.scalar(query.where(document.c.id == target, document.c.target_type == DOCUMENT_ACTIONS[action],
                                    document.c.content_hash == details.get("content_hash")))
    return {"document_version_id": target} if exists else None


def link_receipt(db, actor, trace, idempotency_key):
    match = RUN_KEY.fullmatch(idempotency_key)
    if match is None:
        raise ApiError(422, "invalid_agent_run_receipt_key", code="INVALID_INPUT")
    receipt = origin_receipt(db, actor, trace)
    if receipt is None or receipt["project_id"] is None:
        raise ApiError(409, "agent_output_receipt_missing")
    run_id = match.group(1)
    row = db.execute(select(R).where(R.c.id == run_id, R.c.project_id == receipt["project_id"])
                     .with_for_update()).mappings().one_or_none()
    if row is None:
        raise ApiError(422, "agent_output_run_scope_mismatch", code="VALIDATION_FAILED")
    check_owner(db, row, actor)
    if row["mode"] != "demo" or row["status"] not in LINKABLE_STATES:
        raise ApiError(409, "run_not_accepting_outputs", code="INVALID_TRANSITION")
    ref = output_from_receipt(db, receipt, row["project_id"])
    if ref is None:
        raise ApiError(409, "unverified_agent_output")
    audit(db, actor, trace, "agent_run.output_link", run_id, row["project_id"], ref)


def linked_outputs(db, row):
    registered = owner(db, row)
    if registered is None:
        return None
    links = db.execute(select(L).where(L.c.action == "agent_run.output_link", L.c.target_id == row["id"],
        L.c.project_id == row["project_id"]).order_by(L.c.occurred_at, L.c.id)).mappings()
    by_key = {}
    for link in links:
        if link["actor_id"] != registered:
            return None
        receipt = origin_receipt(db, registered, link["request_id"])
        ref = output_from_receipt(db, receipt, row["project_id"]) if receipt is not None else None
        if ref is None or ref != link["details"]:
            return None
        by_key[tuple(sorted(ref.items()))] = s.OutputReference(**ref)
    approved_docs = {ref.document_version_id for ref in by_key.values() if ref.approval_id is not None}
    return [ref for ref in by_key.values() if ref.approval_id is not None or ref.document_version_id not in approved_docs]


def event_hash(row):
    fields = ("id", "run_id", "sequence", "stage", "event_type", "tool_name", "result_code", "evidence_ids")
    return content_hash(dict({field: row[field] for field in fields},
                             created_at=row["created_at"].astimezone(UTC).isoformat()))


def verify_event_history(db, run, events, registered):
    logged = db.execute(select(L.c.target_id, L.c.actor_id, L.c.details).where(
        L.c.project_id == run["project_id"], L.c.action == "agent_run.event",
        L.c.details["run_id"].as_string() == run["id"])).mappings().all()
    expected = {e["id"]: event_hash(e) for e in events}
    valid = {log["target_id"]: log["details"].get("snapshot_hash") for log in logged
             if log["actor_id"] == registered and isinstance(log["details"], dict)}
    if len(logged) != len(expected) or valid != expected:
        raise ApiError(409, "agent_event_history_requires_review")


def detail(db, key):
    row = db.execute(visible_runs().where(R.c.id == key)).mappings().one_or_none()
    if row is None:
        raise ApiError(404)
    events = db.execute(select(E).where(E.c.run_id == key).order_by(E.c.sequence)).mappings().all()
    registered = owner(db, row)
    if registered is not None:
        verify_event_history(db, row, events, registered)
    refs = linked_outputs(db, row)
    return s.RunDetail(run=run_view(db, row), events=[reads.dto(s.EventView, dict(e, event_id=e["id"])) for e in events],
        output_refs=refs, output_refs_status="REVIEW_REQUIRED" if refs is None else "verified_only")
