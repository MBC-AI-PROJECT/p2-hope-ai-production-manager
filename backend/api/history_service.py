"""Read rules for document versions and historical financial snapshots."""
from datetime import UTC

from backend.api import history_repository as repo, history_schemas as s, plan_service
from backend.api.core import ApiError
from backend.finance.estimate_integrity import EstimateIntegrityError, verify_stored_estimate
from backend.api.service import contract_dto, decode_cursor, dto, paginated, require_project


def visible(row):
    if row is None:
        raise ApiError(404)
    return row


def dated(row):
    return {key: value.astimezone(UTC) if key in ("created_at", "approved_at", "decided_at")
            and value is not None else value for key, value in row.items()}


def email_draft(connection, key):
    row = dated(visible(repo.email_draft(connection, key)))
    related = row["related_estimate_document_id"]
    if related is not None and not repo.related_estimate_visible(connection, related, row["project_id"]):
        raise ApiError(409, "invalid_related_estimate")
    history = [dto(s.Approval, dated(item)) for item in repo.approval_history(connection, key)]
    states = {item.approval_status for item in history}
    return dto(s.EmailDraft, dict(row, approval_history=history,
               approval_status=next((state for state in ("approved", "pending", "rejected")
                                     if state in states), None)))


def estimate_list(connection, project_id, limit, cursor):
    scope = ["estimates", project_id]
    after = decode_cursor(scope, cursor)
    require_project(connection, project_id)
    return paginated(repo.estimates(connection, project_id, after, limit), limit, scope,
                     "document_version_id", lambda row: dto(s.Estimate, dated(row)))


def estimate_detail(connection, key):
    row = dated(visible(repo.estimate(connection, key)))
    if not repo.estimate_rates_synthetic(connection, key):
        raise ApiError(409, "invalid_estimate_rate_scope")
    items = repo.estimate_items(connection, key)
    if not items:
        raise ApiError(409, "missing_estimate_items")
    references = repo.estimate_evidence_snapshot(connection, key)
    try:
        refs = verify_stored_estimate(row, items, references)
        plan_service.verify_estimate_link(connection, row)
    except EstimateIntegrityError as error:
        raise ApiError(409, str(error)) from None
    return dto(s.EstimateDetail, dict(row, items=items, evidence_refs=refs))


def approval_list(connection, target_type, project_id, approval_status, limit, cursor):
    scope = ["approvals", target_type, project_id, approval_status]
    after = decode_cursor(scope, cursor)
    if project_id is not None:
        require_project(connection, project_id)
    rows = repo.approvals(connection, target_type, project_id, approval_status, after, limit)
    return paginated(rows, limit, scope, "approval_id", lambda row: dto(s.Approval, dated(row)))


def invoice_list(connection, project_id, contract_id, status, limit, cursor):
    scope = ["invoices", project_id, contract_id, status]
    after = decode_cursor(scope, cursor)
    if project_id is not None:
        require_project(connection, project_id)
    if contract_id is not None and not repo.owns_contract(connection, contract_id, project_id):
        raise ApiError(404)
    rows = repo.invoices(connection, project_id, contract_id, status, after, limit)
    return paginated(rows, limit, scope, "document_version_id", lambda row: dto(s.Invoice, dated(row)))


def invoice_detail(connection, key):
    row = dated(visible(repo.invoice(connection, key)))
    current = repo.current_contract(connection, row["contract_id"], row["project_id"])
    if current is None or current["currency"] != row["currency"]:
        raise ApiError(409, "invoice_contract_mismatch")
    return dto(s.InvoiceDetail, dict(row, current_contract=contract_dto(current)))
