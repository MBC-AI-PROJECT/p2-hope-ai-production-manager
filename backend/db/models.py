"""SQLAlchemy Core models for the PostgreSQL storage layer."""
from sqlalchemy import (
    MetaData, Table, Column, Text, Integer, BigInteger, Date, DateTime, Boolean,
    ForeignKeyConstraint, UniqueConstraint, CheckConstraint, Index, text,
)
from sqlalchemy.dialects.postgresql import JSONB

metadata = MetaData(naming_convention={"pk": "pk_%(table_name)s"})
TYPES = {"t": Text, "i": Integer, "b": BigInteger, "d": Date,
         "ts": DateTime(timezone=True), "z": Boolean, "j": JSONB}


def model(name, definitions, pk="id", unique=(), checks=(), refs=()):
    columns = []
    constraints = []
    keys = pk.split()
    for definition in definitions.split():
        field, kind = definition.split(":")
        nullable = kind.endswith("?")
        columns.append(Column(field, TYPES[kind.rstrip("?")], nullable=nullable,
                              primary_key=field in keys))
        if field in keys and kind == "t":
            constraints.append(CheckConstraint(f"length(btrim({field})) > 0"))
        if kind == "b":
            constraints.append(CheckConstraint(f"{field} >= 0"))
    columns.append(Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")))
    constraints.extend(UniqueConstraint(*fields.split()) for fields in unique)
    constraints.extend(CheckConstraint(check) for check in checks)
    for local, remote in refs:
        constraints.append(ForeignKeyConstraint(local.split(), remote.split(), ondelete="RESTRICT"))
    return Table(name, metadata, *columns, *constraints)


client = model("client", "id:t display_name:t email:t? synthetic:z",
               checks=("not synthetic or email is null or email like '%@example.invalid'",))
project = model("project", "id:t client_id:t project_family_id:t status:t revision:i requirements_json:j synthetic:z title:t",
                refs=(("client_id", "client.id"),), checks=("revision > 0", "title ~ '[^[:space:]]'"))
email = model("email", "id:t project_id:t source_message_id:t sender:t received_at:ts subject:t body:t synthetic:z",
              unique=("id project_id", "source_message_id"), refs=(("project_id", "project.id"),))
rate = model("rate", "id:t version:i kind:t name:t unit:t unit_price_krw:b valid_from:d valid_until:d currency:t synthetic:z",
             pk="id version", checks=("version > 0", "kind in ('crew','equipment')", "currency = 'KRW'",
                                     "valid_from <= valid_until"))
principal = model("principal", "id:t kind:t role:t active:z")
source = model("source", "id:t project_id:t? uri:t license:t? synthetic:z title:t provider:t? source_hash:t? review_status:t reference_date:d? collected_at:ts? unit:t? update_cycle:t?",
               refs=(("project_id", "project.id"),), unique=("id project_id", "id source_hash"))
document_version = model("document_version", "id:t project_id:t target_type:t target_id:t target_version:i content_hash:t materialization_status:t status:t",
    unique=("target_type target_id target_version", "id target_type", "id project_id", "id content_hash",
            "id target_type target_id target_version content_hash"),
    refs=(("project_id", "project.id"),),
    checks=("target_version > 0", "content_hash ~ '^[0-9a-f]{64}$'",
            "materialization_status in ('assembling','ready')",
            "target_type in ('EMAIL','ESTIMATE','INVOICE','AUTOMATION_ACTION')"))
validation = model("validation", "id:t document_version_id:t content_hash:t result:t rule_version:t errors_json:j",
    unique=("id document_version_id content_hash",),
    refs=(("document_version_id content_hash", "document_version.id document_version.content_hash"),))
approval = model("approval", "id:t document_version_id:t validation_id:t target_type:t target_id:t target_version:i content_hash:t approval_status:t requested_by:t approved_by:t? approved_at:ts? decided_by:t? decided_at:ts? comment:t?",
    unique=("id document_version_id content_hash",),
    refs=(("document_version_id target_type target_id target_version content_hash", "document_version.id document_version.target_type document_version.target_id document_version.target_version document_version.content_hash"),
          ("validation_id document_version_id content_hash", "validation.id validation.document_version_id validation.content_hash")),
    checks=("approval_status in ('pending','approved','rejected')",
            "(approval_status = 'approved') = (approved_by is not null and approved_at is not null)",))
for state in ("pending", "approved"):
    Index(f"ux_approval_{state}", approval.c.document_version_id, unique=True,
          postgresql_where=approval.c.approval_status == state)


def payload(name, fields, kind, refs=(), checks=(), unique=()):
    return model(name, "document_version_id:t target_type:t " + fields, pk="document_version_id",
                 refs=(("document_version_id target_type", "document_version.id document_version.target_type"), *refs),
                 checks=(f"target_type = '{kind}'", *checks), unique=unique)


estimate = payload("estimate", "project_id:t currency:t pricing_date:d scope_json:j fee_bps:i tax_bps:i subtotal_krw:b fee_krw:b taxable_krw:b tax_krw:b total_krw:b", "ESTIMATE",
    refs=(("document_version_id project_id", "document_version.id document_version.project_id"),),
    unique=("document_version_id project_id",),
    checks=("currency = 'KRW'", "fee_bps between 0 and 10000", "tax_bps between 0 and 10000",
            "taxable_krw = subtotal_krw + fee_krw", "total_krw = taxable_krw + tax_krw"))
email_draft = payload("email_draft", "recipients_json:j subject:t body:t related_estimate_document_id:t?", "EMAIL",
    refs=(("related_estimate_document_id", "estimate.document_version_id"),))
estimate_item = model("estimate_item", "id:t estimate_document_id:t rate_id:t rate_version:i quantity:i days:i unit_price_krw:b amount_krw:b",
    refs=(("estimate_document_id", "estimate.document_version_id"), ("rate_id rate_version", "rate.id rate.version")),
    checks=("quantity > 0", "days > 0", "amount_krw = unit_price_krw::numeric * quantity * days"))
customer_response = model("customer_response", "id:t project_id:t estimate_document_id:t email_id:t? response_type:t evidence_id:t unresolved_conditions_json:j verified_by:t? observed_at:ts",
    unique=("id project_id estimate_document_id",),
    refs=(("estimate_document_id project_id", "estimate.document_version_id estimate.project_id"),
          ("email_id project_id", "email.id email.project_id"), ("evidence_id project_id", "source.id source.project_id")),
    checks=("(email_id is null) = (response_type = 'no_response')",))
contract = model("contract", "id:t project_id:t estimate_document_id:t customer_response_id:t internal_approval_id:t currency:t total_krw:b payment_terms_json:j deposit_due_krw:b status:t",
    unique=("estimate_document_id", "customer_response_id", "id currency"),
    refs=(("customer_response_id project_id estimate_document_id", "customer_response.id customer_response.project_id customer_response.estimate_document_id"),
          ("internal_approval_id", "approval.id")),
    checks=("currency = 'KRW'", "deposit_due_krw <= total_krw"))
payment = model("payment", "id:t contract_id:t reference:t kind:t amount_krw:b currency:t paid_at:ts confirmation_status:t evidence_id:t confirmed_by:t? confirmed_at:ts? revision:i",
    unique=("reference",), refs=(("contract_id currency", "contract.id contract.currency"), ("evidence_id", "source.id")),
    checks=("amount_krw > 0", "revision > 0", "confirmation_status in ('pending','confirmed')",
            "confirmation_status <> 'confirmed' or (confirmed_by is not null and confirmed_at is not null)"))
delivery = model("delivery", "id:t contract_id:t status:t delivered_at:ts? evidence_id:t? confirmed_by:t?",
    refs=(("contract_id", "contract.id"), ("evidence_id", "source.id")),
    checks=("status in ('pending','delivered','accepted')",
            "status = 'pending' or (delivered_at is not null and evidence_id is not null)"))
invoice = payload("invoice", "contract_id:t kind:t currency:t contract_total_krw:b credited_paid_snapshot_krw:b amount_due_krw:b payment_snapshot_hash:t", "INVOICE",
    refs=(("contract_id currency", "contract.id contract.currency"),),
    checks=("kind = 'final'", "amount_due_krw = contract_total_krw - credited_paid_snapshot_krw",
            "payment_snapshot_hash ~ '^[0-9a-f]{64}$'"))
payment_allocation = model("payment_allocation", "id:t payment_id:t invoice_document_id:t amount_krw:b",
    unique=("payment_id invoice_document_id",), checks=("amount_krw > 0",),
    refs=(("payment_id", "payment.id"), ("invoice_document_id", "invoice.document_version_id")))
final_invoice_identity = model("final_invoice_identity", "contract_id:t target_id:t", pk="contract_id",
    unique=("target_id",), refs=(("contract_id", "contract.id"),))
automation_action = payload("automation_action", "provider:t scope_json:j payload_json:j", "AUTOMATION_ACTION")
send_record = model("send_record", "id:t email_document_id:t approval_id:t content_hash:t mode:t",
    unique=("email_document_id mode",), checks=("mode = 'simulated'",),
    refs=(("email_document_id", "email_draft.document_version_id"),
          ("approval_id email_document_id content_hash", "approval.id approval.document_version_id approval.content_hash")))
chunk = model("chunk", "id:t source_id:t text:t source_hash:t ordinal:i", unique=("source_id ordinal",),
    refs=(("source_id source_hash", "source.id source.source_hash"),), checks=("ordinal >= 0",))
evidence_link = model("evidence_link", "id:t document_version_id:t chunk_id:t claim:t",
    refs=(("document_version_id", "document_version.id"), ("chunk_id", "chunk.id")))
agent_run = model("agent_run", "id:t project_id:t workflow:t status:t mode:t prompt_version:t revision:i parent_run_id:t?",
    refs=(("project_id", "project.id"), ("parent_run_id", "agent_run.id")), checks=("revision > 0",))
agent_event = model("agent_event", "id:t run_id:t sequence:i stage:t tool_name:t? result_code:t event_type:t evidence_ids:j",
    unique=("run_id sequence",), refs=(("run_id", "agent_run.id"),), checks=("sequence > 0",))
audit_log = model("audit_log", "id:t project_id:t? actor_id:t action:t target_id:t request_id:t occurred_at:ts details:j",
    refs=(("project_id", "project.id"), ("actor_id", "principal.id")))
idempotency_record = model("idempotency_record", "principal_id:t route:t key:t body_hash:t http_status:i? response_json:j?",
    pk="principal_id route key", refs=(("principal_id", "principal.id"),),
    checks=("body_hash ~ '^[0-9a-f]{64}$'", "http_status between 100 and 599"))

for table, keys in (
    (project, "status"), (project, "client_id"), (document_version, "project_id target_type target_id target_version"),
    (email, "project_id"), (estimate_item, "estimate_document_id"), (estimate_item, "rate_id rate_version"),
    (payment, "contract_id confirmation_status"), (invoice, "contract_id"), (delivery, "contract_id"),
    (approval, "document_version_id approval_status"), (validation, "document_version_id"),
    (payment_allocation, "invoice_document_id"), (agent_run, "project_id"), (audit_log, "project_id"),
    (source, "project_id"), (evidence_link, "document_version_id"),
):
    Index(f"ix_{table.name}_{keys.split()[0]}", *(table.c[key] for key in keys.split()))
