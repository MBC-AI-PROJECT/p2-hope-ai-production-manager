CREATE TABLE client (
	id TEXT NOT NULL,
	display_name TEXT NOT NULL,
	email TEXT,
	synthetic BOOLEAN NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_client PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	CHECK (not synthetic or email is null or email like '%%@example.invalid')
);

CREATE TABLE rate (
	id TEXT NOT NULL,
	version INTEGER NOT NULL,
	kind TEXT NOT NULL,
	name TEXT NOT NULL,
	unit TEXT NOT NULL,
	unit_price_krw BIGINT NOT NULL,
	valid_from DATE NOT NULL,
	valid_until DATE NOT NULL,
	currency TEXT NOT NULL,
	synthetic BOOLEAN NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_rate PRIMARY KEY (id, version),
	CHECK (length(btrim(id)) > 0),
	CHECK (unit_price_krw >= 0),
	CHECK (version > 0),
	CHECK (kind in ('crew','equipment')),
	CHECK (currency = 'KRW'),
	CHECK (valid_from <= valid_until)
);

CREATE TABLE principal (
	id TEXT NOT NULL,
	kind TEXT NOT NULL,
	role TEXT NOT NULL,
	active BOOLEAN NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_principal PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0)
);

CREATE TABLE project (
	id TEXT NOT NULL,
	client_id TEXT NOT NULL,
	project_family_id TEXT NOT NULL,
	status TEXT NOT NULL,
	revision INTEGER NOT NULL,
	requirements_json JSONB NOT NULL,
	synthetic BOOLEAN NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_project PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	CHECK (revision > 0),
	FOREIGN KEY(client_id) REFERENCES client (id) ON DELETE RESTRICT
);

CREATE INDEX ix_project_client_id ON project (client_id);

CREATE INDEX ix_project_status ON project (status);

CREATE TABLE idempotency_record (
	principal_id TEXT NOT NULL,
	route TEXT NOT NULL,
	key TEXT NOT NULL,
	body_hash TEXT NOT NULL,
	http_status INTEGER,
	response_json JSONB,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_idempotency_record PRIMARY KEY (principal_id, route, key),
	CHECK (length(btrim(principal_id)) > 0),
	CHECK (length(btrim(route)) > 0),
	CHECK (length(btrim(key)) > 0),
	CHECK (body_hash ~ '^[0-9a-f]{64}$'),
	CHECK (http_status between 100 and 599),
	FOREIGN KEY(principal_id) REFERENCES principal (id) ON DELETE RESTRICT
);

CREATE TABLE email (
	id TEXT NOT NULL,
	project_id TEXT NOT NULL,
	source_message_id TEXT NOT NULL,
	sender TEXT NOT NULL,
	received_at TIMESTAMP WITH TIME ZONE NOT NULL,
	subject TEXT NOT NULL,
	body TEXT NOT NULL,
	synthetic BOOLEAN NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_email PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	UNIQUE (id, project_id),
	UNIQUE (source_message_id),
	FOREIGN KEY(project_id) REFERENCES project (id) ON DELETE RESTRICT
);

CREATE INDEX ix_email_project_id ON email (project_id);

CREATE TABLE source (
	id TEXT NOT NULL,
	project_id TEXT,
	uri TEXT NOT NULL,
	license TEXT,
	synthetic BOOLEAN NOT NULL,
	title TEXT NOT NULL,
	provider TEXT,
	source_hash TEXT,
	review_status TEXT NOT NULL,
	reference_date DATE,
	collected_at TIMESTAMP WITH TIME ZONE,
	unit TEXT,
	update_cycle TEXT,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_source PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	UNIQUE (id, project_id),
	UNIQUE (id, source_hash),
	FOREIGN KEY(project_id) REFERENCES project (id) ON DELETE RESTRICT
);

CREATE INDEX ix_source_project_id ON source (project_id);

