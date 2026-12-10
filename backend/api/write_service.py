"""Atomic write operations and bound SQLAlchemy statements for synthetic DEMO data."""
from datetime import UTC, datetime
from typing import Literal, TypedDict
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from backend.api import repository as reads
from backend.api.core import ApiError, success
from backend.api.service import project_dto
from backend.api.write_schemas import DraftCreated, EmailCreated, ProjectCreated, RequirementsInput
from backend.db import models as m
from backend.db.connection import verify_target
from backend.db.hashing import content_hash

EDITABLE_STATES = {"inquiry", "needs_info", "planning"}
REQUIREMENT_KEYS = tuple(key for key in RequirementsInput.model_fields if key != "missing_fields")


class EmailVersionFields(TypedDict):
    document_version_id: str
    target_type: Literal["EMAIL"]
    target_id: str
    target_version: int
    content_hash: str
    status: Literal["draft"]


def run_write(request, actor, key, body_hash, status, operation, payload, project_id=None, *, check_replay=None):
    state = request.app.state
    if state.engine is None or not state.config.valid:
        raise ApiError(503)
    principal_id, kind, role = actor
    route = f"{request.method} {request.url.path}"
    table = m.idempotency_record
    match = (table.c.principal_id == principal_id, table.c.route == route, table.c.key == key)
    try:
        with state.engine.begin() as db:
            db.exec_driver_sql("SET TRANSACTION ISOLATION LEVEL READ COMMITTED, READ WRITE")
            try:
                verify_target(db, state.config.database, hosted=bool(state.config.database_url))
            except RuntimeError:
                raise ApiError(503) from None
            principal = m.principal
            valid = db.scalar(select(principal.c.id).where(
                principal.c.id == principal_id, principal.c.active.is_(True),
                principal.c.kind == kind, principal.c.role == role).with_for_update(read=True))
            if valid is None:
                raise ApiError(403)
            claimed = db.execute(insert(table).values(
                principal_id=principal_id, route=route, key=key, body_hash=body_hash
            ).on_conflict_do_nothing(index_elements=list(table.primary_key.columns))
                .returning(table.c.key)).scalar_one_or_none()
            if claimed is None:
                prior = db.execute(select(table).where(*match)).mappings().one()
                if prior["body_hash"] != body_hash:
                    raise ApiError(409, code="IDEMPOTENCY_CONFLICT")
                if prior["http_status"] != status or prior["response_json"] is None:
                    raise ApiError(500)
                if check_replay is not None:
                    check_replay(db, principal_id, request.state.request_id, payload,
                                 project_id, prior["response_json"])
                return prior["response_json"]
            data = operation(db, principal_id, request.state.request_id, payload, project_id)
            if key.startswith("run:RUN-"):
                from backend.api.run_service import OUTPUT_OPERATIONS, link_receipt

                if request.scope["route"].operation_id in OUTPUT_OPERATIONS:
                    if (kind, role) != ("agent", "agent"):
                        raise ApiError(403)
                    link_receipt(db, principal_id, request.state.request_id, key)
            packed = success(request, data).model_dump(mode="json")
            db.execute(table.update().where(*match).values(http_status=status, response_json=packed))
        return packed
    except IntegrityError as exc:
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise ApiError(409, code="DUPLICATE_RESOURCE") from None
        raise ApiError(500) from None
    except SQLAlchemyError:
        raise ApiError(503) from None


def audit(db, actor, trace, action, target, project_id, details):
    db.execute(m.audit_log.insert().values(id=uuid4().hex, actor_id=actor, request_id=trace,
               action=action, target_id=target, project_id=project_id,
               occurred_at=datetime.now(UTC), details=details))


def requirements(values, previous=None):
    result = dict.fromkeys(REQUIREMENT_KEYS)
    result.update(previous or {})
    result.update(values.model_dump(mode="json", exclude_unset=True, exclude={"missing_fields"}))
    result["missing_fields"] = [key for key in REQUIREMENT_KEYS if result[key] is None]
    return result


def require_client(db, key):
    table = m.client
    if db.scalar(select(table.c.id).where(table.c.id == key, table.c.synthetic.is_(True))
                 .with_for_update(read=True)) is None:
        raise ApiError(404)


def require_project(db, key, *, update=False, allow_closed=False):
    query = select(*reads.PROJECT_COLUMNS).select_from(reads.PROJECTS).where(
        *reads.SYNTHETIC, m.project.c.id == key)
    row = db.execute(query.with_for_update(of=(m.project, m.client), read=not update)).mappings().one_or_none()
    if row is None:
        raise ApiError(404)
    if not allow_closed:
        require_open_project(row)
    return row


def require_open_project(project):
    if project["status"] == "closed":
        raise ApiError(409, "project_closed", code="INVALID_TRANSITION")


def new_project(db, title, client_id, fields, *, office_hosted=False):
    if office_hosted:
        # The project FK protects the client reference. Hosting does not require
        # UPDATE privileges on client merely to lock a row during intake.
        synthetic = db.scalar(select(m.client.c.synthetic).where(m.client.c.id == client_id))
        if synthetic is None:
            raise ApiError(404)
    else:
        require_client(db, client_id)
        synthetic = True
    key = "PRJ-" + uuid4().hex
    statement = m.project.insert()
    if office_hosted:
        statement = statement.inline()
    db.execute(statement.values(id=key, client_id=client_id,
               project_family_id="DEV-FAM-" + uuid4().hex, title=title, status="inquiry", revision=1,
               requirements_json=fields, synthetic=synthetic))
    return key


