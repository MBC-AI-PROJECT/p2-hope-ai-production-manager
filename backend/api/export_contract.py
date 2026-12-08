"""Export current OpenAPI and schema-checked expected STEP 04-6 examples."""
import argparse
import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Literal, TypedDict

from backend.api import history_schemas as h
from backend.api.core import ERRORS
from backend.api import schemas as read, write_schemas as write
from backend.db.hashing import content_hash
from backend.main import create_app


class DraftIdentity(TypedDict):
    target_type: Literal["EMAIL"]
    target_id: str
    target_version: Literal[1]


class BalanceFields(TypedDict):
    confirmed_deposit_krw: int
    confirmed_paid_krw: int
    remaining_balance_krw: int


class DocumentCommon(TypedDict):
    project_id: str
    target_version: int
    content_hash: str
    status: h.DocumentStatus
    materialization_status: Literal["ready"]
    created_at: datetime


class DocumentBinding(TypedDict):
    expected_target_version: int
    content_hash: str


def examples():
    project = write.CreateProject(title="Synthetic example", client_id="CLI-001", requirements=write.RequirementsInput())
    email = write.CreateEmail(source_message_id="SYNTH-EXAMPLE", subject="Synthetic inquiry",
                              body="Synthetic question", client_id="CLI-001", sender="example@example.invalid")
    requirements = write.UpdateRequirements(expected_revision=1, requirements=write.RequirementsInput(budget_krw=None),
                                           source_email_id="EML-001")
    draft = write.CreateDraft(project_id="PRJ-001", recipients=["example@example.invalid"],
                              subject="Synthetic draft", body="Draft for review")
    draft_identity = DraftIdentity(target_type="EMAIL", target_id="DRAFT-EXAMPLE", target_version=1)
    rows = (
        ("B02", 201, project, write.ProjectCreated(project_id="PRJ-EXAMPLE", status="inquiry", revision=1)),
        ("B05", 201, email, write.EmailCreated(email_id="EML-EXAMPLE", project_id="PRJ-EXAMPLE")),
        ("B07", 200, requirements, read.Project(
            project_id="PRJ-001", client_id="CLI-001", project_family_id="DEV-FAM-001",
            title="Synthetic project", status="inquiry", revision=2, synthetic=True,
            requirements=read.Requirements(
                video_type=None, budget_krw=None, shoot_date=None, location_label=None,
                delivery_date=None, deliverable_spec=None,
                missing_fields=[key for key in read.Requirements.model_fields if key != "missing_fields"]))),
        ("B08", 201, draft, write.DraftCreated(document_version_id="DOC-EXAMPLE", **draft_identity,
            content_hash=content_hash(dict(draft_identity, project_id=draft.project_id,
                                           payload=draft.model_dump(mode="json"))), status="draft")),
    )
    return {operation: {"status": status, "request": request.model_dump(mode="json", exclude_unset=True),
                        "response": read.Success(data=response, meta=read.Meta(
                            request_id="req_example")).model_dump(mode="json")}
            for operation, status, request, response in rows}


def history_examples():
    timestamp = datetime(2026, 12, 2, tzinfo=UTC)
    digest = content_hash({"example": True})
    meta = read.Meta(request_id="req_example")
    common = DocumentCommon(project_id="PRJ-EXAMPLE", target_version=1, content_hash=digest,
                  status="draft", materialization_status="ready", created_at=timestamp)
    draft = h.EmailDraft(**common, document_version_id="DOC-EMAIL-EXAMPLE",
        target_id="EMAIL-EXAMPLE", target_type="EMAIL", recipients=["example@example.invalid"],
        subject="Synthetic example", body="Synthetic draft", related_estimate_document_id=None,
        approval_status=None, approval_history=[])
    estimate = h.Estimate(**common, document_version_id="DOC-EST-EXAMPLE",
        target_id="EST-EXAMPLE", target_type="ESTIMATE", currency="KRW", subtotal_krw=1600000,
        fee_krw=160000, taxable_krw=1760000, tax_krw=176000, total_krw=1936000)
    details = h.EstimateDetail(**estimate.model_dump(), pricing_date=date(2026, 12, 1),
        fee_bps=1000, tax_bps=1000, scope={}, evidence_refs=[], items=[
            h.EstimateItem(item_id="ITEM-CAMERA", rate_id="RATE-E-01", rate_version=1, quantity=2,
                           days=1, unit_price_krw=200000, amount_krw=400000),
            h.EstimateItem(item_id="ITEM-CREW", rate_id="RATE-P-03", rate_version=1, quantity=2,
                           days=1, unit_price_krw=600000, amount_krw=1200000)])
    approval = h.Approval(approval_id="APP-EXAMPLE", project_id=common["project_id"],
        document_version_id=estimate.document_version_id, target_type=estimate.target_type,
        target_id=estimate.target_id, target_version=1, content_hash=digest, validation_id="VAL-EXAMPLE",
        approval_status="pending", requested_by="fixture", approved_by=None, approved_at=None,
        decided_by=None, decided_at=None, comment=None, created_at=timestamp)
    invoice = h.Invoice(**common, document_version_id="DOC-INV-EXAMPLE", target_id="INV-EXAMPLE",
        target_type="INVOICE", contract_id="CONTRACT-EXAMPLE", kind="final", currency="KRW",
        contract_total_krw=1936000, credited_paid_snapshot_krw=500000, amount_due_krw=1436000,
        payment_snapshot_hash=digest)
    balance = read.Contract(contract_id=invoice.contract_id, status="active", currency="KRW",
                            total_krw=1936000, confirmed_paid_krw=900000, outstanding_krw=1036000)
    rows = (
        ("B09", "/email-drafts/DOC-EMAIL-EXAMPLE", draft),
        ("B16", "/projects/PRJ-EXAMPLE/estimates", read.Page[h.Estimate](items=[estimate], next_cursor=None)),
        ("B17", "/estimates/DOC-EST-EXAMPLE", details),
        ("B21", "/approvals?target_type=ESTIMATE", read.Page[h.Approval](items=[approval], next_cursor=None)),
        ("B31", "/invoices?contract_id=CONTRACT-EXAMPLE", read.Page[h.Invoice](items=[invoice], next_cursor=None)),
        ("B32", "/invoices/DOC-INV-EXAMPLE", h.InvoiceDetail(**invoice.model_dump(), current_contract=balance)),
    )
    examples = {operation: {"method": "GET", "path": "/api/v1" + path, "status": 200,
                            "response": read.Success(data=data, meta=meta).model_dump(mode="json")}
                for operation, path, data in rows}
    errors = {}
    for status in (401, 404, 409, 422, 503):
        code, message = ERRORS[status]
        errors[str(status)] = read.Failure(error=read.ErrorDetail(code=code, message=message, details={}),
                                           request_id=meta.request_id).model_dump(mode="json")
    return {"evidence": "EXPECTED", "examples": examples, "errors": errors}


