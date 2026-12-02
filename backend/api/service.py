"""DTO mapping, pagination scope and finance rules for reads."""
import base64
import binascii
from datetime import UTC, date
import json
import re

from pydantic import TypeAdapter, ValidationError

from backend.api import repository as repo, schemas as s
from backend.api.core import ApiError

ID = TypeAdapter(s.Identifier)


def encode_cursor(scope, last_id):
    raw = json.dumps([1, scope, last_id], separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_cursor(scope, cursor):
    if cursor is None:
        return None
    try:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", cursor):
            raise ValueError
        items = json.loads(base64.b64decode(cursor + "=" * (-len(cursor) % 4), altchars=b"-_", validate=True))
        if type(items) is not list or len(items) != 3 or items[:2] != [1, scope]:
            raise ValueError
        last_id = ID.validate_python(items[2], strict=True)
        if encode_cursor(scope, last_id) != cursor:
            raise ValueError
        return last_id
    except (ValueError, TypeError, RecursionError, binascii.Error):
        raise ApiError(422, "invalid_cursor") from None


def as_of_date(raw):
    try:
        parsed = date.fromisoformat(raw)
        if parsed.isoformat() != raw:
            raise ValueError
        return parsed
    except ValueError:
        raise ApiError(422, "invalid_as_of") from None


def dto(model, values):
    try:
        return model.model_validate(values)
    except ValidationError:
        raise ApiError(409) from None


def project_dto(row):
    values = dict(row)
    details = dto(s.Requirements, values.pop("requirements_json"))
    return dto(s.Project, dict(values, requirements=details,
                               title=details.video_type or values["project_id"]))


def require_project(connection, key):
    row = repo.project(connection, key)
    if row is None:
        raise ApiError(404)
    return row


def paginated(rows, limit, scope, key, convert):
    cursor = encode_cursor(scope, rows[limit - 1][key]) if len(rows) > limit else None
    return {"items": [convert(row) for row in rows[:limit]], "next_cursor": cursor}


def project_list(connection, status, limit, cursor):
    scope = ["projects", status]
    rows = repo.projects(connection, status, decode_cursor(scope, cursor), limit)
    return paginated(rows, limit, scope, "project_id", project_dto)


def email_list(connection, key, limit, cursor):
    scope = ["project_emails", key]
    after = decode_cursor(scope, cursor)
    require_project(connection, key)
    rows = repo.emails(connection, key, after, limit)
    return paginated(rows, limit, scope, "email_id", lambda row: dto(
        s.Email, dict(row, received_at=row["received_at"].astimezone(UTC))))


def client_list(connection, limit, cursor):
    scope = ["clients"]
    rows = repo.clients(connection, decode_cursor(scope, cursor), limit)
    return paginated(rows, limit, scope, "client_id", lambda row: dto(s.Client, row))


def contract_dto(row):
    confirmed = int(row["confirmed_paid_krw"])
    return dto(s.Contract, dict(row, confirmed_paid_krw=confirmed,
                                outstanding_krw=row["total_krw"] - confirmed))


def project_detail(connection, key):
    project = project_dto(require_project(connection, key))
    contracts = repo.contract_totals(connection, key).all()
    if len(contracts) > 1:
        raise ApiError(409, "multiple_contracts")
    contract = contract_dto(contracts[0]) if contracts else None
    return s.ProjectDetail(**project.model_dump(), contract=contract,
                           contract_id=contract.contract_id if contract else None)


def dashboard(connection):
    counts, pending, failed, as_of = repo.dashboard(connection)
    paid = outstanding = 0
    for row in repo.contract_totals(connection):
        contract = contract_dto(row)
        paid += contract.confirmed_paid_krw
        outstanding += contract.outstanding_krw
    return dto(s.DashboardSummary, dict(project_counts=counts, pending_approvals=pending,
               confirmed_paid_krw=paid, outstanding_krw=outstanding, failed_runs=failed,
               as_of=as_of.astimezone(UTC)))
