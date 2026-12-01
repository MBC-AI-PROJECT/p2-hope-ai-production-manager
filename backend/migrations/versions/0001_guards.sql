CREATE FUNCTION p2_block_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'immutable record in %', TG_TABLE_NAME USING ERRCODE='23514';
END $$;

CREATE TRIGGER rate_immutable BEFORE UPDATE OR DELETE ON rate FOR EACH ROW EXECUTE FUNCTION p2_block_change();
CREATE TRIGGER audit_immutable BEFORE UPDATE OR DELETE ON audit_log FOR EACH ROW EXECUTE FUNCTION p2_block_change();
CREATE TRIGGER validation_immutable BEFORE UPDATE OR DELETE ON validation FOR EACH ROW EXECUTE FUNCTION p2_block_change();
CREATE TRIGGER allocation_immutable BEFORE UPDATE OR DELETE ON payment_allocation FOR EACH ROW EXECUTE FUNCTION p2_block_change();
CREATE TRIGGER identity_immutable BEFORE UPDATE OR DELETE ON final_invoice_identity FOR EACH ROW EXECUTE FUNCTION p2_block_change();
CREATE TRIGGER document_no_delete BEFORE DELETE ON document_version FOR EACH ROW EXECUTE FUNCTION p2_block_change();

CREATE FUNCTION p2_document() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE payload_exists boolean;
BEGIN
  IF TG_OP = 'INSERT' THEN
    IF NEW.materialization_status <> 'assembling' THEN
      RAISE EXCEPTION 'start with assembling' USING ERRCODE='23514';
    END IF;
    RETURN NEW;
  END IF;
  IF OLD.materialization_status = 'ready' AND NEW IS DISTINCT FROM OLD THEN
    RAISE EXCEPTION 'ready document is immutable' USING ERRCODE='23514';
  END IF;
  IF OLD.materialization_status = 'assembling' AND NEW.materialization_status = 'ready' THEN
    SELECT CASE NEW.target_type
      WHEN 'EMAIL' THEN EXISTS (SELECT 1 FROM email_draft WHERE document_version_id=NEW.id)
      WHEN 'ESTIMATE' THEN EXISTS (
        SELECT 1 FROM estimate e WHERE e.document_version_id=NEW.id
          AND e.subtotal_krw=(SELECT sum(amount_krw) FROM estimate_item WHERE estimate_document_id=NEW.id)
          AND e.fee_krw=round(e.subtotal_krw::numeric*e.fee_bps/10000)
          AND e.tax_krw=round(e.taxable_krw::numeric*e.tax_bps/10000))
      WHEN 'INVOICE' THEN EXISTS (SELECT 1 FROM invoice WHERE document_version_id=NEW.id)
      WHEN 'AUTOMATION_ACTION' THEN EXISTS (SELECT 1 FROM automation_action WHERE document_version_id=NEW.id)
    END INTO payload_exists;
    IF NOT payload_exists THEN
      RAISE EXCEPTION 'valid payload required' USING ERRCODE='23514';
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER document_guard BEFORE INSERT OR UPDATE ON document_version FOR EACH ROW EXECUTE FUNCTION p2_document();

