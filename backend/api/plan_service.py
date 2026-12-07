"""Store and revalidate synthetic Production Plan snapshots inside caller transactions."""
from collections import Counter
from datetime import date
from uuid import uuid4

from sqlalchemy import select

from backend.api.core import ApiError
from backend.api import producer_compat as compat
from backend.api.plan_schemas import PlanDetail, PlanEvidence, PlanReceipt, PlanReviewDetail, ReviewReceipt, SourceRef
from backend.api.service import decode_cursor, encode_cursor, require_project as read_project
from backend.api.write_service import audit, require_project
from backend.db import models as m, plan_tables as t
from backend.db.hashing import content_hash
from backend.finance.estimate import MAX_DB_INT

BOUND = ("id", "plan_id", "project_id", "version", "input_project_revision", "requirements_snapshot",
         "email_snapshot", "producer_result", "result_schema_version", "snapshot_id", "rate_snapshot",
         "created_by", "synthetic")
REF = ("ref_id", "claim_path", "kind", "target_id", "email_id", "chunk_id", "source_id",
       "source_hash", "chunk_text_hash")


def invalid(reason):
    return ApiError(422, reason, code="VALIDATION_FAILED")


def emails(db, project_id, *, lock=False):
    e = m.email
    query = select(e).where(e.c.project_id == project_id).order_by(e.c.id)
    rows = db.execute(query.with_for_update(read=True) if lock else query).mappings().all()
    if any(not row["synthetic"] for row in rows):
        raise ApiError(409, "plan_email_scope_unverified")
    fields = ("id", "project_id", "source_message_id", "sender", "received_at", "subject", "body", "synthetic")
    return {row["id"]: content_hash({key: row[key] for key in fields}) for row in rows}


def rates(db, result, effective):
    from backend.api.estimate_write import resolve_rates

    items = [item for option in result.options for item in option.items]
    rows = resolve_rates(db, items, effective)
    return [dict(id=row["id"], version=row["version"], unit=row["unit"], kind=row["kind"],
                 unit_price_krw=row["unit_price_krw"], currency=row["currency"],
                 valid_from=row["valid_from"].isoformat(), valid_until=row["valid_until"].isoformat())
            for _, row in sorted(rows.items())]


def references(db, project_id, requirements, mailbox, refs):
    from backend.api.estimate_write import resolve_evidence

    rag_ids = sorted({r.target_id for r in refs if r.kind == "rag"})
    # Existing estimate resolution requires POL-01. Add it for canonical verification,
    # then retain only the references actually supplied for this plan.
    if rag_ids:
        from backend.rag.policy_documents import load_policies, PolicyError
        try:
            policy = load_policies()["POL-01"].chunk_id
        except PolicyError:
            raise invalid("plan_evidence_unavailable") from None
        found = {r["chunk_id"]: r for r in resolve_evidence(db, project_id, sorted(set(rag_ids) | {policy}))}
    else:
        found = {}
    output = []
    for ref in sorted(refs, key=lambda r: (r.claim_path, r.ref_id)):
        fields: dict[str, str | None] = dict(
            ref_id=ref.ref_id, claim_path=ref.claim_path, kind=ref.kind, target_id=ref.target_id,
            email_id=None, chunk_id=None, source_id=None, chunk_text_hash=None)
        if ref.kind == "project":
            if ref.target_id != project_id:
                raise invalid("invalid_plan_project_reference")
            fields["source_hash"] = content_hash({"project_id": project_id, "requirements": requirements})
        elif ref.kind == "email":
            if ref.target_id not in mailbox:
                raise invalid("invalid_plan_email_reference")
            fields.update(email_id=ref.target_id, source_hash=mailbox[ref.target_id])
        else:
            row = found[ref.target_id]
            fields.update(chunk_id=ref.target_id, source_id=row["source_id"],
                          source_hash=row["source_hash"], chunk_text_hash=row["text_hash"])
        output.append(fields)
    return output


def verify_producer_ref(db, project_id, requirements, ref, mailbox):
    if ref.kind == "human_decision" or ref.project_id not in (None, project_id):
        return False
    if ref.kind in ("project", "email"):
        if ref.scope != "project" or ref.project_id != project_id or ref.origin != "backend_read":
            return False
        expected = (content_hash({"project_id": project_id, "requirements": requirements})
                    if ref.kind == "project" and ref.source_id == project_id else
                    mailbox.get(ref.source_id) if ref.kind == "email" else None)
        return expected is not None and ref.source_hash == expected and ref.chunk_id is None
    if not ref.chunk_id or ref.scope != "shared":
        return False
    try:
        row = references(db, project_id, requirements, mailbox, [
            SourceRef(ref_id=ref.ref_id, kind="rag", target_id=ref.chunk_id, claim_path="/options/0/items/0")
        ])[0]
    except ApiError as exc:
        if exc.status != 422:
            raise
        return False
    return (ref.source_id, ref.source_hash, ref.chunk_hash) == (
        row["source_id"], row["source_hash"], row["chunk_text_hash"])


