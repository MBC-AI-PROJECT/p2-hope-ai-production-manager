"""FIN-01~12 결정적 오프라인 검토. 금융 진실은 Mock Backend DTO에서만 받는다."""
from copy import deepcopy
from .schema_guard import GuardError, canonical_hash, document, finance_schema, require, scope, strict_loads, validate
from .journal import Journal, request_identity
from .context_reader import latest_invoice, read_pages
from .evidence_validator import evidence, snapshot
from .mock_adapter import MockFailure
from .output_mapper import initial, issue, handoff, finalize


class ReplayFound(Exception):
    def __init__(self, record):
        self.record = record


class FinanceRuntime:
    def __init__(self, adapter, principal, journal=None):
        from .reference_integrity import verify
        verify()
        self.adapter, self.principal = adapter, principal
        self.journal = journal if journal is not None else Journal()

    def run(self, raw):
        try:
            request = strict_loads(raw) if isinstance(raw, (str, bytes)) else deepcopy(raw)
            validate(finance_schema('input'), request, 'INVALID_INPUT')
            self.principal.authorize(request)
        except (ValueError, TypeError, KeyError):
            return {'error': {'code': 'INVALID_INPUT', 'issues': ['입력 Schema 또는 호출자 권한을 확인하세요.']}, 'actual_business_execution': False}
        state = Execution(self, request)
        return state.execute()


