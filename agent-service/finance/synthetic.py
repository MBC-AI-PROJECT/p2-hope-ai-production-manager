"""합성 테스트 harness. 공식 EXPECTED 행들을 실제 실행 증거로 연결하지 않는다."""
from copy import deepcopy
import json
from .schema_guard import ROOT, canonical_hash, document
from .journal import request_identity
from .permission_gate import Principal
import hashlib

WORKFLOWS = frozenset(('contract_review','billing_review','draft_invoice','revise_invoice','settlement_review','allocation_review'))


def load_fixture(stage):
    from .reference_integrity import verify
    from .schema_guard import require, strict_loads
    verify()
    manifest = json.loads((ROOT/'fixtures/manifest.json').read_text(encoding='utf-8'))
    entries = [x for x in manifest['fixtures'] if x['name'] == stage+'.json']
    require(len(entries)==1,'FIXTURE_NOT_REGISTERED')
    entry=entries[0]
    raw=(ROOT/'fixtures'/entry['name']).read_bytes()
    require(len(raw)==entry['bytes'] and hashlib.sha256(raw).hexdigest()==entry['sha256'],'FIXTURE_FILE_HASH_MISMATCH')
    value=strict_loads(raw)
    require(canonical_hash(value)==entry['canonical_sha256'],'FIXTURE_CANONICAL_HASH_MISMATCH')
    return value,entry['canonical_sha256']


def principal():
    return Principal('FINANCE',frozenset({('PRJ-003','CONTRACT-EXAMPLE')}),WORKFLOWS)