def estimate_examples():
    from backend.api import estimate_schemas as schema
    from backend.api.core import WRITE_ERRORS
    from backend.api.estimate_write import DEMO_POLICY
    from backend.rag.policy_documents import load_policies
    from backend.finance.estimate import EstimateLine, RateSnapshot, calculate_estimate

    rows = [schema.EstimateItemInput(rate_id=key, rate_version=1, quantity=2, days=1)
            for key in ("RATE-P-03", "RATE-E-01")]
    request = schema.CreateEstimate(items=rows, fee_bps=1000, tax_bps=1000,
                                    evidence_ids=[load_policies()["POL-01"].chunk_id])
    revision = schema.ReviseEstimate(**request.model_dump(), expected_target_version=1,
                                     change_reason="Synthetic example revision")
    result = calculate_estimate([EstimateLine(RateSnapshot(key, 1, price), 2, 1)
                                 for key, price in (("RATE-P-03", 600000), ("RATE-E-01", 200000))],
                                fee_bps=1000, tax_bps=1000, policy=DEMO_POLICY)
    meta = read.Meta(request_id="req_example")
    results = {}
    for operation, path, version, body in (
        ("B14", "/projects/PRJ-003/estimates", 1, request),
        ("B15", "/estimates/DOC-EST-EXAMPLE-1/versions", 2, revision),
    ):
        data = schema.EstimateCreated(document_version_id=f"DOC-EST-EXAMPLE-{version}",
                    project_id="PRJ-003", target_id="EST-EXAMPLE", target_version=version,
                    target_type="ESTIMATE", status="draft", materialization_status="ready",
                    pricing_date=date(2026, 12, 2), content_hash=content_hash({"example_version": version}),
                    currency="KRW", fee_bps=result.fee_bps, tax_bps=result.tax_bps,
                    subtotal_krw=result.subtotal_krw, fee_krw=result.fee_krw,
                    taxable_krw=result.taxable_krw, tax_krw=result.tax_krw, total_krw=result.total_krw)
        results[operation] = {"method": "POST", "path": "/api/v1" + path, "status": 201,
            "request": body.model_dump(mode="json"),
            "response": read.Success(data=data, meta=meta).model_dump(mode="json")}
    errors = {code: {"status": status, "response": read.Failure(request_id=meta.request_id,
        error=read.ErrorDetail(code=code, message=WRITE_ERRORS[code], details={})
    ).model_dump(mode="json")} for code, status in (
        ("INVALID_INPUT", 422), ("VALIDATION_FAILED", 422), ("STALE_VERSION", 409),
        ("INVALID_TRANSITION", 409), ("IDEMPOTENCY_CONFLICT", 409))}
    return {"evidence": "EXPECTED", "examples": results, "errors": errors}


def rag_examples():
    from backend.api.rag_search import Match, SearchRequest, SearchResponse
    from backend.rag.policy_documents import load_policies

    policy = load_policies()["POL-01"]
    request = SearchRequest(query="견적 수수료와 세금은 각각 얼마인가요?", top_k=1)
    meta = read.Meta(request_id="req_example")
    hit = Match(chunk_id=policy.chunk_id, source_id=policy.source_id, text=policy.text,
                uri=policy.uri, score=0.55)
    success = read.Success(data=SearchResponse(matches=[hit], needs_review=False), meta=meta)
    no_match = read.Success(data=SearchResponse(matches=[], needs_review=True), meta=meta)
    errors = {}
    for status in (401, 403, 404, 409, 422, 503):
        code, message = ERRORS[status]
        if status == 422:
            from backend.api.core import WRITE_ERRORS
            code, message = "INVALID_INPUT", WRITE_ERRORS["INVALID_INPUT"]
        failure = read.Failure(error=read.ErrorDetail(code=code, message=message, details={}),
                               request_id=meta.request_id)
        errors[str(status)] = failure.model_dump(mode="json")
    return {"evidence": "EXPECTED", "method": "POST", "path": "/api/v1/rag/search",
            "examples": {"relevant": {"request": request.model_dump(mode="json"),
                                      "response": success.model_dump(mode="json")},
                         "no_match": {"request": SearchRequest(query="달의 반지름").model_dump(mode="json"),
                                      "response": no_match.model_dump(mode="json")}},
            "errors": errors}


