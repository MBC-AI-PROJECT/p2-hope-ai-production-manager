"""Write routes and local operator/Agent credential binding."""
import json
import os
import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Path, Request, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.api import approval_schemas as approvals, approval_service
from backend.api import customer_progress, customer_schemas as customer, customer_service
from backend.api import email_schemas as email, email_service
from backend.api import fulfillment_schemas as fulfillment, fulfillment_service
from backend.api import invoice_schemas as invoices, invoice_service
from backend.api.history_schemas import Approval
from backend.api import estimate_schemas as estimates, estimate_write
from backend.api import plan_schemas as plans, plan_service, rag_search, transition_service
from backend.api import run_schemas as runs, run_service
from backend.api import schemas as read, write_schemas as s, write_service as service
from backend.api.core import ApiError, DEMO_WRITE_BINDINGS
from backend.db.hashing import content_hash

write_bearer = HTTPBearer(auto_error=False, scheme_name="DemoWriteToken")
Identity = tuple[str, str, str]
router = APIRouter(responses={status: {"model": read.Failure}
                              for status in (401, 403, 404, 409, 422, 500, 503)})


def matches(token, configured):
    return bool(configured) and secrets.compare_digest(token.encode("utf-8"), configured.encode("utf-8"))


def authenticate(request: Request,
                 credentials: Annotated[HTTPAuthorizationCredentials | None, Security(write_bearer)]):
    if credentials is None:
        raise ApiError(401, "bearer_required")
    token = credentials.credentials
    if matches(token, request.app.state.config.read_token):
        raise ApiError(403)
    identities = [(os.getenv(f"P2_DEMO_{slot}_PRINCIPAL_ID"), kind, role)
                  for slot, kind, role in DEMO_WRITE_BINDINGS
                  if matches(token, os.getenv(f"P2_DEMO_{slot}_TOKEN"))]
    if not identities:
        raise ApiError(401, "invalid_token")
    if len(identities) != 1 or not identities[0][0]:
        raise ApiError(403)
    return identities[0]


def unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def reject_json_constant(value):
    raise ValueError("Non-standard JSON constant")


async def request_hash(request: Request):
    try:
        # Inspect the original bytes; Request.json() has already collapsed duplicates.
        parsed = json.loads(await request.body(), object_pairs_hook=unique_json_object,
                            parse_constant=reject_json_constant)
        return content_hash(parsed)
    except (TypeError, ValueError, UnicodeError, RecursionError):
        raise ApiError(422, code="INVALID_INPUT") from None


Authenticated = Annotated[Identity, Depends(authenticate)]


def ordinary_actor(actor: Authenticated):
    if actor[1:] not in (("human", "operator"), ("agent", "agent")):
        raise ApiError(403)
    return actor


def approver_only(actor: Authenticated):
    if actor[1:] != ("human", "approver"):
        raise ApiError(403)
    return actor


def agent_only(actor: Authenticated):
    if actor[1:] != ("agent", "agent"):
        raise ApiError(403)
    return actor


Actor = Annotated[Identity, Depends(ordinary_actor)]
BodyHash = Annotated[str, Depends(request_hash)]
Key = Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=128,
                            pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]*$")]
ProjectId = Annotated[read.Identifier, Path()]


@router.post("/projects", operation_id="B02", status_code=201, response_model=read.Success[s.ProjectCreated])
def create_project(request: Request, actor: Actor, digest: BodyHash, key: Key, body: s.CreateProject):
    return service.run_write(request, actor, key, digest, 201, service.create_project, body)


@router.post("/emails", operation_id="B05", status_code=201, response_model=read.Success[s.EmailCreated])
def create_email(request: Request, actor: Actor, digest: BodyHash, key: Key, body: s.CreateEmail):
    return service.run_write(request, actor, key, digest, 201, service.create_email, body)


@router.patch("/projects/{id}/requirements", operation_id="B07", response_model=read.Success[read.Project])
def update_requirements(request: Request, id: ProjectId, actor: Actor, digest: BodyHash,
                        key: Key, body: s.UpdateRequirements):
    return service.run_write(request, actor, key, digest, 200, service.update_requirements, body, id)


@router.post("/email-drafts", operation_id="B08", status_code=201, response_model=read.Success[s.DraftCreated])
def create_draft(request: Request, actor: Actor, digest: BodyHash, key: Key, body: s.CreateDraft):
    return service.run_write(request, actor, key, digest, 201, service.create_draft, body)


@router.post("/projects/{id}/estimates", operation_id="B14", status_code=201,
             response_model=read.Success[estimates.EstimateCreated])
def create_estimate(request: Request, id: ProjectId, actor: Actor, digest: BodyHash,
                    key: Key, body: estimates.CreateEstimate):
    return service.run_write(request, actor, key, digest, 201, estimate_write.create, body, id)