def digest(row, refs):
    return content_hash({"plan": {key: row[key] for key in BOUND},
                         "references": [{key: ref[key] for key in REF} for ref in refs]})


def latest(db, project_id):
    return db.execute(select(t.version).where(t.version.c.project_id == project_id)
                      .order_by(t.version.c.version.desc()).limit(1)).mappings().one_or_none()


def load_version(db, version_id):
    row = db.execute(select(t.version).where(t.version.c.id == version_id)).mappings().one_or_none()
    if row is None:
        raise ApiError(404)
    return row


def stored_refs(db, version_id):
    return db.execute(select(t.evidence).where(t.evidence.c.plan_version_id == version_id)
                      .order_by(t.evidence.c.claim_path.collate("C"), t.evidence.c.ref_id.collate("C"))).mappings().all()


def ref_input(row):
    return SourceRef.model_validate({key: row[key] for key in SourceRef.model_fields})


def receipt(row):
    return PlanReceipt(plan_id=row["plan_id"], plan_version_id=row["id"], version=row["version"],
                       content_hash=row["content_hash"])


def review_receipt(row):
    return ReviewReceipt(review_id=row["id"], plan_version_id=row["plan_version_id"],
                         selected_option_id=row["selected_option_id"], decision=row["decision"])


def save(db, actor, trace, payload, project_id):
    from backend.api.estimate_write import pricing_date

    project = require_project(db, project_id, update=True)
    if project["revision"] != payload.expected_project_revision:
        raise ApiError(409, code="STALE_VERSION")
    if project["status"] != "planning":
        raise ApiError(409, "plan_project_not_editable", code="INVALID_TRANSITION")
    previous = latest(db, project_id)
    current = previous["version"] if previous else 0
    if payload.expected_plan_version != current or current == MAX_DB_INT:
        raise ApiError(409, "stale_plan", code="STALE_VERSION")
    result = payload.producer_result
    requirements = project["requirements_json"]
    mailbox = emails(db, project_id, lock=True)
    if (len(set(payload.source_email_ids)) != len(payload.source_email_ids)
            or not set(payload.source_email_ids) <= mailbox.keys()):
        raise invalid("invalid_plan_email_reference")
    snapshot = {"all": mailbox, "selected": sorted(payload.source_email_ids)}
    if isinstance(result, compat.ProducerOutput):
        if (result.project_id, result.project_revision, result.snapshot_id) != (
                project_id, project["revision"], payload.snapshot_id):
            raise invalid("producer_snapshot_identity_mismatch")
        if payload.source_refs:
            raise invalid("producer_registry_required_for_source_mapping")
        snapshot["source_registry"] = [ref.model_dump(mode="json") for ref in payload.source_registry]
        snapshot["producer_diagnostics"] = compat.diagnostics(
            result, payload.source_registry, mailbox,
            lambda ref, known: verify_producer_ref(db, project_id, requirements, ref, known),
            lambda ref: compat.rate_matches(db, ref, pricing_date()))
        evidence = []
        rate_snapshot = []
        schema_version = result.result_version
    else:
        if payload.source_registry or len({o.option_id for o in result.options}) != len(result.options):
            raise invalid("invalid_candidate_options_or_registry")
        allowed_paths = {f"/options/{i}/items/{j}" for i, option in enumerate(result.options)
                         for j in range(len(option.items))}
        refs = payload.source_refs
        if (Counter(result.source_refs) != Counter(r.ref_id for r in refs)
                or len({r.ref_id for r in refs}) != len(refs)
                or {r.claim_path for r in refs} != allowed_paths):
            raise invalid("invalid_plan_claim_paths")
        if any(r.kind == "email" and r.target_id not in payload.source_email_ids for r in refs):
            raise invalid("invalid_plan_email_reference")
        evidence = references(db, project_id, requirements, mailbox, refs)
        rate_snapshot = rates(db, result, pricing_date())
        schema_version = result.schema_version
    plan_id = previous["plan_id"] if previous else "PLAN-" + uuid4().hex
    version_id = "PLANV-" + uuid4().hex
    row = dict(id=version_id, plan_id=plan_id, project_id=project_id, version=current + 1,
               input_project_revision=project["revision"], requirements_snapshot=requirements,
               email_snapshot=snapshot, producer_result=result.model_dump(mode="json"),
               result_schema_version=schema_version, snapshot_id=payload.snapshot_id,
               rate_snapshot=rate_snapshot, created_by=actor, synthetic=True)
    row["content_hash"] = digest(row, evidence)
    if previous is None:
        db.execute(t.plan.insert().values(id=plan_id, project_id=project_id))
    db.execute(t.version.insert().values(**row))
    if evidence:
        db.execute(t.evidence.insert(), [dict(ref, id="PLANREF-" + uuid4().hex, project_id=project_id,
                                            plan_version_id=version_id) for ref in evidence])
    audit(db, actor, trace, "production_plan.save", version_id, project_id, {"content_hash": row["content_hash"]})
    return receipt(row)