def create_project(db, actor, trace, payload, project_id):
    key = new_project(db, payload.title, payload.client_id, requirements(payload.requirements))
    audit(db, actor, trace, "project.create", key, key, {"client_id": payload.client_id})
    return ProjectCreated(project_id=key, status="inquiry", revision=1)


def received_email_hash(row):
    fields = {key: row[key] for key in ("id", "project_id", "source_message_id", "sender", "subject", "body")}
    return content_hash(dict(fields, received_at=row["received_at"].astimezone(UTC).isoformat()))


def create_email(db, actor, trace, payload, project_id):
    key = payload.project_id
    if key is None:
        key = new_project(db, payload.subject, payload.client_id, requirements(RequirementsInput()))
        audit(db, actor, trace, "project.create", key, key, {"client_id": payload.client_id, "via": "email"})
    else:
        project = require_project(db, key)
        if payload.client_id is not None and project["client_id"] != payload.client_id:
            raise ApiError(422, code="VALIDATION_FAILED")
    email_id = "EML-" + uuid4().hex
    message = dict(id=email_id, project_id=key, source_message_id=payload.source_message_id,
                   sender=payload.sender, received_at=datetime.now(UTC), subject=payload.subject,
                   body=payload.body, synthetic=True)
    db.execute(m.email.insert().values(**message))
    audit(db, actor, trace, "email.create", email_id, key,
          {"source_message_id": payload.source_message_id, "snapshot_hash": received_email_hash(message)})
    return EmailCreated(email_id=email_id, project_id=key)


def update_requirements(db, actor, trace, payload, project_id):
    project = require_project(db, project_id, update=True)
    email = m.email
    owner = db.scalar(select(email.c.project_id).where(
        email.c.id == payload.source_email_id, email.c.synthetic.is_(True)).with_for_update(read=True))
    if owner is None:
        raise ApiError(404)
    if owner != project_id:
        raise ApiError(422, code="VALIDATION_FAILED")
    if project["revision"] != payload.expected_revision:
        raise ApiError(409, code="STALE_VERSION")
    if project["status"] not in EDITABLE_STATES:
        raise ApiError(409, code="INVALID_TRANSITION")
    before = project["requirements_json"]
    after = requirements(payload.requirements, before)
    revision = project["revision"] + 1
    result = project_dto(dict(project, requirements_json=after, revision=revision))
    db.execute(m.project.update().where(m.project.c.id == project_id)
               .values(requirements_json=after, revision=revision))
    audit(db, actor, trace, "project.requirements.update", project_id, project_id,
          {"before": before, "after": after, "source_email_id": payload.source_email_id,
           "previous_revision": project["revision"], "revision": revision})
    return result


def create_draft(db, actor, trace, payload, project_id):
    project_id = payload.project_id
    project = require_project(db, project_id, allow_closed=True)
    fields = store_email_version(db, payload, "DRAFT-" + uuid4().hex, 1, project=project)
    doc_id = fields["document_version_id"]
    audit(db, actor, trace, "email_draft.create", doc_id, project_id,
          {"content_hash": fields["content_hash"]})
    return DraftCreated.model_validate(fields)


def store_email_version(db, payload, target_id: str, version: int, *, project=None) -> EmailVersionFields:
    project_id = payload.project_id
    related = payload.related_estimate_document_id
    if related is not None:
        estimate, document = m.estimate, m.document_version
        reference = db.execute(select(estimate.c.project_id, document.c.materialization_status)
            .select_from(estimate.join(document, estimate.c.document_version_id == document.c.id))
            .where(estimate.c.document_version_id == related)
            .with_for_update(read=True, of=(estimate, document))).mappings().one_or_none()
        if reference is None:
            raise ApiError(404)
        if reference["project_id"] != project_id:
            raise ApiError(422, code="VALIDATION_FAILED")
        if reference["materialization_status"] != "ready":
            raise ApiError(422, "estimate_not_ready", code="VALIDATION_FAILED")
    if project is not None:
        require_open_project(project)
    doc_id = "DOC-" + uuid4().hex
    canonical = payload.model_dump(mode="json")
    fields = dict(project_id=project_id, target_type="EMAIL", target_id=target_id, target_version=version)
    digest = content_hash(dict(fields, payload=canonical))
    db.execute(m.document_version.insert().values(id=doc_id, content_hash=digest,
               materialization_status="assembling", status="draft", **fields))
    db.execute(m.email_draft.insert().values(document_version_id=doc_id, target_type="EMAIL",
               recipients_json=payload.recipients, subject=payload.subject, body=payload.body,
               related_estimate_document_id=related))
    db.execute(m.document_version.update().where(m.document_version.c.id == doc_id)
               .values(materialization_status="ready"))
    return {"document_version_id": doc_id, "target_type": "EMAIL", "target_id": target_id,
            "target_version": version, "content_hash": digest, "status": "draft"}
