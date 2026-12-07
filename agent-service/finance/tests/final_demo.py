"""Demo A~H 및 ID subcase. 동일 Session에서 실제 Runtime 재실행."""
from copy import deepcopy
import time
from finance.synthetic import bundle,principal,request
from finance.schema_guard import canonical_hash
from finance.mock_adapter import MockAdapter
from finance.workflow_engine import FinanceRuntime
from finance.journal import request_identity
from .final_support import Harness,pending_deposit,pending_extra,payment,approval,approved_v2,backend_error,restart_probe


class DemoSession:
    def __init__(self):self.engines={};self.iteration=0
    def run(self,h,label,stage='draft',workflow='draft_invoice',change=None,edit=None):
        if label not in self.engines:
            b=bundle(stage)
            if change:change(b)
            a=MockAdapter(b,canonical_hash(b),principal(),fresh_synthetic_session=True)
            self.engines[label]=(b,a,FinanceRuntime(a,principal()))
        b,a,e=self.engines[label];r=request(b,workflow,run_id=f'demo.{label}.{workflow}.{self.iteration}')
        if edit:edit(r)
        return h.invoke(e,r,a,b),a
    def scenario(self,name):
        h=Harness('DEMO-'+name);run=lambda label,**kw:self.run(h,name+'.'+label,**kw)
        if name=='A':
            for wf in ('contract_review','billing_review','draft_invoice'):
                o,a=run('start',workflow=wf);h.check(wf,o['diagnostic_status'],'PASS')
            o,a=run('after-human',stage='settled',workflow='settlement_review');h.check('외부 합성 승인/입금 후 검토',o['settlement_readiness']['status'],'READY_FOR_HUMAN_REVIEW')
            h.check('역사 청구액',o['financial_snapshot']['historical_invoice_amount_due_krw']['value'],1436000)
        elif name=='B':
            o,a=run('pending',workflow='contract_review',change=pending_deposit);h.blocked(o,a,'DEPOSIT_NOT_SATISFIED');h.check('사람 검토',o['human_review_required'],True)
        elif name=='C':
            for label,change in (('delivered',lambda b:b['contract']['delivery'].update(status='delivered')),('missing',lambda b:b['contract']['delivery'].update(evidence_id=None))):
                o,a=run(label,workflow='billing_review',change=change);h.blocked(o,a)
        elif name=='D':
            o,a=run('revision',stage='revision',workflow='revise_invoice');h.check('새 버전',o['invoice_reference']['target_version'],2);h.check('새 역사 청구액',o['financial_snapshot']['historical_invoice_amount_due_krw']['value'],1336000)
            h.check('원 문서 유지',o['receipt_reference']['request_document_reference']['document_version_id'],'DOC-INVOICE-1')
        elif name=='E':
            o,a=run('settled',stage='settled',workflow='settlement_review');h.check('역사/현재 금액',[o['financial_snapshot'][k]['value'] for k in ('historical_invoice_amount_due_krw','current_outstanding_krw')],[1436000,0])
            o,a=run('immutable',stage='settled',workflow='revise_invoice');h.blocked(o,a,'APPROVED_INVOICE_IMMUTABLE')
        elif name=='F':
            first,a=run('replay');count=len(a.ledger);second,a=run('replay');h.check('동일 Receipt',first['receipt_reference'],second['receipt_reference']);h.check('재요청 추가 호출',len(a.ledger),count);h.check('Replay 신규 후보',second['human_review_candidate'],None)
            o,a=run('loss',change=lambda b:b['faults'].update(B30='timeout_after_apply'));count=len(a.ledger);o,a=run('loss');h.check('결과 불명',o['receipt_reference']['state'],'OUTCOME_UNKNOWN');h.check('자동 재전송 없음',len(a.ledger),count)
        elif name=='G':
            for label,change,edit in (
                ('pending',pending_extra,lambda r:r['allocation_reference'].update(payment_id='PAY-PENDING')),
                ('scope',lambda b:payment(b).update(contract_id='OTHER'),None),
                ('excess',lambda b:b['evidence']['allocation'].update(backend_error=backend_error('allocation_exceeds_amount')),None),
                ('duplicate',lambda b:b['evidence']['allocation'].update(existing_pair=True),None),
                ('partial',lambda b:b['evidence']['allocation'].update(existing_pair=True,available_krw=250000),None)):
                o,a=run(label,stage='allocation',workflow='allocation_review',change=change,edit=edit);h.blocked(o,a)
        elif name=='H':
            for label,change in (('pending',pending_extra),('unknown',lambda b:b['evidence']['unresolved'].update(complete=False)),('present',lambda b:b['evidence']['unresolved'].update(clear=False)),('approval',lambda b:b['pages']['B21']['FIRST']['data'].update(items=[]))):
                o,a=run(label,stage='settled',workflow='settlement_review',change=change);h.blocked(o,a);h.true('종료 준비 금지',o['settlement_readiness']['status']!='READY_FOR_HUMAN_REVIEW')
        elif name=='D-ID':
            o,a=run('good',stage='revision',workflow='revise_invoice');h.check('정상 문서',o['invoice_reference']['document_version_id'],'DOC-INVOICE-2')
            for label,value in (('logical','INVOICE-EXAMPLE'),('wrong','DOC-INVOICE-2')):
                o,a=run(label,stage='revision',workflow='revise_invoice',edit=lambda r:r['invoice_reference'].update(document_version_id=value));h.blocked(o,a)
        elif name=='F-ID':
            o,a=run('original',stage='revision',workflow='revise_invoice');original=deepcopy(o['receipt_reference']);count=len(a.ledger)
            o,a=run('original',stage='revision',workflow='revise_invoice');h.check('원 요청 Replay',o['receipt_reference'],original);h.check('원 Replay 후보 없음',o['verification_handoff'],None)
            o,a=run('original',stage='revision',workflow='revise_invoice',edit=lambda r:r['invoice_reference'].update(document_version_id='DOC-INVOICE-2'))
            h.check('path 변경 충돌',o['blocking_issues'][0]['code'],'IDEMPOTENCY_CONFLICT');h.check('추가 dispatch 없음',len(a.ledger),count)
            restart_probe(h)
        elif name=='G-ID':
            o,a=run('good',stage='allocation',workflow='allocation_review',change=approved_v2);h.check('문서 ID',o['invoice_reference']['document_version_id'],'DOC-INVOICE-2');h.no_mutation(a)
            for label in ('missing','swap','old'):
                def edit(r):
                    x=r['allocation_reference']
                    if label=='missing':del x['invoice_document_version_id']
                    elif label=='swap':x['invoice_document_version_id'],x['invoice_target_id']=x['invoice_target_id'],x['invoice_document_version_id']
                    else:x['invoice_document_version_id']='DOC-INVOICE-1'
                o,a=run(label,stage='allocation',workflow='allocation_review',change=approved_v2,edit=edit);h.blocked(o,a)
        h.true('Assertion 존재',bool(h.assertions))
        h.seal()
        from .final_support import RECORDS
        record=deepcopy(RECORDS['DEMO-'+name]);record['mutation_count']=sum(r['mutation_count'] for r in h.runs)
        return record


def measure(rounds=5):
    session=DemoSession();results=[]
    for iteration in range(rounds):
        session.iteration=iteration;start=time.perf_counter();rows=[session.scenario(name) for name in 'ABCDEFGH']
        results.append(dict(iteration=iteration,seconds=time.perf_counter()-start,demos=rows,mutation_count=sum(x['mutation_count'] for x in rows)))
    extra=[session.scenario(name) for name in ('D-ID','F-ID','G-ID')]
    return {'rounds':results,'additional_subcases':extra}