CREATE TABLE document_version (
	id TEXT NOT NULL,
	project_id TEXT NOT NULL,
	target_type TEXT NOT NULL,
	target_id TEXT NOT NULL,
	target_version INTEGER NOT NULL,
	content_hash TEXT NOT NULL,
	materialization_status TEXT NOT NULL,
	status TEXT NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_document_version PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	UNIQUE (target_type, target_id, target_version),
	UNIQUE (id, target_type),
	UNIQUE (id, project_id),
	UNIQUE (id, content_hash),
	UNIQUE (id, target_type, target_id, target_version, content_hash),
	CHECK (target_version > 0),
	CHECK (content_hash ~ '^[0-9a-f]{64}$'),
	CHECK (materialization_status in ('assembling','ready')),
	CHECK (target_type in ('EMAIL','ESTIMATE','INVOICE','AUTOMATION_ACTION')),
	FOREIGN KEY(project_id) REFERENCES project (id) ON DELETE RESTRICT
);

CREATE INDEX ix_document_version_project_id ON document_version (project_id, target_type, target_id, target_version);

CREATE TABLE agent_run (
	id TEXT NOT NULL,
	project_id TEXT NOT NULL,
	workflow TEXT NOT NULL,
	status TEXT NOT NULL,
	mode TEXT NOT NULL,
	prompt_version TEXT NOT NULL,
	revision INTEGER NOT NULL,
	parent_run_id TEXT,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_agent_run PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	CHECK (revision > 0),
	FOREIGN KEY(project_id) REFERENCES project (id) ON DELETE RESTRICT,
	FOREIGN KEY(parent_run_id) REFERENCES agent_run (id) ON DELETE RESTRICT
);

CREATE INDEX ix_agent_run_project_id ON agent_run (project_id);

CREATE TABLE audit_log (
	id TEXT NOT NULL,
	project_id TEXT,
	actor_id TEXT NOT NULL,
	action TEXT NOT NULL,
	target_id TEXT NOT NULL,
	request_id TEXT NOT NULL,
	occurred_at TIMESTAMP WITH TIME ZONE NOT NULL,
	details JSONB NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_audit_log PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	FOREIGN KEY(project_id) REFERENCES project (id) ON DELETE RESTRICT,
	FOREIGN KEY(actor_id) REFERENCES principal (id) ON DELETE RESTRICT
);

CREATE INDEX ix_audit_log_project_id ON audit_log (project_id);

CREATE TABLE validation (
	id TEXT NOT NULL,
	document_version_id TEXT NOT NULL,
	content_hash TEXT NOT NULL,
	result TEXT NOT NULL,
	rule_version TEXT NOT NULL,
	errors_json JSONB NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_validation PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	UNIQUE (id, document_version_id, content_hash),
	FOREIGN KEY(document_version_id, content_hash) REFERENCES document_version (id, content_hash) ON DELETE RESTRICT
);

CREATE INDEX ix_validation_document_version_id ON validation (document_version_id);

CREATE TABLE estimate (
	document_version_id TEXT NOT NULL,
	target_type TEXT NOT NULL,
	project_id TEXT NOT NULL,
	currency TEXT NOT NULL,
	pricing_date DATE NOT NULL,
	scope_json JSONB NOT NULL,
	fee_bps INTEGER NOT NULL,
	tax_bps INTEGER NOT NULL,
	subtotal_krw BIGINT NOT NULL,
	fee_krw BIGINT NOT NULL,
	taxable_krw BIGINT NOT NULL,
	tax_krw BIGINT NOT NULL,
	total_krw BIGINT NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_estimate PRIMARY KEY (document_version_id),
	CHECK (length(btrim(document_version_id)) > 0),
	CHECK (subtotal_krw >= 0),
	CHECK (fee_krw >= 0),
	CHECK (taxable_krw >= 0),
	CHECK (tax_krw >= 0),
	CHECK (total_krw >= 0),
	UNIQUE (document_version_id, project_id),
	CHECK (target_type = 'ESTIMATE'),
	CHECK (currency = 'KRW'),
	CHECK (fee_bps between 0 and 10000),
	CHECK (tax_bps between 0 and 10000),
	CHECK (taxable_krw = subtotal_krw + fee_krw),
	CHECK (total_krw = taxable_krw + tax_krw),
	FOREIGN KEY(document_version_id, target_type) REFERENCES document_version (id, target_type) ON DELETE RESTRICT,
	FOREIGN KEY(document_version_id, project_id) REFERENCES document_version (id, project_id) ON DELETE RESTRICT
);