def transition_examples():
    from backend.api.core import WRITE_ERRORS
    from backend.api.write_schemas import ProjectTransition

    payload = ProjectTransition(expected_revision=1, to_status="planning", reason="Synthetic intake complete")
    fields = read.Requirements(video_type="Synthetic video", budget_krw=50000, shoot_date=date(2026, 12, 2),
        location_label="Synthetic site", delivery_date=date(2026, 12, 5),
        deliverable_spec="One synthetic video", missing_fields=[])
    data = read.Project(project_id="PRJ-EXAMPLE", client_id="CLI-EXAMPLE", project_family_id="FAM-EXAMPLE",
                        title="Synthetic project", status="planning", revision=2,
                        requirements=fields, synthetic=True)
    meta = read.Meta(request_id="req_example")
    errors = {}
    for status, code, reason in (
        (401, "UNAUTHENTICATED", None), (403, "FORBIDDEN", None), (404, "NOT_FOUND", None),
        (409, "STALE_VERSION", None), (409, "IDEMPOTENCY_CONFLICT", None),
        (409, "INVALID_TRANSITION", "requirements_incomplete"),
        (409, "REVIEW_REQUIRED", "production_plan_evidence_unavailable"),
        (422, "INVALID_INPUT", None), (422, "VALIDATION_FAILED", "invalid_transition_evidence"),
    ):
        message = WRITE_ERRORS.get(code, ERRORS[status][1])
        error = read.ErrorDetail(code=code, message=message, details={"reason": reason} if reason else {})
        errors[code] = {"status": status, "response": read.Failure(error=error,
                        request_id=meta.request_id).model_dump(mode="json")}
    return {"evidence": "EXPECTED", "operation": "B29", "method": "POST",
            "path": "/api/v1/projects/PRJ-EXAMPLE/transitions", "status": 200,
            "request": payload.model_dump(mode="json", exclude_none=True),
            "response": read.Success(data=data, meta=meta).model_dump(mode="json"), "errors": errors}


def approval_examples():
    from backend.api import approval_schemas as schema
    from backend.api.core import WRITE_ERRORS

    digest = content_hash({"synthetic_example": "DOC-EXAMPLE"})
    meta = read.Meta(request_id="req_example")
    timestamp = datetime(2026, 12, 2, tzinfo=UTC)
    binding = DocumentBinding(expected_target_version=1, content_hash=digest)
    rows = (
        ("B18", "/documents/DOC-EXAMPLE/validations", 200, schema.ValidateDocument(**binding),
         schema.ValidationResult(validation_id="VAL-EXAMPLE", result="passed", errors=[])),
        ("B19", "/approvals", 201,
         schema.RequestApproval(document_version_id="DOC-EXAMPLE", validation_id="VAL-EXAMPLE"),
         schema.ApprovalRequested(approval_id="APR-EXAMPLE", approval_status="pending")),
        ("B20", "/approvals/APR-EXAMPLE/decision", 200,
         schema.DecideApproval(**binding, decision="approved", comment="Synthetic review"),
         h.Approval(approval_id="APR-EXAMPLE", project_id="PRJ-EXAMPLE", document_version_id="DOC-EXAMPLE",
                    target_type="EMAIL", target_id="EMAIL-EXAMPLE", target_version=1, content_hash=digest,
                    validation_id="VAL-EXAMPLE", approval_status="approved", requested_by="example-operator",
                    approved_by="example-approver", approved_at=timestamp,
                    decided_by="example-approver", decided_at=timestamp, comment="Synthetic review", created_at=timestamp)),
    )
    result = {}
    for operation, path, status, request, response in rows:
        result[operation] = {"method": "POST", "path": "/api/v1" + path, "status": status,
                             "request": request.model_dump(mode="json"),
                             "response": read.Success(data=response, meta=meta).model_dump(mode="json")}
    failed = schema.ValidationResult(validation_id="VAL-FAILED-EXAMPLE", result="failed",
                                    errors=[schema.ValidationIssue(code="estimate_snapshot_missing")])
    result["B18_FAILED"] = dict(result["B18"], response=read.Success(data=failed, meta=meta).model_dump(mode="json"))
    errors = {}
    for code, status in (("UNAUTHENTICATED", 401), ("FORBIDDEN", 403), ("NOT_FOUND", 404),
                         ("STALE_VERSION", 409), ("DUPLICATE_RESOURCE", 409),
                         ("INVALID_TRANSITION", 409), ("VALIDATION_FAILED", 422), ("SERVICE_UNAVAILABLE", 503)):
        error = read.ErrorDetail(code=code, message=WRITE_ERRORS.get(code, ERRORS[status][1]), details={})
        errors[code] = {"status": status, "response": read.Failure(error=error, request_id=meta.request_id).model_dump(mode="json")}
    return {"evidence": "EXPECTED", "examples": result, "errors": errors}


