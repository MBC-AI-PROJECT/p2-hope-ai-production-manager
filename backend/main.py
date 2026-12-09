"""Run locally with uvicorn backend.main:app --host 127.0.0.1 --port 8000."""
from contextlib import asynccontextmanager
from datetime import date
import logging
import os
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, Path, Query, Request, Security
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from backend.api import history_schemas as hs, history_service as history
from backend.api import fulfillment_schemas as fs, fulfillment_service as fulfillment
from backend.api import plan_schemas, plan_service, repository as repo, schemas as s, service
from backend.api import reference_items as refs
from backend.api import run_schemas as runs, run_service
from backend.api.core import Config, RequestConnection, authorize, bearer, connection, install_errors, success
from backend.api.write_routes import router as writes
from backend.db.connection import TEST, engine_for, engine_for_url


logger = logging.getLogger("uvicorn.error")


def database_target_label(host: str | None) -> str:
    hostname = (host or "").lower().rstrip(".")
    if hostname in ("localhost", "127.0.0.1", "::1"):
        return "LOCAL"
    if hostname.endswith((".supabase.co", ".pooler.supabase.com")):
        return "SUPABASE"
    return "OTHER"


def create_app(*, reference_catalog: bool | None = None, analytics_data: bool | None = None,
               isolated_engine: Engine | None = None):
    @asynccontextmanager
    async def lifespan(application):
        if isolated_engine is not None:
            yield
            return
        state = application.state
        state.config = Config.from_environment()
        state.engine = None
        if state.config.valid:
            try:
                if state.config.database_url:
                    state.engine = engine_for_url(state.config.database_url)
                else:
                    state.engine = engine_for(state.config.database, prompt=False)
            except (RuntimeError, ValueError, SQLAlchemyError):
                pass
        try:
            yield
        finally:
            if state.engine is not None:
                state.engine.dispose()

    application = FastAPI(title="P2 AI Production Manager", version="0.3", lifespan=lifespan, debug=False)
    if isolated_engine is not None:
        url = isolated_engine.url
        if url.host != "127.0.0.1" or url.port in (None, 5432) or url.database != TEST:
            raise ValueError("Business APIs require the verified Office TEST engine")
        application.state.engine = isolated_engine
        application.state.config = Config("development", TEST, os.getenv("P2_READ_TOKEN"))
    install_errors(application)
    application.include_router(router)
    if reference_catalog is None:
        reference_catalog = os.getenv("P2_REFERENCE_CATALOG") == "1"
    if reference_catalog:
        application.include_router(reference_router)
    if analytics_data is None:
        analytics_data = os.getenv("P2_ANALYTICS_DATA") == "1"
    if analytics_data:
        from backend.api.analytics import router as analytics_router
        application.include_router(analytics_router)
    return application


def authenticate(request: Request,
                 credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)]):
    authorize(request.app.state.config, credentials)


def error_models(*statuses):
    return {status: {"model": s.Failure} for status in statuses}


router = APIRouter(prefix="/api/v1", responses=error_models(500, 503))
protected = APIRouter(dependencies=[Depends(authenticate)], responses=error_models(401, 422, 409))
DB = Annotated[RequestConnection, Depends(connection, scope="function")]
Limit = Annotated[int, Query(ge=1, le=100)]
Cursor = Annotated[str | None, Query(min_length=1, max_length=1024)]
ProjectId = Annotated[s.Identifier, Path()]


@router.get("/health", operation_id="B41", response_model=s.Success[s.Health])
def health(request: Request, db: DB):
    db.scalar(select(1))
    host = request.app.state.engine.url.host
    logger.info("P2 DB health check passed | target=%s", database_target_label(host))
    return success(request, s.Health())


@protected.get("/projects", operation_id="B03", response_model=s.Success[s.Page[s.Project]])
def projects(request: Request, db: DB, limit: Limit = 20, cursor: Cursor = None,
             status: s.ProjectStatus | None = None):
    result = service.project_list(db, status, limit, cursor)
    host = request.app.state.engine.url.host
    logger.info("P2 project list query passed | target=%s", database_target_label(host))
    return success(request, result)


@protected.get("/projects/{id}", operation_id="B04", response_model=s.Success[s.ProjectDetail],
               responses=error_models(404))
def project(request: Request, id: ProjectId, db: DB):
    return success(request, service.project_detail(db, id))


@protected.get("/projects/{id}/emails", operation_id="B06", response_model=s.Success[s.Page[s.Email]],
               responses=error_models(404))
def emails(request: Request, id: ProjectId, db: DB, limit: Limit = 20, cursor: Cursor = None):
    return success(request, service.email_list(db, id, limit, cursor))


@protected.get("/dashboard/summary", operation_id="B40", response_model=s.Success[s.DashboardSummary])
def dashboard(request: Request, mode: Literal["demo"], db: DB):
    return success(request, service.dashboard(db))


@protected.get("/agent-runs", operation_id="B38", response_model=s.Success[s.Page[runs.RunView]],
               responses=error_models(404), openapi_extra={"x-contract-status": "candidate"})
def agent_runs(request: Request, db: DB, project_id: s.Identifier | None = None,
               status: runs.RunStatus | None = None, limit: Limit = 20, cursor: Cursor = None):
    return success(request, run_service.list_runs(db, project_id, status, limit, cursor))


