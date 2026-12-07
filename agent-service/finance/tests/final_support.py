"""공식 시나리오의 입력·관측·Assertion 기록용 합성 harness."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from finance.synthetic import bundle,principal,request
from finance.schema_guard import ROOT,canonical_hash,document,GuardError
from finance.mock_adapter import MockAdapter
from finance.workflow_engine import FinanceRuntime

RECORDS={}


class Harness:
    def __init__(self,case_id,test=None):
        self.case_id,self.test=case_id,test
        self.runs=[];self.assertions=[];self.probes=[];self.started=time.perf_counter()
    def check(self,label,actual,expected):
        ok=actual==expected
        self.assertions.append(dict(label=label,actual=actual,expected=expected,passed=ok))
        if not ok:raise AssertionError(f'{self.case_id}: {label}: {actual!r} != {expected!r}')
    def true(self,label,value):self.check(label,bool(value),True)
    def run(self,stage='draft',workflow='draft_invoice',change=None,edit=None,fresh=True,actor=None,transform=None):
        b=bundle(stage)
        if change:change(b)
        r=request(b,workflow)
        if edit:edit(r)
        p=actor or principal();a=MockAdapter(b,canonical_hash(b),p,fresh_synthetic_session=fresh);e=FinanceRuntime(a,p)
        if transform:
            original=a.invoke
            def invoke(req,op,**kw):return transform(op,original(req,op,**kw))
            a.invoke=invoke
        o=self.invoke(e,r,a,b)
        return b,r,a,e,o
    def invoke(self,e,r,a,b):
        before=len(a.ledger);start=time.perf_counter();o=e.run(r)
        ledger=a.ledger[before:]
        self.runs.append(dict(input=deepcopy(r),fixture_sha256=canonical_hash(b),output=deepcopy(o),tool_ledger=ledger,
            tool_counts=dict(Counter(x['operation'] for x in ledger if x['decision']!='DENIED')),
            mutation_count=sum(x['decision']=='MOCK_MUTATION' for x in ledger),seconds=time.perf_counter()-start))
        self.check('실제 업무 실행',o['actual_business_execution'],False)
        self.check('금지 Tool dispatch',sum(x['decision']!='DENIED' and x['operation'] not in ('B04','B24','B27','B31','B32','B21','B30','B33') for x in ledger),0)
        return o
    def no_mutation(self,a):self.check('Mutation 수',sum(x['decision']=='MOCK_MUTATION' for x in a.ledger),0)
    def blocked(self,o,a,code=None):
        self.true('검토 또는 거부',o.get('diagnostic_status') in ('BLOCKED','UNKNOWN','REVIEW_REQUIRED','REJECTED') or 'error' in o)
        self.no_mutation(a)
        if code:self.check('진단',o.get('blocking_issues',[{'code':o.get('error',{}).get('code')}])[0]['code'],code)
    def mutation(self,a,op,n=1):self.check(op+' 호출 수',sum(x['operation']==op and x['decision']=='MOCK_MUTATION' for x in a.ledger),n)
    def exception(self,label,fn):
        try:fn()
        except (ValueError,GuardError):self.check(label,True,True)
        else:self.check(label,False,True)
    def seal(self,status='PASS',error=None):
        method = 'FinalMatrix.test_'+self.case_id.replace('-','_') if self.case_id.startswith('FIN-') else 'DemoSession.scenario('+self.case_id.removeprefix('DEMO-')+')'
        RECORDS[self.case_id]=dict(qa_id=self.case_id,test_method=method,
            runs=self.runs,assertions=self.assertions,process_probes=self.probes,status=status,error=error,
            seconds=time.perf_counter()-self.started)


def payment(b):return b['pages']['B27']['FIRST']['data']['items'][0]
def approval(b):return b['pages']['B21']['FIRST']['data']['items'][0]
def set_paid(b,confirmed=500000,deposit=500000):
    b['contract'].update(confirmed_paid_krw=confirmed,confirmed_deposit_krw=deposit,remaining_balance_krw=1936000-confirmed)
    b['project']['contract'].update(confirmed_paid_krw=confirmed,outstanding_krw=1936000-confirmed)
def pending_deposit(b):
    payment(b)['confirmation_status']='pending';set_paid(b,0,0)
def pending_extra(b):
    p=deepcopy(payment(b));p.update(payment_id='PAY-PENDING',reference='PENDING',confirmation_status='pending')
    b['pages']['B27']['FIRST']['data']['items'].append(p)
def latest_v2(b):
    v=deepcopy(b['mutations']['B33']);b['documents'][v['document_version_id']]=v;b['pages']['B31']['FIRST']['data']['items'].append(v)
def approved_v2(b):
    v=deepcopy(b['mutations']['B33']);v['status']='approved';ref=document(v)
    b['documents']={v['document_version_id']:v};b['pages']['B31']['FIRST']['data']['items']=[v]
    for key in ('EV-VALIDATION','APPROVAL-SYNTHETIC','allocation'):
        b['evidence'][key]['document_reference']=deepcopy(ref)
    b['evidence']['allocation']['invoice_document_id']=v['document_version_id']
    b['validation']['document_reference']=deepcopy(ref)
    approval(b).update({k:v for k,v in ref.items() if k!='payment_snapshot_hash'})
def backend_error(name,source='Invoice'):
    doc=json.loads(next((ROOT/'references/official').glob('*'+source+'_EXPECTED*')).read_text(encoding='utf-8-sig'))
    return deepcopy(doc['errors'][name])
def fault(op,value):return lambda b:b['faults'].update({op:value})


def restart_probe(h):
    rows=[]
    for mode in ('before','after','latest'):
        completed=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).with_name('restart_probe.py')),mode],capture_output=True,text=True,timeout=30)
        h.check('별도 프로세스 Exit '+mode,completed.returncode,0)
        row=json.loads(completed.stdout);rows.append(row)
    h.true('각 프로세스 분리',len({r['pid'] for r in rows})==3)
    h.check('재시작 fresh session 없는 Mutation',[r['mutations'] for r in rows[1:]],[0,0])
    h.check('재시작 History proof 차단',rows[1]['code'],'RESTART_HISTORY_UNPROVEN')
    h.check('결과 유실 후 성공 추정 없음',rows[0]['state'],'OUTCOME_UNKNOWN')
    h.probes.extend(rows)
    return rows