def production_plan_examples():
    from backend.api import plan_schemas as plans
    from backend.api.core import WRITE_ERRORS

    items = [dict(rate_id="RATE-P-03", rate_version=1, quantity=2, days=1),
             dict(rate_id="RATE-E-01", rate_version=1, quantity=2, days=1)]
    refs = [dict(ref_id=f"REF-{i}-{j}", claim_path=f"/options/{i}/items/{j}", kind="project",
                 target_id="PRJ-003") for i in range(2) for j in range(2)]
    draft = plans.SavePlan.model_validate(dict(
        expected_project_revision=1, expected_plan_version=0, snapshot_id="SYNTH-SNAPSHOT",
        source_refs=refs, source_email_ids=[],
        producer_result=dict(schema_version="p0-synthetic-candidate", decision="GO",
            can_submit_estimate=False, blockers=[], source_refs=[ref["ref_id"] for ref in refs],
            options=[dict(option_id=option, items=lines, producer_fee="not_required", contingency="not_required")
                     for option, lines in (("A", items), ("B", [dict(items[0], quantity=1), items[1]]))])))
    meta = read.Meta(request_id="req_example")
    saved = plans.PlanReceipt(plan_id="PLAN-EXAMPLE", plan_version_id="PLANV-EXAMPLE", version=1,
                              content_hash=content_hash({"fixture": "production-plan"}))
    review = plans.ReviewPlan(expected_project_revision=1, content_hash=saved.content_hash,
                              selected_option_id="A", decision="accepted", reason="Synthetic review",
                              cost_exclusions=plans.CostExclusions(contingency="Fixed synthetic scope",
                                  producer_fee="No separate synthetic Producer service"))
    decided = plans.ReviewReceipt(review_id="PLANREV-EXAMPLE", plan_version_id=saved.plan_version_id,
                                  selected_option_id="A", decision="accepted")
    detail = plans.PlanDetail(**saved.model_dump(), project_id="PRJ-003", synthetic=True,
        input_project_revision=1, snapshot_id=draft.snapshot_id, producer_result=draft.producer_result,
        source_refs=[plans.PlanEvidence(**ref.model_dump(), source_id=None,
            source_hash=content_hash({"fixture": ref.target_id}), chunk_text_hash=None) for ref in draft.source_refs],
        review=plans.PlanReviewDetail(**decided.model_dump(), reason=review.reason, reviewed_by="SYNTH-APPROVER",
                                      reviewed_at=datetime(2026, 12, 3, tzinfo=UTC)), input_current=True)
    return {"evidence": "EXPECTED", "synthetic": True,
            "save": {"request": draft.model_dump(mode="json"),
                     "response": read.Success(data=saved, meta=meta).model_dump(mode="json")},
            "review": {"request": review.model_dump(mode="json"),
                       "response": read.Success(data=decided, meta=meta).model_dump(mode="json")},
            "detail": read.Success(data=detail, meta=meta).model_dump(mode="json"),
            "transition_request": write.ProjectTransition(expected_revision=1, to_status="estimating",
                reason="Synthetic review verified", plan_version_id=saved.plan_version_id,
                plan_review_id=decided.review_id).model_dump(mode="json", exclude_none=True),
            "errors": {code: read.Failure(error=read.ErrorDetail(code=code, message=message,
                        details={"reason": reason}), request_id=meta.request_id).model_dump(mode="json")
                       for code, message, reason in (("STALE_VERSION", WRITE_ERRORS["STALE_VERSION"], "stale_plan"),
                           ("REVIEW_REQUIRED", ERRORS[409][1], "plan_not_reviewed"))}}


def email_workflow_examples():
    from backend.api.core import WRITE_ERRORS
    from backend.api.email_schemas import (EmailSendSimulated, EmailVersionCreated, ReviseEmailDraft,
                                           SimulateEmailSend)

    revise = ReviseEmailDraft(expected_target_version=1, recipients=["client@example.invalid"],
                             subject="Synthetic revision", body="Updated synthetic draft.")
    target_id = "DRAFT-EXAMPLE"
    identity = dict(project_id="PRJ-001", target_type="EMAIL", target_id=target_id, target_version=2)
    payload = revise.model_dump(mode="json", exclude={"expected_target_version"})
    digest = content_hash(dict(identity, payload=dict(payload, project_id=identity["project_id"])))
    version = EmailVersionCreated(document_version_id="DOC-EMAIL-EXAMPLE-2", target_type="EMAIL",
                                  target_id=target_id, target_version=2,
                                  content_hash=digest, status="draft")
    simulate = SimulateEmailSend(approval_id="APR-EMAIL-EXAMPLE-2", expected_target_version=2,
                                 content_hash=digest)
    receipt = EmailSendSimulated(send_record_id="SEND-EXAMPLE", mode="demo", status="simulated_sent")
    meta = read.Meta(request_id="req_example")
    examples = {op: {"method": "POST", "path": "/api/v1/email-drafts/" + path, "status": 201,
                     "request": request.model_dump(mode="json"),
                     "response": read.Success(data=data, meta=meta).model_dump(mode="json")}
                for op, path, request, data in (
                    ("B10", "DOC-EMAIL-EXAMPLE-1/versions", revise, version),
                    ("B11", "DOC-EMAIL-EXAMPLE-2/simulate-send", simulate, receipt))}
    errors = {}
    for status, code, reason in (
        (401, "UNAUTHENTICATED", None), (403, "FORBIDDEN", None), (404, "NOT_FOUND", None),
        (409, "STALE_VERSION", None), (409, "APPROVAL_REQUIRED", None),
        (409, "IDEMPOTENCY_CONFLICT", None), (422, "INVALID_INPUT", None),
        (422, "VALIDATION_FAILED", "related_estimate_unavailable"),
    ):
        error = read.ErrorDetail(code=code, message=WRITE_ERRORS.get(code, ERRORS[status][1]),
                                 details={"reason": reason} if reason else {})
        errors[code] = {"status": status, "response": read.Failure(
            error=error, request_id=meta.request_id).model_dump(mode="json")}
    return {"evidence": "EXPECTED", "contract_status": "candidate", "examples": examples, "errors": errors}