class Execution:
    def __init__(self, runtime, request):
        self.runtime, self.request = runtime, request
        self.bundle = runtime.adapter.bundle
        self.out = initial(request)
        self.function = 'FIN-01'
        self.claimed = False
        self.contract = self.project = self.invoice = None
        self.payments = []
        self.pending = self.deposit = None
        self.changed = False
        self.key = self.rh = None
        self.suppress_handoffs = False

    def call(self, op, **kwargs):
        self.runtime.principal.authorize(self.request, op)
        request_hash = canonical_hash({'operation': op, **kwargs})
        ledger = dict(sequence=len(self.out['call_ledger']) + 1, operation_id=op,
            decision='MOCK_MUTATION' if op in ('B30', 'B33') else 'MOCK_READ', request_hash=request_hash,
            idempotency_key=kwargs.get('key'), result='NOT_CALLED', response_ref=None, external_call=False,
            request_document_version_id=kwargs.get('path_id') if op in ('B32','B33') else None,
            request_target_version=(kwargs.get('reference') or {}).get('target_version') if op == 'B33' else None)
        self.out['call_ledger'].append(ledger)
        try:
            value = self.runtime.adapter.invoke(self.request, op, **kwargs)
        except MockFailure as exc:
            ledger['result'] = 'OUTCOME_UNKNOWN' if op in ('B30','B33') and exc.status >= 500 else 'FAILED_KNOWN'
            raise
        except (TimeoutError, GuardError):
            ledger['result'] = 'OUTCOME_UNKNOWN' if op in ('B30','B33') else 'FAILED_KNOWN'
            raise
        ref = 'response.' + canonical_hash(value)
        ledger.update(result='SUCCEEDED', response_ref=ref)
        self.out['backend_result_refs'].append(dict(ref_id=ref, fixture_id=self.bundle['id'], response_pointer='/' + op,
            sha256=canonical_hash(value), read_epoch=self.bundle['epoch']))
        return value

    def ev(self, eid, **kwargs):
        result = evidence(self.bundle, eid, self.request, **kwargs)
        if eid not in self.out['evidence_ids']:
            self.out['evidence_ids'].append(eid)
        return result

    def result(self, number, status='PASS', **facts):
        name = f'FIN-{number:02}'
        values = dict(contract_active=None, deposit_satisfied=None, pending_payments_present=None, evidence_complete=None, production_start_recommended=None)
        values.update(facts)
        self.out['function_results'].append(dict(function_id=name, status=status, facts=values,
            evidence_refs=list(self.out['evidence_ids']), recommended_action='근거를 검토하고 필요한 사람 조치를 진행하세요.'))

    def amount(self, name, value, source):
        self.out['financial_snapshot'][name] = {'value': value, 'source_ref': 'response.' + canonical_hash(source)}

    def replay(self, record):
        if record['output'] is not None:
            self.out = deepcopy(record['output'])
            self.out['run_id'] = self.request['run_id']
            for k in ('pm_handoff','verification_handoff','human_review_candidate'):
                self.out[k] = None
            self.out['call_ledger'] = []
            self.out['recommended_next_action'] = '과거 Receipt 재전달입니다. 현재 상태 검토는 별도 READ 요청이 필요합니다.'
        else:
            state = record['receipt']['state']
            if state == 'IN_FLIGHT':
                self.out.update(diagnostic_status='IN_PROGRESS', run_status='IN_PROGRESS')
            else:
                issue(self.out, 'OUTCOME_UNKNOWN' if state == 'OUTCOME_UNKNOWN' else 'PREVIOUS_ATTEMPT_REVIEW', self.function, 'UNKNOWN')
        self.out['receipt_reference'] = deepcopy(record['receipt'])
        return finalize(self.out, self.bundle['epoch'], replay=True)

    def execute(self):
        try:
            scope(self.bundle, self.request['project_id'], self.request['contract_id'])
            require(self.request['request_context']['fixture_bundle_id'] == self.bundle['id'] and self.request['request_context']['read_epoch'] == self.bundle['epoch'], 'BUNDLE_CONTEXT_MISMATCH', 'REJECTED')
            require(self.request['source_references'] == self.bundle['source_references'], 'SOURCE_MANIFEST_MISMATCH', 'REJECTED')
            self.key, self.rh, self.payload = request_identity(self.request, self.bundle['namespace'], self.bundle['snapshot_ref'])
            require(self.key == self.request['business_key'], 'BUSINESS_KEY_MISMATCH', 'REJECTED')
            if self.payload['operation']:
                previous = self.runtime.journal.lookup(self.key, self.rh)
                if previous:
                    return self.replay(previous)
            self.contract_review()
            self.payment_monitoring()
            workflow = self.request['workflow']
            if workflow in ('contract_review','billing_review','draft_invoice'):
                self.deposit_review()
            if workflow in ('billing_review','draft_invoice'):
                self.billing_review()
            if workflow not in ('contract_review','billing_review'):
                self.function = 'FIN-05' if workflow == 'draft_invoice' else 'FIN-06'
                rows = read_pages(self.call, 'B31')
                self.invoice = latest_invoice(rows, self.request)
                if workflow == 'draft_invoice':
                    require(not rows, 'DUPLICATE_FINAL_INVOICE', 'BLOCKED')
                    self.mutation('B30')
                elif self.invoice is not None:
                    self.read_document()
                else:
                    require(False, 'INVOICE_EVIDENCE_MISSING', 'UNKNOWN')
                self.snapshot_review()
                if workflow == 'revise_invoice':
                    self.revise()
                if workflow in ('draft_invoice','revise_invoice'):
                    self.verification_handoff()
                self.approval_review()
                if workflow in ('settlement_review','allocation_review'):
                    self.balance_review()
                    if self.request['allocation_reference'] is not None:
                        self.allocation_review()
                    if workflow == 'settlement_review':
                        self.closure_review()
        except ReplayFound as exc:
            return self.replay(exc.record)
        except MockFailure as exc:
            raw = exc.response
            code = raw.get('error', {}).get('code', 'MOCK_ERROR')
            unknown = exc.operation in ('B30','B33') and exc.status >= 500
            self.out['backend_errors'].append(dict(operation_id=exc.operation, http_status=exc.status, code=code,
                request_id=raw.get('request_id'), raw_response_ref='error.'+canonical_hash(raw), details_projection={},
                redacted=True, disposition='OUTCOME_UNKNOWN' if unknown else 'REVIEW_REQUIRED'))
            self.fail('OUTCOME_UNKNOWN' if unknown else code, 'UNKNOWN' if unknown or exc.status >= 500 else 'REVIEW_REQUIRED', unknown=unknown)
        except TimeoutError:
            self.fail('OUTCOME_UNKNOWN', 'UNKNOWN', unknown=True)
        except GuardError as exc:
            self.fail(exc.code, exc.status, unknown=self.claimed)
        except (KeyError, TypeError, IndexError):
            self.fail('FIXTURE_STRUCTURE_INVALID', 'UNKNOWN', unknown=self.claimed)
        output = finalize(self.out, self.bundle['epoch'], suppress_handoffs=self.suppress_handoffs)
        if self.claimed:
            self.runtime.journal.attach_output(self.key, output)
        return output

    def fail(self, code, status, *, unknown=False):
        if code in ('STALE_OR_MIXED_DOCUMENT', 'DOCUMENT_PROVENANCE', 'DOCUMENT_PATH_MISMATCH', 'INVOICE_TUPLE_MISMATCH', 'ALLOCATION_DOCUMENT_MISMATCH'):
            self.suppress_handoffs = True
            self.out['pm_handoff'] = self.out['verification_handoff'] = self.out['human_review_candidate'] = None
        if self.claimed:
            record = self.runtime.journal.lookup(self.key, self.rh)
            if record['receipt']['state'] == 'IN_FLIGHT':
                record = self.runtime.journal.finish(self.key, 'OUTCOME_UNKNOWN' if unknown else 'FAILED_KNOWN', self.request['run_id'])
            self.out['receipt_reference'] = record['receipt']
            if record['receipt']['state'] == 'OUTCOME_UNKNOWN':
                self.out['invoice_reference'] = None
                self.out['financial_snapshot']['historical_invoice_amount_due_krw'] = {'value': None, 'source_ref': None}
                self.out['verification_handoff'] = self.out['human_review_candidate'] = None
        issue(self.out, code, self.function, status)
        if not any(r['function_id'] == self.function for r in self.out['function_results']):
            self.result(int(self.function[-2:]), 'REVIEW_REQUIRED' if status == 'REJECTED' else status)

    def contract_review(self):
        self.function = 'FIN-01'
        p = self.project = self.call('B04', path_id=self.request['project_id'])
        c = self.contract = self.call('B24', path_id=self.request['contract_id'])
        require(p['contract_id'] is not None and p['contract'] is not None, 'CONTRACT_LINK_UNKNOWN', 'UNKNOWN')
        scope(p, self.request['project_id'], self.request['contract_id']); scope(c, self.request['project_id'], self.request['contract_id'])
        require(p['revision'] == self.request['expected_project_revision'], 'PROJECT_REVISION_MISMATCH', 'BLOCKED')
        self.out['observed_project_revision'] = p['revision']
        require(c['status'] == 'active', 'CONTRACT_NOT_ACTIVE', 'BLOCKED')
        summary = p['contract']
        expected = dict(contract_id=c['contract_id'], status=c['status'], currency=c['currency'], total_krw=c['total_krw'], confirmed_paid_krw=c['confirmed_paid_krw'], outstanding_krw=c['remaining_balance_krw'])
        require(summary == expected, 'CONTRACT_SUMMARY_MISMATCH', 'BLOCKED')
        require(c['payment_terms']['deposit_due_krw'] == c['deposit_due_krw'] <= c['total_krw'], 'PAYMENT_TERMS_MISMATCH')
        require(c['total_krw'] - c['confirmed_paid_krw'] == c['remaining_balance_krw'], 'CONTRACT_AMOUNT_MISMATCH')
        self.ev(c['estimate_document_id'])
        for key, field in (('contract_total_krw','total_krw'),('confirmed_deposit_krw','confirmed_deposit_krw'),('confirmed_paid_krw','confirmed_paid_krw'),('current_outstanding_krw','remaining_balance_krw')):
            self.amount(key,c[field],c)
        self.out['financial_snapshot']['read_epoch'] = self.bundle['epoch']
        self.result(1, contract_active=True, evidence_complete=True)

    def payment_monitoring(self):
        self.function = 'FIN-03'
        self.payments = read_pages(self.call, 'B27')
        refs, confirmed, deposits = set(), 0, 0
        for p in self.payments:
            scope(p,self.request['project_id'],self.request['contract_id'])
            require(p['reference'] not in refs, 'DUPLICATE_PAYMENT_REFERENCE'); refs.add(p['reference'])
            if p['confirmation_status'] == 'confirmed':
                require(p['confirmed_by'] and p['confirmed_at'], 'PAYMENT_CONFIRMATION_MISSING')
                proof = self.ev(p['evidence_id'],actor=p['confirmed_by'])
                require(proof.get('payment_id') == p['payment_id'] and proof.get('revision') == p['revision'], 'PAYMENT_EVIDENCE_MISMATCH')
                confirmed += p['amount_krw']
                if p['kind'] == 'deposit': deposits += p['amount_krw']
        require(confirmed == self.contract['confirmed_paid_krw'] and deposits == self.contract['confirmed_deposit_krw'], 'PAYMENT_TOTAL_MISMATCH')
        self.pending = any(p['confirmation_status'] == 'pending' for p in self.payments)
        self.out['human_review_required'] |= self.pending
        self.result(3, pending_payments_present=self.pending, evidence_complete=True)

    def deposit_review(self):
        self.function = 'FIN-02'
        c = self.contract
        self.deposit = not c['payment_terms']['deposit_required_before_start'] or c['confirmed_deposit_krw'] >= c['deposit_due_krw']
        require(self.deposit, 'DEPOSIT_NOT_SATISFIED', 'BLOCKED')
        self.result(2, deposit_satisfied=True, production_start_recommended=True, evidence_complete=True)

    def delivery(self):
        d = self.contract['delivery']
        require(d is not None, 'DELIVERY_UNKNOWN', 'UNKNOWN')
        require(d['status'] == 'accepted', 'DELIVERY_NOT_ACCEPTED', 'BLOCKED')
        require(d['delivered_at'] and d['confirmed_by'] and d['evidence_id'], 'DELIVERY_EVIDENCE_MISSING', 'UNKNOWN')
        proof=self.ev(d['evidence_id'], actor=d['confirmed_by'])
        require(proof.get('delivery_id') == d['delivery_id'], 'DELIVERY_EVIDENCE_MISMATCH')

    def billing_review(self):
        self.function = 'FIN-04'
        require(self.project['status'] == 'delivered', 'PROJECT_NOT_BILLABLE', 'BLOCKED')
        self.delivery()
        require(self.deposit, 'DEPOSIT_NOT_SATISFIED', 'BLOCKED')
        self.out['billing_readiness'] = dict(status='READY_FOR_MOCK_ONLY', evidence_complete=True, reasons=[])
        self.result(4, evidence_complete=True)

    def read_document(self):
        ref = document(self.invoice)
        value = self.call('B32', path_id=ref['document_version_id'], reference=ref)
        scope(value,self.request['project_id'],self.request['contract_id'])
        require(document(value) == ref, 'INVOICE_TUPLE_MISMATCH', 'BLOCKED')
        self.invoice=value
        self.out['invoice_reference']=ref
        self.amount('historical_invoice_amount_due_krw',value['amount_due_krw'],value)

    def mutation(self, operation):
        self.function = 'FIN-05' if operation == 'B30' else 'FIN-07'
        require(self.project['status'] not in ('closed','on_hold','cancelled'), 'MUTATION_PROJECT_STATE', 'BLOCKED')
        won, record = self.runtime.journal.claim(self.key,self.rh,operation,self.request['invoice_reference'],self.request['run_id'],self.runtime.adapter.fresh_session)
        if not won:
            raise ReplayFound(record)
        self.claimed = True
        before = self.request['invoice_reference']
        value = self.call(operation, body=self.payload['body'],key=record['receipt']['original_idempotency_key'],
                          path_id=before['document_version_id'] if before else None,reference=before)
        scope(value,self.request['project_id'],self.request['contract_id'])
        after=document(value)
        if before:
            require(after['target_id'] == before['target_id'] and after['target_version'] == before['target_version']+1 and after['document_version_id'] != before['document_version_id'] and after['content_hash'] != before['content_hash'] and after['payment_snapshot_hash'] != before['payment_snapshot_hash'], 'REVISION_RESPONSE_MISMATCH')
        else:
            require(after['target_version'] == 1,'DRAFT_VERSION_MISMATCH')
        self.invoice=value
        self.read_document()
        require(not snapshot(self.bundle,self.invoice,self.request), 'NEW_INVOICE_SNAPSHOT_STALE')
        record=self.runtime.journal.finish(self.key,'SUCCEEDED',self.request['run_id'],response=value)
        self.out['receipt_reference']=record['receipt']
        self.result(5 if operation == 'B30' else 7,evidence_complete=True)

    def snapshot_review(self):
        self.function='FIN-06'
        self.changed=snapshot(self.bundle,self.invoice,self.request)
        self.ev('snapshot.'+self.invoice['document_version_id'],document_ref=document(self.invoice))
        self.result(6,'SNAPSHOT_CHANGE_CONFIRMED' if self.changed and self.invoice['status']!='approved' else 'PASS',evidence_complete=True)
        if self.changed and self.invoice['status']!='approved' and self.request['workflow']!='revise_invoice':
            raise GuardError('SNAPSHOT_REVISION_REQUIRED')

    def revise(self):
        self.function='FIN-07'
        require(self.invoice['status'] in ('draft','validated','rejected'),'APPROVED_INVOICE_IMMUTABLE','BLOCKED')
        require(self.project['status'] in ('delivered','invoicing'), 'REVISION_PROJECT_STATE','BLOCKED')
        require(self.changed,'SNAPSHOT_UNCHANGED','BLOCKED')
        self.mutation('B33')
        self.changed=False

    def verification_handoff(self):
        self.function='FIN-08'
        self.out['verification_handoff']=handoff(self.out,'VERIFICATION',self.bundle['epoch'])
        self.result(8,evidence_complete=True)

    def approval_review(self):
        self.function='FIN-09'
        ref=document(self.invoice)
        validation=self.bundle.get('validation')
        valid=False
        if validation is not None:
            self.ev(validation['source_ref'],document_ref=ref)
            require(validation['document_reference']==ref,'VALIDATION_DOCUMENT_MISMATCH','BLOCKED')
            self.out['validation_reference']=deepcopy(validation)
            valid=validation['result']=='passed'
        approvals=read_pages(self.call,'B21')
        for a in approvals:
            scope(a,self.request['project_id'],self.request['contract_id'])
            if a['approval_status']!='approved': continue
            require(a['target_type']=='INVOICE' and all(a[k]==ref[k] for k in ('document_version_id','target_id','target_version','content_hash')),'APPROVAL_DOCUMENT_MISMATCH','BLOCKED')
            require(valid and a['validation_id']==validation['validation_id'],'APPROVAL_VALIDATION_MISMATCH','BLOCKED')
            require(a['approved_by'] != self.runtime.principal.actor_id and a['decided_by'] != self.runtime.principal.actor_id, 'SELF_APPROVAL_DENIED', 'BLOCKED')
            require(a['approved_by'] in self.bundle['human_actors'] and a['decided_by'] in self.bundle['human_actors'] and a['approved_at'] and a['decided_at'],'SELF_OR_UNTRUSTED_APPROVAL')
            self.ev(a['approval_id'],actor=a['approved_by'],document_ref=ref)
            self.out['approval_reference']={k:a[k] for k in ('approval_id','validation_id','document_version_id','target_id','target_version','content_hash','approval_status','approved_by','approved_at')}
            self.out['approval_reference']['source_ref']='response.'+canonical_hash({'items':approvals,'next_cursor':None})
        if self.request['workflow'] in ('draft_invoice','revise_invoice'):
            kind='HUMAN_APPROVAL_REVIEW' if valid and not self.out['blocking_issues'] else 'HUMAN_EVIDENCE_REVIEW'
            self.out['human_review_candidate']=handoff(self.out,kind,self.bundle['epoch'])
            self.out['human_review_required']=True
        self.result(9,'PASS' if valid else 'REVIEW_REQUIRED',evidence_complete=valid)
        if not valid:
            raise GuardError('VALIDATION_EVIDENCE_REQUIRED')

    def balance_review(self):
        self.function='FIN-10'
        require(self.invoice['current_contract']==self.project['contract'],'CURRENT_BALANCE_MISMATCH')
        self.result(10,evidence_complete=True)

    def allocation_review(self):
        self.function='FIN-11'
        a=self.request['allocation_reference'];ref=document(self.invoice)
        require(a['invoice_target_id']==ref['target_id'] and a['invoice_document_version_id']==ref['document_version_id'],'ALLOCATION_DOCUMENT_MISMATCH','BLOCKED')
        require(self.invoice['status']=='approved' and self.out['approval_reference'] is not None,'APPROVED_INVOICE_REQUIRED','BLOCKED')
        payments=[p for p in self.payments if p['payment_id']==a['payment_id']]
        require(len(payments)==1 and payments[0]['confirmation_status']=='confirmed','PAYMENT_NOT_CONFIRMED','BLOCKED')
        proof=self.ev(a['allocation_evidence_ref'],document_ref=ref)
        require(proof.get('invoice_document_id')==ref['document_version_id'] and proof.get('payment_id')==a['payment_id'],'ALLOCATION_EVIDENCE_MISMATCH','BLOCKED')
        if proof.get('backend_error') is not None:
            observed_error = proof['backend_error']
            # 외부 operator의 합성 오류 근거를 읽는다. B34 dispatch가 아니다.
            raise MockFailure('B34', observed_error['status'], observed_error['response'])
        require(proof.get('complete') is True,'ALLOCATION_AVAILABLE_UNKNOWN','UNKNOWN')
        require(type(proof.get('available_krw')) is int and 0<=proof['available_krw']<=payments[0]['amount_krw'],'ALLOCATION_AVAILABLE_INVALID')
        require(proof.get('existing_pair') is False,'ALLOCATION_CONFLICT')
        self.out['human_review_required']=True
        self.result(11,evidence_complete=True)

    def closure_review(self):
        self.function='FIN-12'
        if self.project['status']=='closed':
            self.result(12,'NOT_APPLICABLE');return
        require(self.project['status']=='awaiting_payment','PROJECT_NOT_AWAITING_PAYMENT','BLOCKED')
        require(self.invoice['status']=='approved' and self.out['approval_reference'] is not None,'APPROVAL_REQUIRED','BLOCKED')
        self.delivery()
        require(self.contract['remaining_balance_krw']==0 and not self.pending,'CLOSE_CONDITIONS_NOT_MET','BLOCKED')
        proof=self.ev('unresolved')
        require(proof.get('complete') is True,'UNRESOLVED_UNKNOWN','UNKNOWN')
        require(proof.get('clear') is True,'UNRESOLVED_PRESENT','BLOCKED')
        self.out['settlement_readiness']=dict(status='READY_FOR_HUMAN_REVIEW',evidence_complete=True,reasons=[])
        self.out['human_review_required']=True
        self.result(12,evidence_complete=True)
