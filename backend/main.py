"""Run locally with uvicorn backend.main:app --host 127.0.0.1 --port 8000."""
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, Path, Query, Request, Security
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from backend.api import repository as repo, schemas as s, service
from backend.api.core import Config, RequestConnection, authorize, bearer, connection, install_errors, success
from backend.api.write_routes import router as writes
from backend.db.connection import engine_for


def create_app():
    @asynccontextmanager
    async def lifespan(application):
        state = application.state
        state.config = Config.from_environment()
        state.engine = None
        if state.config.valid:
            try:
                state.engine = engine_for(state.config.database, prompt=False)
            except (RuntimeError, SQLAlchemyError):
                pass
        try:
            yield
        finally:
            if state.engine is not None:
                state.engine.dispose()

    application = FastAPI(title="P2 AI Production Manager", version="0.3", lifespan=lifespan, debug=False)
    install_errors(application)
    application.include_router(router)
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
    return success(request, s.Health())


@protected.get("/projects", operation_id="B03", response_model=s.Success[s.Page[s.Project]])
def projects(request: Request, db: DB, limit: Limit = 20, cursor: Cursor = None,
             status: s.ProjectStatus | None = None):
    return success(request, service.project_list(db, status, limit, cursor))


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


router.include_router(protected)
router.include_router(writes)
app = create_app()