def customer_workflow_examples():
    from backend.api.core import WRITE_ERRORS
    from backend.api.customer_schemas import (ClientAcceptanceConfirmed, ConfirmClientAcceptance,
        CustomerResponseRecorded, PaymentTerms, RecordCustomerResponse)

    estimate = "DOC-EST-EXAMPLE"
    response = CustomerResponseRecorded(response_id="RESP-EXAMPLE", response_type="explicit_acceptance")
    record = RecordCustomerResponse(estimate_document_id=estimate, email_id="EML-EXAMPLE",
        response_type=response.response_type, evidence_id="SRC-CORRESPONDENCE-EXAMPLE", unresolved_conditions=[])
    terms = PaymentTerms(currency="KRW", deposit_due_krw=500000, deposit_required_before_start=True,
                         final_trigger="delivery_accepted")
    confirm = ConfirmClientAcceptance(customer_response_id=response.response_id, estimate_document_id=estimate,
        internal_approval_id="APR-EST-EXAMPLE", content_hash=content_hash({"fixture": "estimate"}),
        expected_project_revision=6, payment_terms=terms)
    contract = ClientAcceptanceConfirmed(contract_id="CONTRACT-EXAMPLE", project_status="confirmed",
        currency="KRW", total_krw=1936000, deposit_due_krw=terms.deposit_due_krw, confirmed_deposit_krw=0,
        confirmed_paid_krw=0, remaining_balance_krw=1936000)
    meta = read.Meta(request_id="req_example")
    examples = {code: {"method": "POST", "path": "/api/v1/projects/PRJ-003/" + path, "status": 201,
                "request": body.model_dump(mode="json"),
                "response": read.Success(data=data, meta=meta).model_dump(mode="json")}
                for code, path, body, data in (
                    ("B22", "customer-responses", record, response),
                    ("B23", "client-acceptances", confirm, contract))}
    errors = {}
    for status, code, reason in (
        (401, "UNAUTHENTICATED", None), (403, "FORBIDDEN", None), (404, "NOT_FOUND", None),
        (409, "CUSTOMER_ACCEPTANCE_REQUIRED", None), (409, "STALE_VERSION", None),
        (409, "APPROVAL_REQUIRED", None), (409, "REVIEW_REQUIRED", "unverified_correspondence"),
        (409, "INVALID_TRANSITION", "project_not_ready_for_acceptance"),
        (409, "DUPLICATE_RESOURCE", "project_contract_exists"), (409, "IDEMPOTENCY_CONFLICT", None),
        (422, "INVALID_INPUT", None), (422, "VALIDATION_FAILED", "invalid_customer_evidence"),
    ):
        error = read.ErrorDetail(code=code, message=WRITE_ERRORS.get(code, ERRORS[status][1]),
                                 details={"reason": reason} if reason else {})
        errors[code] = {"status": status, "response": read.Failure(error=error,
            request_id=meta.request_id).model_dump(mode="json")}
    return {"evidence": "EXPECTED", "contract_status": "candidate", "examples": examples, "errors": errors}


CANDIDATE_OFFER_TRANSITIONS = [
    {"from": "estimating", "to": "awaiting_internal_approval",
     "requires": "unique latest estimate with current passed validation"},
    {"from": "awaiting_internal_approval", "to": "awaiting_client",
     "requires": "bound latest estimate approval and approved simulated delivery to the synthetic customer"},
]


def customer_workflow_v2_examples():
    from backend.api.customer_schemas import CustomerReplyEvidenceRegistered, RegisterCustomerReplyEvidence

    fixture = customer_workflow_examples()
    initial = fixture["examples"]["B22"]["request"]
    send_id = "SEND-" + "1" * 32
    request = RegisterCustomerReplyEvidence(email_id=initial["email_id"], send_record_id=send_id)
    result = CustomerReplyEvidenceRegistered(evidence_id=initial["evidence_id"], email_id=request.email_id,
        send_record_id=send_id, estimate_document_id=initial["estimate_document_id"],
        observed_at=datetime(2026, 12, 3, 3, 2, tzinfo=UTC))
    meta = read.Meta(request_id="req_example")
    fixture["examples"]["candidateCustomerReplyEvidence"] = {
        "method": "POST", "path": "/api/v1/projects/PRJ-003/customer-reply-evidence", "status": 201,
        "request": request.model_dump(mode="json"),
        "response": read.Success(data=result, meta=meta).model_dump(mode="json"),
    }
    fixture["reply_intake"] = {"method": "POST", "path": "/api/v1/emails", "request": {
        "project_id": "PRJ-003", "sender": "client-003@example.invalid",
        "subject": "Synthetic reply", "body": "I explicitly accept the sent synthetic estimate.",
        "source_message_id": f"SYNTH-REPLY:{send_id}:demo-reply-1",
    }}
    fixture["offer_transitions"] = [
        {**edge, "method": "POST", "path": "/api/v1/projects/PRJ-003/transitions", "status": 200,
         "request": dict(expected_revision=revision, to_status=edge["to"], reason="Synthetic workflow")}
        for revision, edge in enumerate(CANDIDATE_OFFER_TRANSITIONS, start=4)
    ]
    for name, status, reason in (
        ("wrong_reply_thread", 422, "synthetic_reply_reference_mismatch"),
        ("wrong_delivery", 422, "reply_delivery_mismatch"),
        ("missing_simulated_delivery", 409, "approved_simulated_delivery_required"),
        ("missing_current_validation", 409, "passed_estimate_validation_required"),
    ):
        code, message = ERRORS[status]
        if status == 422:
            from backend.api.core import WRITE_ERRORS
            code, message = "VALIDATION_FAILED", WRITE_ERRORS["VALIDATION_FAILED"]
        error = read.ErrorDetail(code=code, message=message, details={"reason": reason})
        fixture["errors"][name] = {"status": status, "response": read.Failure(
            error=error, request_id=meta.request_id).model_dump(mode="json")}
    return fixture


