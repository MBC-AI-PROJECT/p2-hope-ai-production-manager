"""Candidate analytics read API with its own credential."""
from datetime import date
from os import getenv
from pathlib import Path
from secrets import compare_digest
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy import func, select

from backend.api.core import ApiError, WRITE_ROLES, connection, success, write_binding
from backend.api.schemas import Failure, Identifier, Items, Success
from backend.db.analytics_tables import batch, metric
from backend.db.connection import TEST

bearer = HTTPBearer(auto_error=False, scheme_name="AnalyticsReadToken")


def authorize_analytics(request: Request, credentials: Annotated[
        HTTPAuthorizationCredentials | None, Security(bearer)]):
    token = getenv("P2_ANALYTICS_READ_TOKEN")
    if credentials is None:
        raise ApiError(401)
    if not token:
        raise ApiError(503)
    matches = compare_digest(token.encode(), credentials.credentials.encode())
    other = [request.app.state.config.read_token, *(write_binding(slot)[0] for slot, _, _ in WRITE_ROLES)]
    if not matches or any(value and compare_digest(token.encode(), value.encode()) for value in other):
        raise ApiError(403)


class AnalyticsBatch(BaseModel):
    batch_id: str
    attempted_count: int
    success_count: int
    failed_count: int
    excluded_count: int
    analysis_date: date
    collection_date: date


class AnalyticsMetric(BaseModel):
    category: str
    metric_key: str
    value: int
    unit: str
    denominator: int
    basis: str


class AnalyticsDetail(AnalyticsBatch):
    metrics: list[AnalyticsMetric]


router = APIRouter(prefix="/api/v1/analytics", dependencies=[Depends(authorize_analytics)],
                   responses={code: {"model": Failure} for code in (401, 403, 422, 500, 503)})


def visible_status(request, db):
    directory = getenv("P2_ANALYTICS_LOCAL_PGDATA")
    config = request.app.state.config
    if directory and config.database_target == "local" and config.database == TEST:
        port, path, address = db.execute(select(
            func.inet_server_port(), func.current_setting("data_directory"),
            func.host(func.inet_server_addr()),
        )).one()
        if port and port != 5432 and address == "127.0.0.1" and Path(path).resolve() == Path(directory).resolve():
            return "local_reviewed"
    return "approved"


@router.get("/batches", response_model=Success[Items[AnalyticsBatch]],
            operation_id="candidateAnalyticsBatchList")
def batches(request: Request, db=Depends(connection, scope="function")):
    rows = db.execute(select(batch).where(batch.c.review_status == visible_status(request, db))
                      .order_by(batch.c.batch_id)).mappings()
    return success(request, Items[AnalyticsBatch](items=[AnalyticsBatch.model_validate(row) for row in rows]))


@router.get("/batches/{id}", response_model=Success[AnalyticsDetail], responses={404: {"model": Failure}},
            operation_id="candidateAnalyticsBatchDetail")
def detail(request: Request, id: Identifier, db=Depends(connection, scope="function")):
    row = db.execute(select(batch).where(batch.c.batch_id == id,
                     batch.c.review_status == visible_status(request, db))).mappings().one_or_none()
    if row is None:
        raise ApiError(404)
    rows = db.execute(select(metric).where(metric.c.batch_id == id)
                      .order_by(metric.c.metric_key)).mappings()
    return success(request, AnalyticsDetail(**AnalyticsBatch.model_validate(row).model_dump(),
                                           metrics=[AnalyticsMetric.model_validate(r) for r in rows]))