@protected.get("/agent-runs/{id}", operation_id="B39", response_model=s.Success[runs.RunDetail],
               responses=error_models(404), openapi_extra={"x-contract-status": "candidate"})
def agent_run(request: Request, id: ProjectId, db: DB):
    return success(request, run_service.detail(db, id))


@protected.get("/clients", operation_id="B01", response_model=s.Success[s.Page[s.Client]])
def clients(request: Request, db: DB, limit: Limit = 20, cursor: Cursor = None):
    return success(request, service.client_list(db, limit, cursor))


def effective_date(as_of: Annotated[str, Query(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$",
                                               json_schema_extra={"format": "date"})]) -> date:
    return service.as_of_date(as_of)


@protected.get("/rates", operation_id="B13", response_model=s.Success[s.Items[s.Rate]])
def rates(request: Request, as_of: Annotated[date, Depends(effective_date)], db: DB,
          kind: s.RateKind | None = None):
    return success(request, {"items": [service.dto(s.Rate, row) for row in repo.rates(db, as_of, kind)]})



@protected.get("/email-drafts/{id}", operation_id="B09", response_model=s.Success[hs.EmailDraft],
               responses=error_models(404))
def email_draft(request: Request, id: ProjectId, db: DB):
    return success(request, history.email_draft(db, id))


@protected.get("/projects/{id}/estimates", operation_id="B16", response_model=s.Success[s.Page[hs.Estimate]],
               responses=error_models(404))
def estimates(request: Request, id: ProjectId, db: DB, limit: Limit = 20, cursor: Cursor = None):
    return success(request, history.estimate_list(db, id, limit, cursor))


@protected.get("/estimates/{id}", operation_id="B17", response_model=s.Success[hs.EstimateDetail],
               responses=error_models(404))
def estimate(request: Request, id: ProjectId, db: DB):
    return success(request, history.estimate_detail(db, id))


@protected.get("/approvals", operation_id="B21", response_model=s.Success[s.Page[hs.Approval]],
               responses=error_models(404))
def approvals(request: Request, db: DB, target_type: hs.TargetType | None = None,
              project_id: s.Identifier | None = None, approval_status: hs.ApprovalStatus | None = None,
              limit: Limit = 20, cursor: Cursor = None):
    return success(request, history.approval_list(db, target_type, project_id, approval_status, limit, cursor))


@protected.get("/contracts/{id}", operation_id="B24", response_model=s.Success[fs.ContractDetail],
               responses=error_models(404), openapi_extra={"x-contract-status": "candidate"})
def contract_detail(request: Request, id: ProjectId, db: DB):
    return success(request, fulfillment.contract_detail(db, id))


@protected.get("/contracts/{id}/payments", operation_id="B27", response_model=s.Success[s.Page[fs.PaymentDetail]],
               responses=error_models(404), openapi_extra={"x-contract-status": "candidate"})
def contract_payments(request: Request, id: ProjectId, db: DB, limit: Limit = 20, cursor: Cursor = None):
    return success(request, fulfillment.payment_list(db, id, limit, cursor))


@protected.get("/invoices", operation_id="B31", response_model=s.Success[s.Page[hs.Invoice]],
               responses=error_models(404))
def invoices(request: Request, db: DB, project_id: s.Identifier | None = None,
             contract_id: s.Identifier | None = None, status: hs.DocumentStatus | None = None,
             limit: Limit = 20, cursor: Cursor = None):
    return success(request, history.invoice_list(db, project_id, contract_id, status, limit, cursor))


@protected.get("/invoices/{id}", operation_id="B32", response_model=s.Success[hs.InvoiceDetail],
               responses=error_models(404))
def invoice(request: Request, id: ProjectId, db: DB):
    return success(request, history.invoice_detail(db, id))


@protected.get("/projects/{id}/production-plans", operation_id="candidateProductionPlanList",
               responses=error_models(404), response_model=s.Success[s.Page[plan_schemas.PlanReceipt]])
def production_plans(request: Request, id: ProjectId, db: DB, limit: Limit = 20, cursor: Cursor = None):
    return success(request, plan_service.list_versions(db, id, limit, cursor))


@protected.get("/production-plans/{id}", operation_id="candidateProductionPlanDetail",
               responses=error_models(404), response_model=s.Success[plan_schemas.PlanDetail])
def production_plan(request: Request, id: ProjectId, db: DB):
    return success(request, plan_service.detail(db, id))


reference_router = APIRouter(prefix="/api/v1", dependencies=[Depends(authenticate)],
                             responses=error_models(401, 409, 422, 500, 503))


@reference_router.get("/reference-items", operation_id="candidateReferenceItemList",
               response_model=s.Success[s.Page[refs.ReferenceItem]],
               openapi_extra={"x-contract-status": "candidate"})
def reference_items(request: Request, db: DB, limit: Limit = 20, cursor: Cursor = None,
                    category: refs.Category | None = None,
                    q: Annotated[str | None, Query(min_length=1, max_length=100)] = None):
    return success(request, refs.list_items(db, category, q, limit, cursor))


@reference_router.get("/reference-items/{id}", operation_id="candidateReferenceItemDetail",
               response_model=s.Success[refs.ReferenceItem], responses=error_models(404),
               openapi_extra={"x-contract-status": "candidate"})
def reference_item(request: Request, id: ProjectId, db: DB):
    return success(request, refs.detail(db, id))


router.include_router(protected)
router.include_router(writes)
app = create_app()