CANDIDATE_FULFILLMENT_TRANSITIONS = [
    {"from": "confirmed", "to": "in_production", "requires": "active contract and required confirmed deposit"},
    {"from": "in_production", "to": "delivered", "requires": "accepted delivery with human and evidence record"},
]


def fulfillment_examples():
    from backend.api import fulfillment_schemas as f
    from backend.api.core import WRITE_ERRORS
    from backend.api.customer_schemas import PaymentTerms

    at = datetime(2026, 12, 4, 1, tzinfo=UTC)
    terms = PaymentTerms(currency="KRW", deposit_due_krw=500000, deposit_required_before_start=True,
                         final_trigger="delivery_accepted")
    recorded = f.RecordPayment(reference="SYNTH-DEPOSIT-1", kind="deposit", amount_krw=500000,
                               currency="KRW", paid_at=at, evidence_id="SRC-DEPOSIT-EXAMPLE")
    check_payment = f.ConfirmPayment(expected_revision=1, decision="confirmed", comment="Synthetic receipt verified")
    paid: BalanceFields = {"confirmed_deposit_krw": 500000, "confirmed_paid_krw": 500000,
                           "remaining_balance_krw": 1436000}
    payment = f.PaymentConfirmed.model_validate(dict(**recorded.model_dump(), **paid, payment_id="PAY-EXAMPLE",
        contract_id="CONTRACT-EXAMPLE", confirmation_status="confirmed", confirmed_by="OPERATOR-EXAMPLE",
        confirmed_at=at, revision=2))
    summary = f.ContractDetail(**paid, contract_id="CONTRACT-EXAMPLE", project_id="PRJ-003",
        estimate_document_id="DOC-EST-EXAMPLE", status="active", currency="KRW", total_krw=1936000,
        deposit_due_krw=500000, payment_terms=terms, delivery=None)
    meta = read.Meta(request_id="req_example")
    contract_path = "/api/v1/contracts/CONTRACT-EXAMPLE"
    delivery = f.RecordDelivery(status="pending", delivered_at=None, evidence_id=None)
    cases = (
        ("B24", "GET", contract_path, 200, None, summary),
        ("B25", "POST", contract_path + "/payments", 201, recorded,
         f.PaymentRecorded(payment_id=payment.payment_id, contract_id=payment.contract_id,
             confirmation_status="pending", revision=1, confirmed_paid_krw=0, remaining_balance_krw=1936000)),
        ("B26", "POST", "/api/v1/payments/PAY-EXAMPLE/confirm", 200, check_payment, payment),
        ("B27", "GET", contract_path + "/payments", 200, None, read.Page[f.PaymentDetail](
            items=[f.PaymentDetail.model_validate(payment.model_dump())], next_cursor=None)),
        ("B28", "POST", contract_path + "/deliveries", 201, delivery,
         f.DeliveryRecorded(delivery_id="DELIVERY-EXAMPLE", status="pending")),
    )
    examples = {}
    for op, method, path, status, request, data in cases:
        examples[op] = dict(method=method, path=path, status=status,
            response=read.Success(data=data, meta=meta).model_dump(mode="json"))
        if request is not None:
            examples[op]["request"] = request.model_dump(mode="json")
    errors = {}
    for name, status, code, reason in (
        ("duplicate_payment", 409, "DUPLICATE_PAYMENT", None),
        ("stale_revision", 409, "STALE_VERSION", None),
        ("overpayment", 409, "OVERPAYMENT", "payment_exceeds_contract_balance"),
        ("payment_rejection", 409, "REVIEW_REQUIRED", "payment_rejection_requires_schema_review"),
        ("deposit_gate", 409, "INVALID_TRANSITION", "required_deposit_not_confirmed"),
        ("delivery_gate", 409, "INVALID_TRANSITION", "accepted_delivery_required"),
        ("invalid_evidence", 422, "VALIDATION_FAILED", "invalid_fulfillment_evidence"),
    ):
        error = read.ErrorDetail(code=code, message=WRITE_ERRORS.get(code, ERRORS[status][1]),
                                 details={"reason": reason} if reason else {})
        errors[name] = dict(status=status, response=read.Failure(
            error=error, request_id=meta.request_id).model_dump(mode="json"))
    delivery_events = [f.RecordDelivery(status=status, delivered_at=at, evidence_id="SRC-DELIVERY-EXAMPLE")
                       .model_dump(mode="json") for status in ("delivered", "accepted")]
    return dict(evidence="EXPECTED", contract_status="candidate", examples=examples, errors=errors,
                delivery_events=delivery_events, transitions=CANDIDATE_FULFILLMENT_TRANSITIONS)


