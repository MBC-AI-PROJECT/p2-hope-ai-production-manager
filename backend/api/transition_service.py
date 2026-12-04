"""B29 project transitions with locked evidence checks and append-only audit history."""
from datetime import date

from pydantic import ValidationError
from sqlalchemy import select

from backend.api.core import ApiError
from backend.api import customer_progress, fulfillment_service, invoice_service, plan_service
from backend.api.service import project_dto
from backend.api.write_schemas import RequirementsInput
from backend.api.write_service import REQUIREMENT_KEYS, audit, require_project, requirements
from backend.db import models as m
from backend.finance.estimate import MAX_DB_INT

INITIAL_TRANSITIONS = {
    ("inquiry", "needs_info"): True,
    ("inquiry", "planning"): False,
    ("needs_info", "planning"): False,
}


def missing_requirements(stored):
    if not isinstance(stored, dict):
        raise ApiError(409, "invalid_stored_requirements")
    values = {}
    try:
        for key in REQUIREMENT_KEYS:
            value = stored.get(key)
            if isinstance(value, str) and not value.strip() and key != "budget_krw":
                value = None
            if key in ("shoot_date", "delivery_date") and value is not None:
                if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
                    raise ValueError
            values[key] = value
        return requirements(RequirementsInput.model_validate(values))["missing_fields"]
    except (ValueError, ValidationError):
        raise ApiError(409, "invalid_stored_requirements") from None


def verify_optional_evidence(db, project_id, evidence_id):
    if evidence_id is None:
        return
    source = m.source
    row = db.scalar(select(source.c.id).where(source.c.id == evidence_id,
                    source.c.project_id == project_id, source.c.synthetic.is_(True),
                    source.c.review_status == "synthetic_local").with_for_update(read=True))
    if row is None:
        raise ApiError(422, "invalid_transition_evidence", code="VALIDATION_FAILED")


def transition_project(db, actor, trace, payload, project_id):
    project = require_project(db, project_id, update=True)
    revision = project["revision"]
    if payload.expected_revision != revision:
        raise ApiError(409, code="STALE_VERSION")

    edge = (project["status"], payload.to_status)
    plan_edge = edge == ("planning", "estimating")
    offer_edge = edge in customer_progress.OFFER_TRANSITIONS
    fulfillment_edge = edge in fulfillment_service.FULFILLMENT_EDGES
    settlement_edge = edge in invoice_service.SETTLEMENT_EDGES
    if plan_edge and not (payload.plan_version_id and payload.plan_review_id):
        raise ApiError(409, "production_plan_evidence_unavailable")
    if not (plan_edge or offer_edge or fulfillment_edge or settlement_edge) and edge not in INITIAL_TRANSITIONS:
        raise ApiError(409, code="INVALID_TRANSITION")
    if revision >= MAX_DB_INT:
        raise ApiError(409, "project_revision_limit", code="INVALID_TRANSITION")

    missing = missing_requirements(project["requirements_json"])
    if bool(missing) != INITIAL_TRANSITIONS.get(edge, False):
        reason = "requirements_complete" if not missing else "requirements_incomplete"
        raise ApiError(409, reason, code="INVALID_TRANSITION")
    if not (offer_edge or fulfillment_edge or settlement_edge):
        verify_optional_evidence(db, project_id, payload.evidence_id)
    plan = {}
    if plan_edge:
        from backend.api.estimate_write import pricing_date
        _, binding = plan_service.accepted(db, project, revision, payload.plan_version_id,
                                           payload.plan_review_id, pricing_date())
        plan["plan"] = binding
    elif payload.plan_version_id is not None or payload.plan_review_id is not None:
        raise ApiError(422, "unexpected_plan_transition_reference", code="VALIDATION_FAILED")
    if offer_edge:
        plan["offer"] = customer_progress.gate_project_transition(db, project, edge)
        verify_optional_evidence(db, project_id, payload.evidence_id)
    if fulfillment_edge:
        plan["fulfillment"] = fulfillment_service.gate_project_transition(db, project_id, edge)
        verify_optional_evidence(db, project_id, payload.evidence_id)
    if settlement_edge:
        plan["settlement"] = invoice_service.gate_transition(db, project_id, edge)
        verify_optional_evidence(db, project_id, payload.evidence_id)

    result = project_dto(dict(project, status=payload.to_status, revision=revision + 1))
    db.execute(m.project.update().where(m.project.c.id == project_id)
               .values(status=result.status, revision=result.revision))
    audit(db, actor, trace, "project.transition", project_id, project_id, {
        "from_status": edge[0], "to_status": edge[1], "previous_revision": revision,
        "revision": result.revision, "evidence_id": payload.evidence_id, "reason": payload.reason,
        "missing_fields": missing, **plan,
    })
    return result