def bundle(stage='draft'):
    """완전한 격리 합성 timeline. Backend 금액/hash 알고리즘은 구현하지 않는다."""
    from .reference_integrity import verify
    verify()
    original=json.loads((ROOT/'references/official/P2_BE_Invoice_EXPECTED_20261204_v0.1.json').read_text(encoding='utf-8-sig'))
    first=deepcopy(original['examples']['B30']['response']['data'])
    second=deepcopy(original['examples']['B33']['response']['data'])
    settled=stage in ('settled','allocation')
    paid=1936000 if settled else (600000 if stage=='revision' else 500000)
    remaining=0 if settled else (1336000 if stage=='revision' else 1436000)
    scope=dict(project_id='PRJ-003',contract_id='CONTRACT-EXAMPLE')
    epoch='epoch.'+stage
    contract=dict(**scope,estimate_document_id='DOC-ESTIMATE-SYNTHETIC',status='active',currency='KRW',total_krw=1936000,
        deposit_due_krw=500000,confirmed_deposit_krw=500000,confirmed_paid_krw=paid,remaining_balance_krw=remaining,
        payment_terms=dict(currency='KRW',deposit_due_krw=500000,deposit_required_before_start=True,final_trigger='delivery_accepted'),
        delivery=dict(delivery_id='DELIVERY-SYNTHETIC',status='accepted',delivered_at='2026-12-04T03:00:00Z',evidence_id='EV-DELIVERY',confirmed_by='HUMAN-OPERATOR'))
    summary={k:contract[k] for k in ('contract_id','status','currency','total_krw','confirmed_paid_krw')};summary['outstanding_krw']=remaining
    project=dict(project_id='PRJ-003',client_id='CLIENT-SYNTHETIC',project_family_id='FAMILY-SYNTHETIC',title='합성 Finance 검토',
        status='awaiting_payment' if settled else 'delivered',revision=1,synthetic=True,contract_id='CONTRACT-EXAMPLE',contract=summary,
        requirements=dict(video_type=None,budget_krw=None,shoot_date=None,location_label=None,delivery_date=None,deliverable_spec=None,missing_fields=[]))
    payments=[]
    evidence={}
    def ev(key,**fields): evidence[key]=dict(**scope,epoch=epoch,**fields)
    ev('DOC-ESTIMATE-SYNTHETIC')
    ev('EV-DELIVERY',actor='HUMAN-OPERATOR',delivery_id='DELIVERY-SYNTHETIC')
    for pid,kind,amount in [('PAY-DEPOSIT','deposit',500000)]+([('PAY-BALANCE','balance',paid-500000)] if paid>500000 else []):
        payments.append(dict(payment_id=pid,contract_id='CONTRACT-EXAMPLE',reference=pid,kind=kind,amount_krw=amount,currency='KRW',paid_at='2026-12-04T03:00:00Z',
            confirmation_status='confirmed',evidence_id='EV-'+pid,confirmed_by='HUMAN-OPERATOR',confirmed_at='2026-12-04T03:01:00Z',revision=1))
        ev('EV-'+pid,actor='HUMAN-OPERATOR',payment_id=pid,revision=1)
    if settled: first['status']='approved'
    invoices=[] if stage=='draft' else [deepcopy(first)]
    docs={v['document_version_id']:deepcopy(v) for v in invoices}
    snapshot_ref='snapshot-current.'+stage
    for v in (first,second):
        ev('snapshot.'+v['document_version_id'],document_reference=document(v),current_snapshot_ref=snapshot_ref,
           changed=paid!=v['credited_paid_snapshot_krw'],current_confirmed_paid_krw=paid,credited_paid_snapshot_krw=v['credited_paid_snapshot_krw'])
    ref=document(second if stage=='revision' else first)
    ev('EV-VALIDATION',document_reference=ref)
    validation=dict(validation_id='VAL-SYNTHETIC',document_reference=ref,result='passed',source_ref='EV-VALIDATION')
    approvals=[]
    if settled:
        approvals=[dict(approval_id='APPROVAL-SYNTHETIC',project_id='PRJ-003',target_type='INVOICE',validation_id='VAL-SYNTHETIC',approval_status='approved',
            requested_by='FINANCE',approved_by='HUMAN-APPROVER',approved_at='2026-12-04T04:01:00Z',decided_by='HUMAN-APPROVER',decided_at='2026-12-04T04:01:00Z',
            comment=None,created_at='2026-12-04T04:00:00Z',**{k:v for k,v in ref.items() if k!='payment_snapshot_hash'})]
        ev('APPROVAL-SYNTHETIC',actor='HUMAN-APPROVER',document_reference=ref)
    ev('unresolved',complete=True,clear=True)
    ev('allocation',document_reference=ref,invoice_document_id=ref['document_version_id'],payment_id='PAY-DEPOSIT',complete=True,available_krw=500000,existing_pair=False)
    return dict(id='fixture.'+stage,namespace='isolated.synthetic.'+stage,synthetic=True,**scope,epoch=epoch,snapshot_ref=snapshot_ref,
        source_references=[],human_actors=['HUMAN-OPERATOR','HUMAN-APPROVER'],evidence=evidence,project=project,contract=contract,
        pages={op:{'FIRST':{'epoch':epoch,'data':{'items':items,'next_cursor':None}}} for op,items in [('B27',payments),('B31',invoices),('B21',approvals)]},
        documents=docs,mutations={'B30':deepcopy(original['examples']['B30']['response']['data']),'B33':second},validation=validation,faults={})


def request(bundle,workflow='draft_invoice',run_id='run.1'):
    ref=None if workflow in ('draft_invoice','contract_review','billing_review') else document(next(iter(bundle['documents'].values())))
    result=dict(schema_version='finance.input.v0.2',run_id=run_id,business_key='pending',project_id=bundle['project_id'],contract_id=bundle['contract_id'],
        workflow=workflow,mode='mock',expected_project_revision=1,invoice_reference=ref,source_references=deepcopy(bundle['source_references']),
        request_context=dict(requested_by='PM-SYNTHETIC',purpose='격리 합성 테스트',fixture_bundle_id=bundle['id'],read_epoch=bundle['epoch']),
        revision_reason='Confirmed synthetic snapshot changed' if workflow=='revise_invoice' else None,allocation_reference=None)
    if workflow=='allocation_review':
        result['allocation_reference']=dict(payment_id='PAY-DEPOSIT',invoice_target_id=ref['target_id'],invoice_document_version_id=ref['document_version_id'],allocation_evidence_ref='allocation')
    result['business_key']=request_identity(result,bundle['namespace'],bundle['snapshot_ref'])[0]
    return result