CANDIDATE_SETTLEMENT_TRANSITIONS = [
    {"from": "delivered", "to": "invoicing", "requires": "billable delivery and current ready draft"},
    {"from": "invoicing", "to": "awaiting_payment", "requires": "latest invoice with linked human approval"},
    {"from": "awaiting_payment", "to": "closed", "requires": "approved invoice, accepted delivery, zero balance and no known blockers"},
]


def invoice_examples():
    from backend.api.core import WRITE_ERRORS
    from backend.api import invoice_schemas as invoices, invoice_service

    at = datetime(2026, 12, 4, 4, tzinfo=UTC)
    contract_id = "CONTRACT-EXAMPLE"
    deposit_id = "PAY-DEPOSIT-EXAMPLE"
    contract = dict(id=contract_id, currency="KRW", total_krw=1936000)
    deposit = dict(payment_id=deposit_id, amount_krw=500000, currency="KRW", kind="deposit",
        reference="SYNTH-DEPOSIT", evidence_id="SRC-DEPOSIT", revision=2, confirmed_by="OPERATOR-EXAMPLE",
        confirmed_at=at.isoformat())
    extra = dict(deposit, payment_id="PAY-PARTIAL-EXAMPLE", amount_krw=100000,
                 kind="balance", reference="SYNTH-PARTIAL", evidence_id="SRC-PARTIAL")
    create = invoices.CreateInvoice(contract_id=contract_id, kind="final")
    revise = invoices.ReviseInvoice(expected_target_version=1, reason="A new partial payment was confirmed")
    allocation = invoices.AllocatePayment(payment_id=deposit_id, amount_krw=500000)
    meta = read.Meta(request_id="req_example")
    examples = {}
    for op, path, body, version, snapshot in (
        ("B30", "/invoices", create, 1, [deposit]),
        ("B33", "/invoices/DOC-INVOICE-1/versions", revise, 2, [deposit, extra]),
    ):
        identity: invoice_service.InvoiceIdentity = {
            "project_id": "PRJ-003", "target_type": "INVOICE", "target_id": "INVOICE-EXAMPLE",
            "target_version": version}
        fields = invoice_service.invoice_payload(contract, snapshot)
        data = invoices.InvoiceCreated(document_version_id=f"DOC-INVOICE-{version}", status="draft",
            materialization_status="ready", created_at=at, content_hash=invoice_service.invoice_hash(identity, fields),
            **identity, **fields)
        examples[op] = dict(method="POST", path="/api/v1" + path, status=201, request=body.model_dump(mode="json"),
                            response=read.Success(data=data, meta=meta).model_dump(mode="json"))
    examples["B34"] = dict(method="POST", path="/api/v1/invoices/DOC-INVOICE-2/payment-allocations", status=201,
        request=allocation.model_dump(mode="json"),
        response=read.Success(data=invoices.PaymentAllocated(allocation_id="ALLOC-EXAMPLE"), meta=meta)
        .model_dump(mode="json"))
    errors = {}
    for name, status, code, reason in (
        ("duplicate_final_invoice", 409, "DUPLICATE_RESOURCE", "final_invoice_already_exists"),
        ("stale_invoice", 409, "STALE_VERSION", None),
        ("payment_snapshot_changed", 409, "PAYMENT_SNAPSHOT_STALE", None),
        ("unapproved_invoice", 409, "REVIEW_REQUIRED", "approved_invoice_required"),
        ("unconfirmed_payment", 409, "PAYMENT_NOT_CONFIRMED", None),
        ("allocation_exceeds_amount", 409, "ALLOCATION_CONFLICT", "allocation_exceeds_available_amount"),
        ("pending_payment", 409, "CLOSE_CONDITIONS_NOT_MET", "pending_payment_exists"),
        ("closed_project", 409, "INVALID_TRANSITION", "project_closed"),
    ):
        error = read.ErrorDetail(code=code, message=WRITE_ERRORS.get(code, ERRORS[status][1]),
                                 details={"reason": reason} if reason else {})
        errors[name] = dict(status=status, response=read.Failure(
            error=error, request_id=meta.request_id).model_dump(mode="json"))
    return dict(evidence="EXPECTED", contract_status="candidate", examples=examples, errors=errors,
                transitions=CANDIDATE_SETTLEMENT_TRANSITIONS)