CREATE FUNCTION p2_child() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE old_doc text; new_doc text; doc record; data jsonb; pricing date;
BEGIN
  IF TG_OP <> 'INSERT' THEN
    old_doc := coalesce(to_jsonb(OLD)->>'document_version_id',to_jsonb(OLD)->>'estimate_document_id');
  END IF;
  IF TG_OP <> 'DELETE' THEN
    data := to_jsonb(NEW);
    new_doc := coalesce(data->>'document_version_id',data->>'estimate_document_id');
  END IF;
  IF TG_OP = 'UPDATE' AND old_doc <> new_doc THEN
    RAISE EXCEPTION 'cannot move document child' USING ERRCODE='23514';
  END IF;
  UPDATE document_version SET status=status WHERE id=coalesce(new_doc,old_doc) RETURNING * INTO doc;
  IF doc.materialization_status='ready' THEN
    RAISE EXCEPTION 'ready document child is immutable' USING ERRCODE='23514';
  END IF;
  IF TG_OP='DELETE' THEN
    IF TG_TABLE_NAME NOT IN ('estimate_item','evidence_link') THEN
      RAISE EXCEPTION 'payload cannot be deleted' USING ERRCODE='23514';
    END IF;
    RETURN OLD;
  END IF;
  IF TG_TABLE_NAME='estimate_item' THEN
    SELECT pricing_date INTO pricing FROM estimate WHERE document_version_id=new_doc;
    IF EXISTS (SELECT 1 FROM rate WHERE id=NEW.rate_id AND version=NEW.rate_version
         AND (unit_price_krw<>NEW.unit_price_krw OR pricing NOT BETWEEN valid_from AND valid_until)) THEN
      RAISE EXCEPTION 'invalid rate snapshot' USING ERRCODE='23514';
    END IF;
  ELSIF TG_TABLE_NAME='estimate' AND TG_OP='UPDATE' THEN
    IF NEW.pricing_date<>OLD.pricing_date AND EXISTS (SELECT 1 FROM estimate_item WHERE estimate_document_id=new_doc) THEN
      RAISE EXCEPTION 'remove assembling items before repricing' USING ERRCODE='23514';
    END IF;
  ELSIF TG_TABLE_NAME='email_draft' THEN
    IF NEW.related_estimate_document_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM estimate WHERE document_version_id=NEW.related_estimate_document_id AND project_id=doc.project_id) THEN
      RAISE EXCEPTION 'cross-project email attachment' USING ERRCODE='23514';
    END IF;
  ELSIF TG_TABLE_NAME='evidence_link' THEN
    IF NOT EXISTS (SELECT 1 FROM chunk c JOIN source s ON s.id=c.source_id WHERE c.id=NEW.chunk_id
                   AND (s.project_id IS NULL OR s.project_id=doc.project_id)) THEN
      RAISE EXCEPTION 'cross-project evidence' USING ERRCODE='23514';
    END IF;
  END IF;
  RETURN NEW;
END $$;

CREATE FUNCTION p2_decision() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP='UPDATE' AND TG_TABLE_NAME='approval' THEN
    IF OLD.approval_status <> 'pending' OR
       (to_jsonb(NEW)-ARRAY['approval_status','approved_by','approved_at','decided_by','decided_at','comment'])
       <> (to_jsonb(OLD)-ARRAY['approval_status','approved_by','approved_at','decided_by','decided_at','comment']) THEN
      RAISE EXCEPTION 'approval identity and decisions are immutable' USING ERRCODE='23514';
    END IF;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM document_version WHERE id=NEW.document_version_id AND materialization_status='ready') THEN
    RAISE EXCEPTION 'decision requires ready document' USING ERRCODE='23514';
  END IF;
  IF TG_TABLE_NAME='approval' THEN
    IF NEW.approval_status='approved' AND NOT EXISTS (
      SELECT 1 FROM validation WHERE id=NEW.validation_id AND document_version_id=NEW.document_version_id AND result='passed') THEN
      RAISE EXCEPTION 'approval requires passing validation' USING ERRCODE='23514';
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER validation_guard BEFORE INSERT ON validation FOR EACH ROW EXECUTE FUNCTION p2_decision();
CREATE TRIGGER approval_guard BEFORE INSERT OR UPDATE ON approval FOR EACH ROW EXECUTE FUNCTION p2_decision();
CREATE TRIGGER approval_no_delete BEFORE DELETE ON approval FOR EACH ROW EXECUTE FUNCTION p2_block_change();

CREATE FUNCTION p2_contract() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP='UPDATE' AND (to_jsonb(OLD)-'status') IS DISTINCT FROM (to_jsonb(NEW)-'status') THEN
    RAISE EXCEPTION 'contract terms are immutable' USING ERRCODE='23514';
  END IF;
  IF TG_OP='INSERT' AND NOT EXISTS (
    SELECT 1 FROM customer_response c JOIN approval a ON a.id=NEW.internal_approval_id
      JOIN estimate e ON e.document_version_id=NEW.estimate_document_id
    WHERE c.id=NEW.customer_response_id AND c.estimate_document_id=e.document_version_id
      AND c.project_id=NEW.project_id AND c.response_type='explicit_acceptance'
      AND c.verified_by IS NOT NULL AND c.unresolved_conditions_json='[]'::jsonb
      AND a.document_version_id=e.document_version_id AND a.approval_status='approved'
      AND e.total_krw=NEW.total_krw
  ) THEN
    RAISE EXCEPTION 'contract requires matching acceptance, approval and total' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER contract_guard BEFORE INSERT OR UPDATE ON contract FOR EACH ROW EXECUTE FUNCTION p2_contract();