CREATE TABLE automation_action (
	document_version_id TEXT NOT NULL,
	target_type TEXT NOT NULL,
	provider TEXT NOT NULL,
	scope_json JSONB NOT NULL,
	payload_json JSONB NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_automation_action PRIMARY KEY (document_version_id),
	CHECK (length(btrim(document_version_id)) > 0),
	CHECK (target_type = 'AUTOMATION_ACTION'),
	FOREIGN KEY(document_version_id, target_type) REFERENCES document_version (id, target_type) ON DELETE RESTRICT
);

CREATE TABLE chunk (
	id TEXT NOT NULL,
	source_id TEXT NOT NULL,
	text TEXT NOT NULL,
	source_hash TEXT NOT NULL,
	ordinal INTEGER NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_chunk PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	UNIQUE (source_id, ordinal),
	CHECK (ordinal >= 0),
	FOREIGN KEY(source_id, source_hash) REFERENCES source (id, source_hash) ON DELETE RESTRICT
);

CREATE TABLE agent_event (
	id TEXT NOT NULL,
	run_id TEXT NOT NULL,
	sequence INTEGER NOT NULL,
	stage TEXT NOT NULL,
	tool_name TEXT,
	result_code TEXT NOT NULL,
	event_type TEXT NOT NULL,
	evidence_ids JSONB NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_agent_event PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	UNIQUE (run_id, sequence),
	CHECK (sequence > 0),
	FOREIGN KEY(run_id) REFERENCES agent_run (id) ON DELETE RESTRICT
);

CREATE TABLE approval (
	id TEXT NOT NULL,
	document_version_id TEXT NOT NULL,
	validation_id TEXT NOT NULL,
	target_type TEXT NOT NULL,
	target_id TEXT NOT NULL,
	target_version INTEGER NOT NULL,
	content_hash TEXT NOT NULL,
	approval_status TEXT NOT NULL,
	requested_by TEXT NOT NULL,
	approved_by TEXT,
	approved_at TIMESTAMP WITH TIME ZONE,
	decided_by TEXT,
	decided_at TIMESTAMP WITH TIME ZONE,
	comment TEXT,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_approval PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	UNIQUE (id, document_version_id, content_hash),
	CHECK (approval_status in ('pending','approved','rejected')),
	CHECK ((approval_status = 'approved') = (approved_by is not null and approved_at is not null)),
	FOREIGN KEY(document_version_id, target_type, target_id, target_version, content_hash) REFERENCES document_version (id, target_type, target_id, target_version, content_hash) ON DELETE RESTRICT,
	FOREIGN KEY(validation_id, document_version_id, content_hash) REFERENCES validation (id, document_version_id, content_hash) ON DELETE RESTRICT
);

CREATE UNIQUE INDEX ux_approval_pending ON approval (document_version_id) WHERE approval_status = 'pending';

CREATE INDEX ix_approval_document_version_id ON approval (document_version_id, approval_status);

CREATE UNIQUE INDEX ux_approval_approved ON approval (document_version_id) WHERE approval_status = 'approved';

CREATE TABLE email_draft (
	document_version_id TEXT NOT NULL,
	target_type TEXT NOT NULL,
	recipients_json JSONB NOT NULL,
	subject TEXT NOT NULL,
	body TEXT NOT NULL,
	related_estimate_document_id TEXT,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_email_draft PRIMARY KEY (document_version_id),
	CHECK (length(btrim(document_version_id)) > 0),
	CHECK (target_type = 'EMAIL'),
	FOREIGN KEY(document_version_id, target_type) REFERENCES document_version (id, target_type) ON DELETE RESTRICT,
	FOREIGN KEY(related_estimate_document_id) REFERENCES estimate (document_version_id) ON DELETE RESTRICT
);

