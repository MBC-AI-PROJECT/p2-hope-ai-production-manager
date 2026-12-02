"""Bound SQLAlchemy SELECTs for the local synthetic scope."""
from sqlalchemy import func, select

from backend.db import models as m

PROJECTS = m.project.join(m.client, m.project.c.client_id == m.client.c.id)
SYNTHETIC = (m.project.c.synthetic.is_(True), m.client.c.synthetic.is_(True))
PROJECT_COLUMNS = (m.project.c.id.label("project_id"), m.project.c.client_id,
                   m.project.c.project_family_id, m.project.c.title, m.project.c.status, m.project.c.revision,
                   m.project.c.requirements_json, m.project.c.synthetic)


def page(connection, statement, key, after, limit):
    if after is not None:
        statement = statement.where(key > after)
    return connection.execute(statement.order_by(key).limit(limit + 1)).mappings().all()


def projects(connection, status, after, limit):
    query = select(*PROJECT_COLUMNS).select_from(PROJECTS).where(*SYNTHETIC)
    if status is not None:
        query = query.where(m.project.c.status == status)
    return page(connection, query, m.project.c.id, after, limit)


def project(connection, key):
    return connection.execute(select(*PROJECT_COLUMNS).select_from(PROJECTS)
                              .where(*SYNTHETIC, m.project.c.id == key)).mappings().one_or_none()


def emails(connection, project_id, after, limit):
    table = m.email
    query = select(table.c.id.label("email_id"), table.c.project_id, table.c.source_message_id,
                   table.c.sender, table.c.received_at, table.c.subject, table.c.body, table.c.synthetic)
    query = query.where(table.c.project_id == project_id, table.c.synthetic.is_(True))
    return page(connection, query, table.c.id, after, limit)


def clients(connection, after, limit):
    table = m.client
    query = select(table.c.id.label("client_id"), table.c.display_name.label("name"),
                   table.c.email, table.c.synthetic).where(table.c.synthetic.is_(True))
    return page(connection, query, table.c.id, after, limit)


def rates(connection, as_of, kind):
    table = m.rate
    columns = (table.c.id.label("rate_id"), table.c.version.label("rate_version"),
               table.c.kind, table.c.name, table.c.unit, table.c.unit_price_krw, table.c.valid_from,
               table.c.valid_until, table.c.currency, table.c.synthetic)
    query = select(*columns).where(table.c.synthetic.is_(True), table.c.valid_from <= as_of,
                                   table.c.valid_until >= as_of).order_by(table.c.id, table.c.version)
    if kind is not None:
        query = query.where(table.c.kind == kind)
    return connection.execute(query).mappings().all()


def contract_totals_statement():
    contract, payment = m.contract, m.payment
    paid = func.coalesce(func.sum(payment.c.amount_krw), 0)
    source = PROJECTS.join(contract, contract.c.project_id == m.project.c.id).outerjoin(
        payment, (payment.c.contract_id == contract.c.id) & (payment.c.confirmation_status == "confirmed"))
    query = select(contract.c.id.label("contract_id"), contract.c.status, contract.c.currency,
                   contract.c.total_krw, paid.label("confirmed_paid_krw")).select_from(source)
    return query.where(*SYNTHETIC).group_by(contract.c.id)


def contract_totals(connection, project_id=None):
    query = contract_totals_statement()
    if project_id is not None:
        query = query.where(m.contract.c.project_id == project_id).limit(2)
    return connection.execute(query).mappings()


def dashboard(connection):
    project = m.project
    counts = dict(connection.execute(select(project.c.status, func.count()).select_from(PROJECTS)
                                     .where(*SYNTHETIC).group_by(project.c.status)).all())
    approval = m.approval
    document = m.document_version
    approval_scope = PROJECTS.join(document, document.c.project_id == project.c.id).join(
        approval, approval.c.document_version_id == document.c.id)
    pending = connection.scalar(select(func.count()).select_from(approval_scope)
                                .where(*SYNTHETIC, approval.c.approval_status == "pending"))
    run = m.agent_run
    failed = connection.scalar(select(func.count()).select_from(PROJECTS.join(run, run.c.project_id == project.c.id))
                               .where(*SYNTHETIC, run.c.mode == "demo", run.c.status == "failed"))
    return counts, pending, failed, connection.scalar(select(func.transaction_timestamp()))
