"""Request settings, authentication, transaction lifetime and error envelopes."""
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
import os
import secrets
from uuid import uuid4

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.security import HTTPBearer
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

from backend.api.schemas import ErrorDetail, Failure, Meta, Success
from backend.db.connection import DEV, TEST, verify_target

bearer = HTTPBearer(auto_error=False, scheme_name="DemoReadToken")
WRITE_ROLES = (("OPERATOR", "human", "operator"), ("AGENT", "agent", "agent"),
               ("APPROVER", "human", "approver"))
ERRORS = {
    401: ("UNAUTHENTICATED", "A valid DEMO Bearer token is required."),
    403: ("FORBIDDEN", "Access denied."),
    404: ("NOT_FOUND", "Resource not found."),
    405: ("METHOD_NOT_ALLOWED", "Method not allowed."),
    409: ("REVIEW_REQUIRED", "The stored data requires review."),
    422: ("VALIDATION_ERROR", "Invalid request parameters."),
    429: ("RATE_LIMITED", "Too many requests."),
    500: ("INTERNAL_ERROR", "An unexpected error occurred."),
    501: ("FEATURE_DISABLED", "This feature is disabled in the current mode."),
    503: ("SERVICE_UNAVAILABLE", "The read API is temporarily unavailable."),
}


WRITE_ERRORS = {
    "ALLOCATION_CONFLICT": "The payment allocation conflicts with the available amount or an existing allocation.",
    "PAYMENT_NOT_CONFIRMED": "The payment must be confirmed before allocation.",
    "PAYMENT_SNAPSHOT_STALE": "Confirmed payments changed after this invoice version was created.",
    "CLOSE_CONDITIONS_NOT_MET": "The project settlement is not ready for closure.",
    "DUPLICATE_PAYMENT": "This payment reference is already registered.",
    "OVERPAYMENT": "Confirming this payment would exceed the contract total.",
    "CUSTOMER_ACCEPTANCE_REQUIRED": "An explicit customer acceptance without unresolved conditions is required.",
    "APPROVAL_REQUIRED": "An approved decision for this email version is required.",
    "IDEMPOTENCY_CONFLICT": "This key was used with a different request.",
    "DUPLICATE_RESOURCE": "The resource already exists.",
    "STALE_VERSION": "The current revision differs from the expected revision.",
    "INVALID_TRANSITION": "The current project state does not allow this change.",
    "INVALID_INPUT": "Invalid request parameters.",
    "VALIDATION_FAILED": "The supplied references do not match.",
}


class ApiError(Exception):
    def __init__(self, status, reason=None, *, code=None):
        self.status = status
        self.reason = reason
        self.code = code


def write_binding(slot: str) -> tuple[str | None, str | None]:
    prefix = f"P2_{slot}"
    # Select the token and principal together to avoid cross-binding an old credential.
    if f"{prefix}_TOKEN" not in os.environ and f"{prefix}_PRINCIPAL_ID" not in os.environ:
        prefix = f"P2_DEMO_{slot}"
    return os.getenv(f"{prefix}_TOKEN"), os.getenv(f"{prefix}_PRINCIPAL_ID")


@dataclass(frozen=True)
class Config:
    mode: str
    database: str | None
    read_token: str | None = field(repr=False)

    database_url: str | None = field(default=None, repr=False)
    database_target: str = "local"

    @classmethod
    def from_environment(cls):
        mode = os.getenv("APP_MODE", "development")
        default_target = "local" if mode == "demo" else "supabase"
        database_target = os.getenv("P2_DB_TARGET", default_target).strip().lower()
        database_url = None
        if database_target == "supabase":
            database_url = os.getenv("DATABASE_URL", "").strip() or None
        return cls(
            mode=mode,
            database=os.getenv("P2_API_DATABASE"),
            read_token=os.getenv("P2_READ_TOKEN", os.getenv("P2_DEMO_READ_TOKEN")),
            database_url=database_url,
            database_target=database_target,
        )

    @property
    def valid(self):
        if self.mode not in ("development", "demo"):
            return False

        if self.database_target == "supabase":
            return bool(self.database_url)

        return self.database_target == "local" and self.database in (DEV, TEST)


def authorize(config, credentials):
    if not config.read_token:
        raise ApiError(503, "token_not_configured")
    if credentials is None:
        raise ApiError(401, "bearer_required")
    if not secrets.compare_digest(credentials.credentials.encode("utf-8"),
                                   config.read_token.encode("utf-8")):
        raise ApiError(401, "invalid_token")
    token = config.read_token.encode("utf-8")
    if any(secrets.compare_digest(token, (write_binding(slot)[0] or "").encode("utf-8"))
           for slot, _, _ in WRITE_ROLES):
        raise ApiError(403)


@contextmanager
def read_transaction(state):
    if state.engine is None:
        raise ApiError(503)
    try:
        with state.engine.connect() as current, current.begin():
            current.exec_driver_sql("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            try:
                verify_target(current, state.config.database, hosted=bool(state.config.database_url))
            except RuntimeError:
                raise ApiError(503) from None
            yield current
    except SQLAlchemyError:
        raise ApiError(503) from None


class RequestConnection:
    def __init__(self, state, stack):
        self.state = state
        self.stack = stack
        self.current = None

    def __getattr__(self, name):
        if self.current is None:
            self.current = self.stack.enter_context(read_transaction(self.state))
        return getattr(self.current, name)


def connection(request: Request):
    # Query and path validation must finish before checkout from the pool.
    with ExitStack() as stack:
        try:
            yield RequestConnection(request.app.state, stack)
        except SQLAlchemyError:
            raise ApiError(503) from None


def success(request, data):
    return Success(data=data, meta=Meta(request_id=request.state.request_id))


def failure(request, status, reason=None, headers=None, *, override=None):
    code, message = ERRORS.get(status, ("HTTP_ERROR", "Request failed."))
    if override is not None:
        code, message = override, WRITE_ERRORS[override]
    body = Failure(error=ErrorDetail(code=code, message=message,
                                     details={"reason": reason} if reason else {}),
                   request_id=request.state.request_id)
    safe_headers = {}
    if status == 401:
        safe_headers["WWW-Authenticate"] = "Bearer"
    if status == 405 and headers and headers.get("Allow"):
        safe_headers["Allow"] = headers["Allow"]
    return JSONResponse(status_code=status, content=jsonable_encoder(body), headers=safe_headers)


def install_errors(app):
    @app.middleware("http")
    async def identify(request, call_next):
        request.state.request_id = f"req_{uuid4().hex}"
        try:
            return await call_next(request)
        except Exception:
            return failure(request, 500)

    @app.exception_handler(ApiError)
    async def business_error(request, error):
        return failure(request, error.status, error.reason, override=error.code)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, error):
        return failure(request, 422, override="INVALID_INPUT" if request.method in ("POST", "PATCH") else None)

    @app.exception_handler(HTTPException)
    async def http_error(request, error):
        return failure(request, error.status_code, headers=error.headers)