CREATE TABLE estimate_item (
	id TEXT NOT NULL,
	estimate_document_id TEXT NOT NULL,
	rate_id TEXT NOT NULL,
	rate_version INTEGER NOT NULL,
	quantity INTEGER NOT NULL,
	days INTEGER NOT NULL,
	unit_price_krw BIGINT NOT NULL,
	amount_krw BIGINT NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_estimate_item PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	CHECK (unit_price_krw >= 0),
	CHECK (amount_krw >= 0),
	CHECK (quantity > 0),
	CHECK (days > 0),
	CHECK (amount_krw = unit_price_krw::numeric * quantity * days),
	FOREIGN KEY(estimate_document_id) REFERENCES estimate (document_version_id) ON DELETE RESTRICT,
	FOREIGN KEY(rate_id, rate_version) REFERENCES rate (id, version) ON DELETE RESTRICT
);

CREATE INDEX ix_estimate_item_estimate_document_id ON estimate_item (estimate_document_id);

CREATE INDEX ix_estimate_item_rate_id ON estimate_item (rate_id, rate_version);

CREATE TABLE customer_response (
	id TEXT NOT NULL,
	project_id TEXT NOT NULL,
	estimate_document_id TEXT NOT NULL,
	email_id TEXT,
	response_type TEXT NOT NULL,
	evidence_id TEXT NOT NULL,
	unresolved_conditions_json JSONB NOT NULL,
	verified_by TEXT,
	observed_at TIMESTAMP WITH TIME ZONE NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_customer_response PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	UNIQUE (id, project_id, estimate_document_id),
	CHECK ((email_id is null) = (response_type = 'no_response')),
	FOREIGN KEY(estimate_document_id, project_id) REFERENCES estimate (document_version_id, project_id) ON DELETE RESTRICT,
	FOREIGN KEY(email_id, project_id) REFERENCES email (id, project_id) ON DELETE RESTRICT,
	FOREIGN KEY(evidence_id, project_id) REFERENCES source (id, project_id) ON DELETE RESTRICT
);

CREATE TABLE evidence_link (
	id TEXT NOT NULL,
	document_version_id TEXT NOT NULL,
	chunk_id TEXT NOT NULL,
	claim TEXT NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_evidence_link PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	FOREIGN KEY(document_version_id) REFERENCES document_version (id) ON DELETE RESTRICT,
	FOREIGN KEY(chunk_id) REFERENCES chunk (id) ON DELETE RESTRICT
);

CREATE INDEX ix_evidence_link_document_version_id ON evidence_link (document_version_id);

CREATE TABLE contract (
	id TEXT NOT NULL,
	project_id TEXT NOT NULL,
	estimate_document_id TEXT NOT NULL,
	customer_response_id TEXT NOT NULL,
	internal_approval_id TEXT NOT NULL,
	currency TEXT NOT NULL,
	total_krw BIGINT NOT NULL,
	payment_terms_json JSONB NOT NULL,
	deposit_due_krw BIGINT NOT NULL,
	status TEXT NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_contract PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	CHECK (total_krw >= 0),
	CHECK (deposit_due_krw >= 0),
	UNIQUE (estimate_document_id),
	UNIQUE (customer_response_id),
	UNIQUE (id, currency),
	CHECK (currency = 'KRW'),
	CHECK (deposit_due_krw <= total_krw),
	FOREIGN KEY(customer_response_id, project_id, estimate_document_id) REFERENCES customer_response (id, project_id, estimate_document_id) ON DELETE RESTRICT,
	FOREIGN KEY(internal_approval_id) REFERENCES approval (id) ON DELETE RESTRICT
);

CREATE TABLE send_record (
	id TEXT NOT NULL,
	email_document_id TEXT NOT NULL,
	approval_id TEXT NOT NULL,
	content_hash TEXT NOT NULL,
	mode TEXT NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_send_record PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	UNIQUE (email_document_id, mode),
	CHECK (mode = 'simulated'),
	FOREIGN KEY(email_document_id) REFERENCES email_draft (document_version_id) ON DELETE RESTRICT,
	FOREIGN KEY(approval_id, email_document_id, content_hash) REFERENCES approval (id, document_version_id, content_hash) ON DELETE RESTRICT
);

