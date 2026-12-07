"""Bound SELECTs for scoped documents, approvals and historical payloads."""
from sqlalchemy import select

from backend.api.repository import PROJECTS, SYNTHETIC, contract_totals_statement, page
from backend.db import models as m

D = m.document_version
A = m.approval
C = m.contract
DOCUMENT_SCOPE = PROJECTS.join(D, D.c.project_id == m.project.c.id)
READY = (*SYNTHETIC, D.c.materialization_status == "ready")
DOCUMENT = (D.c.id.label("document_version_id"), D.c.project_id, D.c.target_type,
            D.c.target_id, D.c.target_version, D.c.content_hash, D.c.status,
            D.c.materialization_status, D.c.created_at)
APPROVAL_SCOPE = DOCUMENT_SCOPE.join(A, A.c.document_version_id == D.c.id)
APPROVAL = (A.c.id.label("approval_id"), D.c.project_id, *(col for col in A.c if col.key != "id"))
ESTIMATE = (m.estimate.c.currency, m.estimate.c.subtotal_krw, m.estimate.c.fee_krw,
            m.estimate.c.taxable_krw, m.estimate.c.tax_krw, m.estimate.c.total_krw)
I = m.invoice
INVOICE = (I.c.contract_id, I.c.kind, I.c.currency, I.c.contract_total_krw,
           I.c.credited_paid_snapshot_krw, I.c.amount_due_krw, I.c.payment_snapshot_hash)


def document_query(payload, kind, *columns):
    source = DOCUMENT_SCOPE.join(
        payload, (payload.c.document_version_id == D.c.id) & (payload.c.target_type == D.c.target_type)
    )
    return select(*DOCUMENT, *columns).select_from(source).where(*READY, D.c.target_type == kind)


def email_draft(connection, key):
    draft = m.email_draft
    query = document_query(draft, "EMAIL", draft.c.recipients_json.label("recipients"),
                           draft.c.subject, draft.c.body, draft.c.related_estimate_document_id)
    return connection.execute(query.where(D.c.id == key)).mappings().one_or_none()


def related_estimate_visible(connection, key, project_id):
    query = document_query(m.estimate, "ESTIMATE").where(
        D.c.id == key, D.c.project_id == project_id,
        m.estimate.c.project_id == project_id)
    return connection.execute(query).first() is not None


def estimate_rates_synthetic(connection, key):
    item, rate = m.estimate_item, m.rate
    source = item.outerjoin(rate, (item.c.rate_id == rate.c.id) &
                            (item.c.rate_version == rate.c.version))
    query = select(item.c.id).select_from(source).where(
        item.c.estimate_document_id == key, rate.c.synthetic.is_not(True)).limit(1)
    return connection.execute(query).first() is None


def approval_history(connection, key):
    query = select(*APPROVAL).select_from(APPROVAL_SCOPE).where(*READY, D.c.id == key)
    return connection.execute(query.order_by(A.c.created_at.desc(), A.c.id.desc())).mappings().all()


def estimates(connection, project_id, after, limit):
    query = document_query(m.estimate, "ESTIMATE", *ESTIMATE).where(D.c.project_id == project_id)
    return page(connection, query, D.c.id, after, limit)


def estimate(connection, key):
    estimate = m.estimate
    query = document_query(estimate, "ESTIMATE", *ESTIMATE, estimate.c.pricing_date, estimate.c.fee_bps,
                           estimate.c.tax_bps, estimate.c.scope_json.label("scope"))
    return connection.execute(query.where(D.c.id == key)).mappings().one_or_none()


def estimate_items(connection, key):
    item = m.estimate_item
    columns = (item.c.id.label("item_id"), item.c.rate_id, item.c.rate_version, item.c.quantity,
               item.c.days, item.c.unit_price_krw, item.c.amount_krw)
    return connection.execute(select(*columns).where(item.c.estimate_document_id == key)
                              .order_by(item.c.id)).mappings().all()


def estimate_evidence_snapshot(connection, key):
    # Keep missing, non-synthetic and out-of-scope rows visible to verification.
    link, chunk, source = m.evidence_link, m.chunk, m.source
    joined = link.outerjoin(chunk, link.c.chunk_id == chunk.c.id).outerjoin(source, chunk.c.source_id == source.c.id)
    query = select(link.c.id.label("evidence_link_id"), link.c.chunk_id, link.c.claim,
                   chunk.c.id.label("resolved_chunk_id"), chunk.c.source_id.label("chunk_source_id"),
                   chunk.c.source_hash, chunk.c.text, chunk.c.ordinal,
                   source.c.id.label("source_id"), source.c.source_hash.label("registered_source_hash"),
                   source.c.project_id, source.c.uri, source.c.synthetic, source.c.review_status)
    query = query.select_from(joined).where(link.c.document_version_id == key).order_by(link.c.id)
    return connection.execute(query).mappings().all()


def approvals(connection, target_type, project_id, approval_status, after, limit):
    query = select(*APPROVAL).select_from(APPROVAL_SCOPE).where(*READY)
    for column, value in ((A.c.target_type, target_type), (D.c.project_id, project_id),
                          (A.c.approval_status, approval_status)):
        if value is not None:
            query = query.where(column == value)
    return page(connection, query, A.c.id, after, limit)


def invoices(connection, project_id, contract_id, status, after, limit):
    query = document_query(I, "INVOICE", *INVOICE).join(C, I.c.contract_id == C.c.id).where(
        C.c.project_id == D.c.project_id)
    for column, value in ((D.c.project_id, project_id), (I.c.contract_id, contract_id), (D.c.status, status)):
        if value is not None:
            query = query.where(column == value)
    return page(connection, query, D.c.id, after, limit)


def invoice(connection, key):
    query = document_query(I, "INVOICE", *INVOICE)
    return connection.execute(query.where(D.c.id == key)).mappings().one_or_none()


def owns_contract(connection, contract_id, project_id=None):
    query = select(C.c.id).select_from(PROJECTS.join(C, C.c.project_id == m.project.c.id))
    query = query.where(*SYNTHETIC, C.c.id == contract_id)
    if project_id is not None:
        query = query.where(C.c.project_id == project_id)
    return connection.scalar(query) is not None


def current_contract(connection, contract_id, project_id):
    query = contract_totals_statement().where(C.c.id == contract_id, C.c.project_id == project_id)
    return connection.execute(query).mappings().one_or_none()