CREATE FUNCTION p2_finance() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE contract_row contract%ROWTYPE; payment_row payment%ROWTYPE; invoice_row invoice%ROWTYPE;
        document_row document_version%ROWTYPE; contract_key text; paid numeric;
BEGIN
  IF TG_TABLE_NAME='payment' THEN
    IF TG_OP<>'INSERT' AND OLD.confirmation_status='confirmed' THEN
      RAISE EXCEPTION 'confirmed payment is immutable' USING ERRCODE='23514';
    END IF;
    IF TG_OP='DELETE' THEN RETURN OLD; END IF;
    IF TG_OP='UPDATE' AND OLD.contract_id<>NEW.contract_id THEN
      RAISE EXCEPTION 'payment cannot change contract' USING ERRCODE='23514';
    END IF;
    contract_key := NEW.contract_id;
  ELSIF TG_TABLE_NAME='invoice' THEN
    IF TG_OP='UPDATE' AND OLD.contract_id<>NEW.contract_id THEN
      RAISE EXCEPTION 'invoice cannot change contract' USING ERRCODE='23514';
    END IF;
    contract_key := NEW.contract_id;
  ELSE
    SELECT * INTO invoice_row FROM invoice WHERE document_version_id=NEW.invoice_document_id;
    contract_key := invoice_row.contract_id;
  END IF;

  -- A row write also fences transactions with a stale repeatable-read snapshot.
  UPDATE contract SET status=status WHERE id=contract_key RETURNING * INTO contract_row;
  IF NOT FOUND THEN RAISE EXCEPTION 'missing contract' USING ERRCODE='23503'; END IF;

  IF TG_TABLE_NAME='payment' THEN
    IF NOT EXISTS (SELECT 1 FROM source WHERE id=NEW.evidence_id AND project_id=contract_row.project_id) THEN
      RAISE EXCEPTION 'payment evidence must belong to contract project' USING ERRCODE='23514';
    END IF;
    IF NEW.confirmation_status='confirmed' THEN
      SELECT coalesce(sum(amount_krw),0) INTO paid FROM payment
        WHERE contract_id=contract_key AND confirmation_status='confirmed' AND id<>NEW.id;
      IF paid + NEW.amount_krw > contract_row.total_krw THEN
        RAISE EXCEPTION 'overpayment' USING ERRCODE='23514';
      END IF;
    END IF;
  ELSIF TG_TABLE_NAME='invoice' THEN
    SELECT * INTO document_row FROM document_version WHERE id=NEW.document_version_id;
    SELECT coalesce(sum(amount_krw),0) INTO paid FROM payment
      WHERE contract_id=contract_key AND confirmation_status='confirmed';
    IF document_row.project_id IS DISTINCT FROM contract_row.project_id OR
       NEW.contract_total_krw<>contract_row.total_krw OR NEW.credited_paid_snapshot_krw<>paid THEN
      RAISE EXCEPTION 'invalid invoice snapshot' USING ERRCODE='23514';
    END IF;
    INSERT INTO final_invoice_identity(contract_id,target_id) VALUES (contract_key,document_row.target_id)
      ON CONFLICT (contract_id) DO NOTHING;
    IF NOT EXISTS (SELECT 1 FROM final_invoice_identity WHERE contract_id=contract_key AND target_id=document_row.target_id) THEN
      RAISE EXCEPTION 'second final invoice identity' USING ERRCODE='23514';
    END IF;
  ELSE
    SELECT * INTO document_row FROM document_version WHERE id=invoice_row.document_version_id FOR UPDATE;
    SELECT * INTO payment_row FROM payment WHERE id=NEW.payment_id FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'missing payment' USING ERRCODE='23503'; END IF;
    IF payment_row.contract_id<>contract_key OR payment_row.currency<>invoice_row.currency OR
       payment_row.confirmation_status<>'confirmed' OR NOT EXISTS (
       SELECT 1 FROM approval WHERE document_version_id=document_row.id AND approval_status='approved') THEN
      RAISE EXCEPTION 'allocation requires confirmed payment and approved invoice on the same contract' USING ERRCODE='23514';
    END IF;
    IF EXISTS (SELECT 1 FROM document_version WHERE target_type='INVOICE'
         AND target_id=document_row.target_id AND target_version>document_row.target_version) THEN
      RAISE EXCEPTION 'allocation requires latest invoice version' USING ERRCODE='23514';
    END IF;
    IF NEW.amount_krw+(SELECT coalesce(sum(amount_krw),0) FROM payment_allocation WHERE payment_id=NEW.payment_id)>payment_row.amount_krw
       OR NEW.amount_krw+(SELECT coalesce(sum(amount_krw),0) FROM payment_allocation WHERE invoice_document_id=NEW.invoice_document_id)>contract_row.total_krw THEN
      RAISE EXCEPTION 'allocation exceeds available amount' USING ERRCODE='23514';
    END IF;
  END IF;
  RETURN NEW;