CREATE TABLE payment (
	id TEXT NOT NULL,
	contract_id TEXT NOT NULL,
	reference TEXT NOT NULL,
	kind TEXT NOT NULL,
	amount_krw BIGINT NOT NULL,
	currency TEXT NOT NULL,
	paid_at TIMESTAMP WITH TIME ZONE NOT NULL,
	confirmation_status TEXT NOT NULL,
	evidence_id TEXT NOT NULL,
	confirmed_by TEXT,
	confirmed_at TIMESTAMP WITH TIME ZONE,
	revision INTEGER NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_payment PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	CHECK (amount_krw >= 0),
	UNIQUE (reference),
	CHECK (amount_krw > 0),
	CHECK (revision > 0),
	CHECK (confirmation_status in ('pending','confirmed')),
	CHECK (confirmation_status <> 'confirmed' or (confirmed_by is not null and confirmed_at is not null)),
	FOREIGN KEY(contract_id, currency) REFERENCES contract (id, currency) ON DELETE RESTRICT,
	FOREIGN KEY(evidence_id) REFERENCES source (id) ON DELETE RESTRICT
);

CREATE INDEX ix_payment_contract_id ON payment (contract_id, confirmation_status);

CREATE TABLE delivery (
	id TEXT NOT NULL,
	contract_id TEXT NOT NULL,
	status TEXT NOT NULL,
	delivered_at TIMESTAMP WITH TIME ZONE,
	evidence_id TEXT,
	confirmed_by TEXT,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_delivery PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	CHECK (status in ('pending','delivered','accepted')),
	CHECK (status = 'pending' or (delivered_at is not null and evidence_id is not null)),
	FOREIGN KEY(contract_id) REFERENCES contract (id) ON DELETE RESTRICT,
	FOREIGN KEY(evidence_id) REFERENCES source (id) ON DELETE RESTRICT
);

CREATE INDEX ix_delivery_contract_id ON delivery (contract_id);

CREATE TABLE invoice (
	document_version_id TEXT NOT NULL,
	target_type TEXT NOT NULL,
	contract_id TEXT NOT NULL,
	kind TEXT NOT NULL,
	currency TEXT NOT NULL,
	contract_total_krw BIGINT NOT NULL,
	credited_paid_snapshot_krw BIGINT NOT NULL,
	amount_due_krw BIGINT NOT NULL,
	payment_snapshot_hash TEXT NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_invoice PRIMARY KEY (document_version_id),
	CHECK (length(btrim(document_version_id)) > 0),
	CHECK (contract_total_krw >= 0),
	CHECK (credited_paid_snapshot_krw >= 0),
	CHECK (amount_due_krw >= 0),
	CHECK (target_type = 'INVOICE'),
	CHECK (kind = 'final'),
	CHECK (amount_due_krw = contract_total_krw - credited_paid_snapshot_krw),
	CHECK (payment_snapshot_hash ~ '^[0-9a-f]{64}$'),
	FOREIGN KEY(document_version_id, target_type) REFERENCES document_version (id, target_type) ON DELETE RESTRICT,
	FOREIGN KEY(contract_id, currency) REFERENCES contract (id, currency) ON DELETE RESTRICT
);

CREATE INDEX ix_invoice_contract_id ON invoice (contract_id);

CREATE TABLE final_invoice_identity (
	contract_id TEXT NOT NULL,
	target_id TEXT NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_final_invoice_identity PRIMARY KEY (contract_id),
	CHECK (length(btrim(contract_id)) > 0),
	UNIQUE (target_id),
	FOREIGN KEY(contract_id) REFERENCES contract (id) ON DELETE RESTRICT
);

CREATE TABLE payment_allocation (
	id TEXT NOT NULL,
	payment_id TEXT NOT NULL,
	invoice_document_id TEXT NOT NULL,
	amount_krw BIGINT NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_payment_allocation PRIMARY KEY (id),
	CHECK (length(btrim(id)) > 0),
	CHECK (amount_krw >= 0),
	UNIQUE (payment_id, invoice_document_id),
	CHECK (amount_krw > 0),
	FOREIGN KEY(payment_id) REFERENCES payment (id) ON DELETE RESTRICT,
	FOREIGN KEY(invoice_document_id) REFERENCES invoice (document_version_id) ON DELETE RESTRICT
);

CREATE INDEX ix_payment_allocation_invoice_document_id ON payment_allocation (invoice_document_id);