def input_current(db, project, row, revision, *, lock=False):
    return (row["input_project_revision"] == revision
            and row["requirements_snapshot"] == project["requirements_json"]
            and row["email_snapshot"]["all"] == emails(db, row["project_id"], lock=lock))


def eligible(db, project, row, revision, option_id, effective):
    from backend.api.plan_schemas import ProducerResult
    from backend.api.transition_service import missing_requirements

    newest = latest(db, project["project_id"])
    if (newest is None or row["id"] != newest["id"]
            or row["project_id"] != project["project_id"]
            or not input_current(db, project, row, revision, lock=True)):
        raise ApiError(409, "stale_plan", code="STALE_VERSION")
    refs = stored_refs(db, row["id"])
    if digest(row, refs) != row["content_hash"]:
        raise ApiError(409, "plan_hash_mismatch")
    if row["result_schema_version"] == "0.1":
        raise ApiError(409, "producer_preview_review_required")
    if not refs or references(db, row["project_id"], row["requirements_snapshot"],
                              row["email_snapshot"]["all"], [ref_input(r) for r in refs]) != [
                                  {key: ref[key] for key in REF} for ref in refs]:
        raise ApiError(409, "plan_evidence_changed")
    result = ProducerResult.model_validate(row["producer_result"])
    option = next((o for o in result.options if o.option_id == option_id), None)
    if (option is None or result.decision != "GO" or result.blockers
            or missing_requirements(project["requirements_json"])
            or option.producer_fee != "not_required" or option.contingency != "not_required"
            or not date(2026, 12, 1) <= effective <= date(2026, 12, 31)):
        raise ApiError(409, "plan_option_not_eligible")
    if rates(db, result, effective) != row["rate_snapshot"]:
        raise ApiError(409, "plan_rates_changed")
    return option


def review_plan(db, actor, trace, payload, version_id):
    from backend.api.estimate_write import pricing_date

    row = load_version(db, version_id)
    project = require_project(db, row["project_id"], update=True)
    if project["status"] != "planning":
        raise ApiError(409, "plan_project_not_editable", code="INVALID_TRANSITION")
    if payload.expected_project_revision != project["revision"] or payload.content_hash != row["content_hash"]:
        raise ApiError(409, "stale_plan", code="STALE_VERSION")
    newest = latest(db, row["project_id"])
    if newest is None or newest["id"] != version_id or not input_current(db, project, row, project["revision"], lock=True):
        raise ApiError(409, "stale_plan", code="STALE_VERSION")
    if payload.decision == "accepted":
        eligible(db, project, row, project["revision"], payload.selected_option_id, pricing_date())
    elif payload.selected_option_id is not None:
        raise invalid("rejected_plan_option_must_be_null")
    if payload.decision == "accepted" and (payload.cost_exclusions is None or
            not payload.cost_exclusions.contingency.strip() or not payload.cost_exclusions.producer_fee.strip()):
        raise invalid("explicit_cost_exclusions_required")
    review_id = "PLANREV-" + uuid4().hex
    review = dict(id=review_id, plan_version_id=version_id, project_id=row["project_id"],
                  content_hash=row["content_hash"], selected_option_id=payload.selected_option_id,
                  decision=payload.decision, reviewed_by=actor, reason=payload.reason,
                  review_context={"project_revision": project["revision"], "synthetic": True,
                                  "cost_exclusions": payload.cost_exclusions.model_dump()
                                  if payload.cost_exclusions else None})
    db.execute(t.review.insert().values(**review))
    audit(db, actor, trace, "production_plan.review", review_id, row["project_id"],
          {"plan_version_id": version_id, "decision": payload.decision, "content_hash": row["content_hash"]})
    return review_receipt(review)