END $$;

CREATE TRIGGER payment_finance BEFORE INSERT OR UPDATE OR DELETE ON payment FOR EACH ROW EXECUTE FUNCTION p2_finance();
CREATE TRIGGER a_invoice_finance BEFORE INSERT OR UPDATE ON invoice FOR EACH ROW EXECUTE FUNCTION p2_finance();
CREATE TRIGGER allocation_finance BEFORE INSERT ON payment_allocation FOR EACH ROW EXECUTE FUNCTION p2_finance();

CREATE VIEW contract_balance AS
SELECT c.id AS contract_id, c.total_krw,
       coalesce(sum(p.amount_krw),0)::bigint AS confirmed_paid_krw,
       (c.total_krw-coalesce(sum(p.amount_krw),0))::bigint AS remaining_balance_krw
FROM contract c LEFT JOIN payment p ON p.contract_id=c.id AND p.confirmation_status='confirmed'
GROUP BY c.id;
CREATE TRIGGER z_email_draft_guard BEFORE INSERT OR UPDATE OR DELETE ON email_draft FOR EACH ROW EXECUTE FUNCTION p2_child();
CREATE TRIGGER z_estimate_guard BEFORE INSERT OR UPDATE OR DELETE ON estimate FOR EACH ROW EXECUTE FUNCTION p2_child();
CREATE TRIGGER z_estimate_item_guard BEFORE INSERT OR UPDATE OR DELETE ON estimate_item FOR EACH ROW EXECUTE FUNCTION p2_child();
CREATE TRIGGER z_invoice_guard BEFORE INSERT OR UPDATE OR DELETE ON invoice FOR EACH ROW EXECUTE FUNCTION p2_child();
CREATE TRIGGER z_automation_action_guard BEFORE INSERT OR UPDATE OR DELETE ON automation_action FOR EACH ROW EXECUTE FUNCTION p2_child();
CREATE TRIGGER z_evidence_link_guard BEFORE INSERT OR UPDATE OR DELETE ON evidence_link FOR EACH ROW EXECUTE FUNCTION p2_child();

CREATE FUNCTION p2_delivery_evidence() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.evidence_id IS NOT NULL AND NOT EXISTS (
    SELECT 1 FROM contract c JOIN source s ON s.project_id=c.project_id
    WHERE c.id=NEW.contract_id AND s.id=NEW.evidence_id
  ) THEN
    RAISE EXCEPTION 'delivery evidence must belong to contract project' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER delivery_evidence BEFORE INSERT OR UPDATE ON delivery FOR EACH ROW EXECUTE FUNCTION p2_delivery_evidence();

CREATE FUNCTION p2_send_approval() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM approval WHERE id=NEW.approval_id AND approval_status='approved') THEN
    RAISE EXCEPTION 'send record requires approval' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER send_approval BEFORE INSERT ON send_record FOR EACH ROW EXECUTE FUNCTION p2_send_approval();
CREATE TRIGGER send_immutable BEFORE UPDATE OR DELETE ON send_record FOR EACH ROW EXECUTE FUNCTION p2_block_change();