@router.post("/estimates/{id}/versions", operation_id="B15", status_code=201,
             response_model=read.Success[estimates.EstimateCreated])
def revise_estimate(request: Request, id: ProjectId, actor: Actor, digest: BodyHash,
                    key: Key, body: estimates.ReviseEstimate):
    return service.run_write(request, actor, key, digest, 201, estimate_write.revise, body, id)


@router.post("/rag/search", operation_id="B12", response_model=read.Success[rag_search.SearchResponse])
def search_policies(request: Request, actor: Actor, digest: BodyHash, key: Key,
                    body: rag_search.SearchRequest):
    return service.run_write(request, actor, key, digest, 200, rag_search.search, body,
                             check_replay=rag_search.revalidate_replay)


def operator_only(actor: Actor):
    if actor[1:] != ("human", "operator"):
        raise ApiError(403)
    return actor


@router.post("/agent-runs", operation_id="B35", status_code=201,
             response_model=read.Success[runs.RunCreated], responses={501: {"model": read.Failure}},
             openapi_extra={"x-contract-status": "candidate"})
def create_run(request: Request, actor: Annotated[Identity, Depends(agent_only)], digest: BodyHash,
               key: Key, body: runs.CreateRun):
    return service.run_write(request, actor, key, digest, 201, run_service.create, body)


@router.post("/agent-runs/{id}/events", operation_id="B36", status_code=201,
             response_model=read.Success[runs.RunEventCreated], responses={501: {"model": read.Failure}},
             openapi_extra={"x-contract-status": "candidate"})
def record_run_event(request: Request, id: ProjectId, actor: Annotated[Identity, Depends(agent_only)],
                     digest: BodyHash, key: Key, body: runs.RecordRunEvent):
    return service.run_write(request, actor, key, digest, 201, run_service.record_event, body, id)


@router.patch("/agent-runs/{id}", operation_id="B37", response_model=read.Success[runs.RunView],
              responses={501: {"model": read.Failure}}, openapi_extra={"x-contract-status": "candidate"})
def update_run(request: Request, id: ProjectId, actor: Annotated[Identity, Depends(agent_only)],
               digest: BodyHash, key: Key, body: runs.UpdateRun):
    return service.run_write(request, actor, key, digest, 200, run_service.update, body, id)


@router.post("/invoices", operation_id="B30", status_code=201, response_model=read.Success[invoices.InvoiceCreated],
             openapi_extra={"x-contract-status": "candidate"})
def create_invoice(request: Request, actor: Actor, digest: BodyHash, key: Key, body: invoices.CreateInvoice):
    return service.run_write(request, actor, key, digest, 201, invoice_service.create, body)


@router.post("/invoices/{id}/versions", operation_id="B33", status_code=201,
             response_model=read.Success[invoices.InvoiceCreated], openapi_extra={"x-contract-status": "candidate"})
def revise_invoice(request: Request, id: ProjectId, actor: Actor, digest: BodyHash, key: Key,
                   body: invoices.ReviseInvoice):
    return service.run_write(request, actor, key, digest, 201, invoice_service.revise, body, id)


@router.post("/invoices/{id}/payment-allocations", operation_id="B34", status_code=201,
             response_model=read.Success[invoices.PaymentAllocated], openapi_extra={"x-contract-status": "candidate"})
def allocate_payment(request: Request, id: ProjectId, actor: Annotated[Identity, Depends(operator_only)],
                     digest: BodyHash, key: Key, body: invoices.AllocatePayment):
    return service.run_write(request, actor, key, digest, 201, invoice_service.allocate, body, id)


@router.post("/contracts/{id}/payments", operation_id="B25", status_code=201,
             response_model=read.Success[fulfillment.PaymentRecorded], openapi_extra={"x-contract-status": "candidate"})
def record_payment(request: Request, id: ProjectId, actor: Annotated[Identity, Depends(operator_only)],
                   digest: BodyHash, key: Key, body: fulfillment.RecordPayment):
    return service.run_write(request, actor, key, digest, 201, fulfillment_service.record_payment, body, id)


@router.post("/payments/{id}/confirm", operation_id="B26",
             response_model=read.Success[fulfillment.PaymentConfirmed], openapi_extra={"x-contract-status": "candidate"})
def confirm_payment(request: Request, id: ProjectId, actor: Annotated[Identity, Depends(operator_only)],
                    digest: BodyHash, key: Key, body: fulfillment.ConfirmPayment):
    return service.run_write(request, actor, key, digest, 200, fulfillment_service.confirm_payment, body, id)


@router.post("/contracts/{id}/deliveries", operation_id="B28", status_code=201,
             response_model=read.Success[fulfillment.DeliveryRecorded], openapi_extra={"x-contract-status": "candidate"})