def accepted(db, project, revision, version_id, review_id, effective):
    row = load_version(db, version_id)
    binding = db.execute(select(t.review).where(t.review.c.id == review_id, t.review.c.plan_version_id == version_id,
        t.review.c.project_id == project["project_id"], t.review.c.decision == "accepted",
        t.review.c.content_hash == row["content_hash"])).mappings().one_or_none()
    if binding is None:
        raise ApiError(409, "plan_not_reviewed")
    exclusions = binding["review_context"].get("cost_exclusions")
    if not isinstance(exclusions, dict) or not all(
        isinstance(exclusions.get(key), str) and exclusions[key].strip()
        for key in ("contingency", "producer_fee")
    ):
        raise ApiError(409, "explicit_cost_exclusions_required")
    option = eligible(db, project, row, revision, binding["selected_option_id"], effective)
    return option, dict(plan_version_id=version_id, review_id=review_id, option_id=option.option_id,
                        plan_hash=row["content_hash"])


def estimate_binding(db, project, payload, effective, previous):
    pid = project["project_id"]
    log = m.audit_log
    revision = project["revision"]
    transition = db.execute(select(log.c.details).where(log.c.project_id == pid,
        log.c.action == "project.transition", log.c.details["to_status"].as_string() == "estimating",
        log.c.details["revision"].as_integer() == revision)).scalars().all()
    if len(transition) != 1 or not transition[0].get("plan"):
        raise ApiError(409, "plan_transition_required")
    recorded = transition[0]["plan"]
    option, binding = accepted(db, project, revision - 1, recorded["plan_version_id"], recorded["review_id"], effective)
    if recorded != binding:
        raise ApiError(409, "plan_transition_mismatch")
    keys = ("rate_id", "rate_version", "quantity", "days")
    def items(rows):
        return Counter(tuple(getattr(row, key) for key in keys) for row in rows)
    if items(option.items) != items(payload.items):
        raise invalid("estimate_plan_items_mismatch")
    if previous is not None:
        old = db.execute(select(t.estimate_link).where(
            t.estimate_link.c.estimate_document_version_id == previous)).mappings().one_or_none()
        if old is None or any(old[key] != value for key, value in binding.items()):
            raise ApiError(409, "estimate_previous_plan_mismatch")
    return binding


def list_versions(db, project_id, limit, cursor):
    read_project(db, project_id)
    scope = ["production-plans", project_id]
    last = decode_cursor(scope, cursor)
    query = select(t.version).where(t.version.c.project_id == project_id)
    if last:
        anchor = load_version(db, last)
        if anchor["project_id"] != project_id:
            raise ApiError(422, "invalid_cursor")
        query = query.where(t.version.c.version < anchor["version"])
    rows = db.execute(query.order_by(t.version.c.version.desc()).limit(limit + 1)).mappings().all()
    return {"items": [receipt(row) for row in rows[:limit]],
            "next_cursor": encode_cursor(scope, rows[limit - 1]["id"]) if len(rows) > limit else None}


def detail(db, version_id):
    row = load_version(db, version_id)
    project = read_project(db, row["project_id"])
    refs = stored_refs(db, version_id)
    if digest(row, refs) != row["content_hash"]:
        raise ApiError(409, "plan_hash_mismatch")
    review = db.execute(select(t.review).where(t.review.c.plan_version_id == version_id)).mappings().one_or_none()
    return PlanDetail(**receipt(row).model_dump(), project_id=row["project_id"], synthetic=True,
                      input_project_revision=row["input_project_revision"], snapshot_id=row["snapshot_id"],
                      producer_result=row["producer_result"], source_refs=[
                          PlanEvidence.model_validate({key: ref[key] for key in PlanEvidence.model_fields})
                          for ref in refs],
                      review=PlanReviewDetail(**review_receipt(review).model_dump(),
                          reason=review["reason"], reviewed_by=review["reviewed_by"],
                          reviewed_at=review["created_at"]) if review is not None else None,
                      input_current=input_current(db, project, row, project["revision"]),
                      producer_diagnostics=row["email_snapshot"].get("producer_diagnostics"),
                      source_registry=row["email_snapshot"].get("source_registry"))


def verify_estimate_link(db, document):
    """Check the immutable binding of plan-backed estimates without repricing history."""
    from backend.finance.estimate_integrity import EstimateIntegrityError

    scope = document["scope"]
    if "production_plan" not in scope:
        return
    link = db.execute(select(t.estimate_link).where(t.estimate_link.c.estimate_document_version_id ==
        document["document_version_id"])).mappings().one_or_none()
    keys = ("plan_version_id", "review_id", "option_id", "plan_hash")
    if link is None or scope["production_plan"] != {key: link[key] for key in keys}:
        raise EstimateIntegrityError("estimate_plan_link_mismatch")
    row = load_version(db, link["plan_version_id"])
    if digest(row, stored_refs(db, row["id"])) != link["plan_hash"]:
        raise EstimateIntegrityError("estimate_plan_hash_mismatch")