def agent_run_examples():
    from backend.api import run_schemas as s
    from backend.api.core import WRITE_ERRORS

    at = datetime(2026, 12, 4, 5, tzinfo=UTC)
    key = "RUN-" + "1" * 32
    root = "/api/v1/agent-runs"
    create = s.CreateRun(project_id="PRJ-001", workflow="intake", mode="demo", prompt_version="communication-0.3")
    created = s.RunCreated(run_id=key, status="queued", revision=1)
    running = s.RunView(run_id=key, **create.model_dump(), status="running", revision=2,
                        parent_run_id=None, error_code=None, created_at=at)
    record = s.RecordRunEvent(sequence=1, stage="approval_request", event_type="tool_result",
                             tool_name="POST /approvals", result_code="WAITING_HUMAN", evidence_ids=["EML-001"])
    event = s.RunEventCreated(event_id="EVENT-EXAMPLE")
    waiting = running.model_copy(update={"status": "waiting_human", "revision": 3})
    detail = s.RunDetail(run=waiting, events=[s.EventView(**record.model_dump(), event_id=event.event_id, created_at=at)],
        output_refs=[s.OutputReference(document_version_id="DOC-EXAMPLE", approval_id="APR-EXAMPLE")],
        output_refs_status="verified_only")
    meta = read.Meta(request_id="req_example")
    cases = (
        ("B35", "POST", root, 201, create, created),
        ("B36", "POST", f"{root}/{key}/events", 201, record, event),
        ("B37", "PATCH", f"{root}/{key}", 200, s.UpdateRun(expected_revision=1, status="running"), running),
        ("B38", "GET", f"{root}?project_id=PRJ-001", 200, None, read.Page[s.RunView](items=[waiting], next_cursor=None)),
        ("B39", "GET", f"{root}/{key}", 200, None, detail),
    )
    examples = {}
    for op, method, path, status, body, result in cases:
        examples[op] = dict(method=method, path=path, status=status,
                            response=read.Success(data=result, meta=meta).model_dump(mode="json"))
        if body is not None:
            examples[op]["request"] = body.model_dump(mode="json")
    errors = {}
    for name, status, code, reason in (
        ("live_disabled", 501, "FEATURE_DISABLED", "live_agent_runs_disabled"),
        ("duplicate_sequence", 409, "DUPLICATE_RESOURCE", "agent_event_sequence_exists"),
        ("sequence_gap", 409, "INVALID_TRANSITION", "agent_event_sequence_out_of_order"),
        ("terminal_transition", 409, "INVALID_TRANSITION", "agent_run_transition_not_allowed"),
        ("run_revision", 409, "STALE_VERSION", None),
        ("invalid_evidence", 422, "VALIDATION_FAILED", "invalid_agent_event_evidence"),
        ("output_scope", 422, "VALIDATION_FAILED", "agent_output_run_scope_mismatch"),
    ):
        error = read.ErrorDetail(code=code, message=WRITE_ERRORS.get(code, ERRORS[status][1]),
                                 details={"reason": reason} if reason else {})
        errors[name] = dict(status=status, response=read.Failure(
            error=error, request_id=meta.request_id).model_dump(mode="json"))
    unverified = detail.model_copy(update={"output_refs": None, "output_refs_status": "REVIEW_REQUIRED"})
    return dict(evidence="EXPECTED", contract_status="candidate", examples=examples, errors=errors,
                unverified_detail=read.Success(data=unverified, meta=meta).model_dump(mode="json"),
                run_output_keys={"draft": f"run:{key}:draft-1", "approval_request": f"run:{key}:request-approval-1"})


def main():
    from backend.api.run_service import EVENT_STATES, OUTPUT_OPERATIONS, TRANSITIONS

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--reference-catalog", action="store_true", help="Also export the reference API candidate")
    parser.add_argument("--analytics-data", action="store_true", help="Also export the internal analytics API candidate")
    args = parser.parse_args()
    target = args.directory
    target.mkdir(parents=True, exist_ok=True)
    openapi = create_app(reference_catalog=False, analytics_data=False).openapi()
    candidate = dict(openapi, **{"x-handoff-version": "0.14-candidate",
                                 "x-candidate-b29-offer-transitions": CANDIDATE_OFFER_TRANSITIONS,
                                 "x-candidate-b29-fulfillment-transitions": CANDIDATE_FULFILLMENT_TRANSITIONS,
                                 "x-candidate-b29-settlement-transitions": CANDIDATE_SETTLEMENT_TRANSITIONS,
                                 "x-candidate-agent-run": {"transitions": TRANSITIONS, "event_states": EVENT_STATES,
                                     "event_sequence": "contiguous_from_1",
                                     "output_key_format": "run:<run_id>:<operation-key>",
                                     "output_operations": sorted(OUTPUT_OPERATIONS)}})
    for filename, payload in (("openapi.json", openapi),
                              ("openapi-v0.14-candidate.json", candidate),
                              ("be03-write-expected.json", {"evidence": "EXPECTED", "examples": examples()}),
                              ("be03-history-expected.json", history_examples()),
                              ("be05-estimate-expected.json", estimate_examples()),
                              ("be04-rag-expected.json", rag_examples()),
                              ("be03-transition-expected.json", transition_examples()),
                              ("be03-approval-expected.json", approval_examples()),
                              ("production-plan-expected.json", production_plan_examples()),
                              ("email-workflow-expected.json", email_workflow_examples()),
                              ("customer-workflow-expected.json", customer_workflow_examples()),
                              ("customer-workflow-v0.2-expected.json", customer_workflow_v2_examples()),
                              ("fulfillment-expected.json", fulfillment_examples()),
                              ("invoice-workflow-expected.json", invoice_examples()),
                              ("agent-run-expected.json", agent_run_examples())):
        (target / filename).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.reference_catalog:
        reference = dict(candidate, **create_app(reference_catalog=True, analytics_data=False).openapi())
        reference["x-handoff-version"] = "0.15-candidate"
        (target / "openapi-v0.15-candidate.json").write_text(
            json.dumps(reference, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.analytics_data:
        analytics = dict(candidate, **create_app(reference_catalog=True, analytics_data=True).openapi())
        analytics["x-handoff-version"] = "0.16-candidate"
        (target / "openapi-v0.16-candidate.json").write_text(
            json.dumps(analytics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