def record_delivery(request: Request, id: ProjectId, actor: Annotated[Identity, Depends(operator_only)],
                    digest: BodyHash, key: Key, body: fulfillment.RecordDelivery):
    return service.run_write(request, actor, key, digest, 201, fulfillment_service.record_delivery, body, id)


@router.post("/projects/{id}/customer-responses", operation_id="B22", status_code=201,
             response_model=read.Success[customer.CustomerResponseRecorded],
             openapi_extra={"x-contract-status": "candidate"})
def record_customer_response(request: Request, id: ProjectId, actor: Actor, digest: BodyHash,
                             key: Key, body: customer.RecordCustomerResponse):
    return service.run_write(request, actor, key, digest, 201, customer_service.record_response, body, id)


@router.post("/projects/{id}/client-acceptances", operation_id="B23", status_code=201,
             response_model=read.Success[customer.ClientAcceptanceConfirmed],
             openapi_extra={"x-contract-status": "candidate"})
def confirm_client_acceptance(request: Request, id: ProjectId,
                              actor: Annotated[Identity, Depends(operator_only)], digest: BodyHash,
                              key: Key, body: customer.ConfirmClientAcceptance):
    return service.run_write(request, actor, key, digest, 201, customer_service.confirm_acceptance, body, id)


@router.post("/projects/{id}/customer-reply-evidence", operation_id="candidateCustomerReplyEvidence",
             status_code=201, response_model=read.Success[customer.CustomerReplyEvidenceRegistered],
             openapi_extra={"x-contract-status": "candidate"})
def register_customer_reply_evidence(request: Request, id: ProjectId,
                                     actor: Annotated[Identity, Depends(operator_only)], digest: BodyHash,
                                     key: Key, body: customer.RegisterCustomerReplyEvidence):
    return service.run_write(request, actor, key, digest, 201, customer_progress.register_reply_evidence, body, id)


@router.post("/email-drafts/{id}/versions", operation_id="B10", status_code=201,
             response_model=read.Success[email.EmailVersionCreated], openapi_extra={"x-contract-status": "candidate"})
def revise_email_draft(request: Request, id: ProjectId, actor: Actor, digest: BodyHash,
                       key: Key, body: email.ReviseEmailDraft):
    return service.run_write(request, actor, key, digest, 201, email_service.revise, body, id)


@router.post("/email-drafts/{id}/simulate-send", operation_id="B11", status_code=201,
             response_model=read.Success[email.EmailSendSimulated], openapi_extra={"x-contract-status": "candidate"})
def simulate_email_send(request: Request, id: ProjectId, actor: Actor,
                        digest: BodyHash, key: Key, body: email.SimulateEmailSend):
    return service.run_write(request, actor, key, digest, 201, email_service.simulate_send, body, id)


@router.post("/projects/{id}/transitions", operation_id="B29", response_model=read.Success[read.Project])
def transition_project(request: Request, id: ProjectId,
                       actor: Annotated[Identity, Depends(operator_only)],
                       digest: BodyHash, key: Key, body: s.ProjectTransition):
    return service.run_write(request, actor, key, digest, 200,
                             transition_service.transition_project, body, id)


@router.post("/documents/{id}/validations", operation_id="B18", response_model=read.Success[approvals.ValidationResult])
def validate_document(request: Request, id: ProjectId, actor: Authenticated,
                      digest: BodyHash, key: Key, body: approvals.ValidateDocument):
    return service.run_write(request, actor, key, digest, 200, approval_service.validate, body, id)


@router.post("/approvals", operation_id="B19", status_code=201,
             response_model=read.Success[approvals.ApprovalRequested])
def request_approval(request: Request, actor: Actor, digest: BodyHash, key: Key, body: approvals.RequestApproval):
    return service.run_write(request, actor, key, digest, 201, approval_service.request_approval, body)


@router.post("/approvals/{id}/decision", operation_id="B20", response_model=read.Success[Approval])
def decide_approval(request: Request, id: ProjectId, actor: Annotated[Identity, Depends(approver_only)],
                    digest: BodyHash, key: Key, body: approvals.DecideApproval):
    return service.run_write(request, actor, key, digest, 200, approval_service.decide, body, id)


@router.post("/projects/{id}/production-plans", operation_id="candidateProductionPlanSave",
             status_code=201, response_model=read.Success[plans.PlanReceipt])
def save_plan(request: Request, id: ProjectId, actor: Actor, digest: BodyHash, key: Key, body: plans.SavePlan):
    return service.run_write(request, actor, key, digest, 201, plan_service.save, body, id)


@router.post("/production-plans/{id}/reviews", operation_id="candidateProductionPlanReview",
             status_code=201, response_model=read.Success[plans.ReviewReceipt])
def review_plan(request: Request, id: ProjectId, actor: Annotated[Identity, Depends(approver_only)],
                digest: BodyHash, key: Key, body: plans.ReviewPlan):
    return service.run_write(request, actor, key, digest, 201, plan_service.review_plan, body, id)
