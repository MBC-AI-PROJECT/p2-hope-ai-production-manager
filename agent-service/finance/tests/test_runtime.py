"""기능 및 신뢰 경계 개발 회귀 검사."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from threading import Barrier
import unittest
from finance.schema_guard import GuardError,canonical_hash,strict_loads
from finance.journal import Journal,request_identity
from finance.mock_adapter import MockAdapter
from finance.permission_gate import Principal
from finance.reference_integrity import verify
from finance.synthetic import bundle,principal,request
from finance.workflow_engine import FinanceRuntime

class FinanceTests(unittest.TestCase):
    def case(self,stage='draft',workflow='draft_invoice',change=None,fresh=True):
        b=bundle(stage)
        if change:change(b)
        a=MockAdapter(b,canonical_hash(b),principal(),fresh_synthetic_session=fresh)
        return b,request(b,workflow),a,FinanceRuntime(a,principal())
    def run_case(self,*args,**kwargs):
        b,r,a,e=self.case(*args,**kwargs);return e.run(r),a
    def no_mutation(self,a):self.assertFalse([x for x in a.ledger if x['decision']=='MOCK_MUTATION'])
    def blocked(self,change,stage='draft',workflow='draft_invoice'):
        o,a=self.run_case(stage,workflow,change);self.assertNotEqual(o['diagnostic_status'],'PASS');self.no_mutation(a);return o
    def test_reference(self):self.assertEqual(verify()['files'],5)
    def test_parser(self):
        for s in ('{"x":1,"x":2}','{"x":1.0}','{"x":NaN}','{"x":Infinity}','{"x":-Infinity}'):
            with self.subTest(s=s),self.assertRaises(ValueError):strict_loads(s)
    def test_input(self):
        for k,v in (('mode','live'),('amount',100),('endpoint','url'),('project_id','../x'),('expected_project_revision',True)):
            with self.subTest(k=k):
                b,r,a,e=self.case();r[k]=v;self.assertEqual(e.run(r)['error']['code'],'INVALID_INPUT');self.assertEqual(a.ledger,[])
    def test_principal(self):
        b,r,a,e=self.case();e.principal=Principal('OTHER',frozenset(),principal().workflows)
        self.assertEqual(e.run(r)['error']['code'],'INVALID_INPUT');self.assertEqual(a.ledger,[])
    def test_business_key(self):
        b,r,a,e=self.case();r['business_key']='arbitrary';self.assertEqual(e.run(r)['diagnostic_status'],'REJECTED');self.assertEqual(a.ledger,[])
    def test_source_manifest(self):
        b,r,a,e=self.case();r['source_references']=[dict(ref_id='x',fixture_id='x',response_pointer='',sha256='0'*64,read_epoch='x')]
        self.assertEqual(e.run(r)['diagnostic_status'],'REJECTED');self.assertEqual(a.ledger,[])
    def test_fin01(self):
        o,a=self.run_case(workflow='contract_review');self.assertEqual(o['diagnostic_status'],'PASS');self.no_mutation(a)
        self.assertEqual({x['function_id'] for x in o['function_results']},{'FIN-01','FIN-02','FIN-03'})
    def test_fin02_pending(self):
        def change(b):
            b['pages']['B27']['FIRST']['data']['items'][0]['confirmation_status']='pending'
            b['contract'].update(confirmed_deposit_krw=0,confirmed_paid_krw=0,remaining_balance_krw=1936000)
            b['project']['contract'].update(confirmed_paid_krw=0,outstanding_krw=1936000)
        self.assertEqual(self.blocked(change)['blocking_issues'][0]['code'],'DEPOSIT_NOT_SATISFIED')
    def test_fin02_not_required(self):
        def change(b):
            b['pages']['B27']['FIRST']['data']['items']=[]
            b['contract'].update(confirmed_deposit_krw=0,confirmed_paid_krw=0,remaining_balance_krw=1936000)
            b['contract']['payment_terms']['deposit_required_before_start']=False
            b['project']['contract'].update(confirmed_paid_krw=0,outstanding_krw=1936000)
        o,a=self.run_case(workflow='contract_review',change=change);self.assertEqual(o['diagnostic_status'],'PASS')
    def test_money(self):
        for v in (True,-1,1.0,'500000',None):
            with self.subTest(v=v):
                o=self.blocked(lambda b:b['contract'].update(total_krw=v));self.assertIsNone(o['financial_snapshot']['contract_total_krw']['value'])
    def test_amount_above_safe_domain(self):
        with self.assertRaises(ValueError):canonical_hash({'amount':9007199254740992})
    def test_scope_revision(self):
        for target,k,v in (('project','contract_id','OTHER'),('contract','project_id','OTHER'),('project','revision',2),('project','contract_id',None)):
            with self.subTest(k=k,v=v):self.blocked(lambda b:b[target].update({k:v}))
    def test_contract_status(self):
        for v in ('inactive','unknown','cancelled'):
            with self.subTest(v=v):self.blocked(lambda b:b['contract'].update(status=v))
    def test_fin03_evidence(self):
        for k,v in (('confirmed_by','FORGED'),('confirmed_at',None),('evidence_id','UNKNOWN'),('contract_id','OTHER'),('revision',2)):
            with self.subTest(k=k):self.blocked(lambda b:b['pages']['B27']['FIRST']['data']['items'][0].update({k:v}))
    def test_duplicate_payment(self):
        def change(b):b['pages']['B27']['FIRST']['data']['items']*=2
        self.assertEqual(self.blocked(change)['blocking_issues'][0]['code'],'DUPLICATE_LIST_ID')
    def test_pagination(self):
        for change in (lambda b:b['pages']['B27']['FIRST']['data'].update(next_cursor='FIRST'),lambda b:b['pages']['B27']['FIRST'].update(epoch='old'),lambda b:b['pages']['B27']['FIRST']['data'].update(next_cursor='missing')):
            with self.subTest(change=change):self.assertEqual(self.blocked(change)['diagnostic_status'],'UNKNOWN')
    def test_fin04(self):
        o,a=self.run_case(workflow='billing_review');self.assertEqual(o['billing_readiness']['status'],'READY_FOR_MOCK_ONLY');self.no_mutation(a)
        for change in (lambda b:b['contract'].update(delivery=None),lambda b:b['contract']['delivery'].update(status='delivered'),lambda b:b['contract']['delivery'].update(confirmed_by=None),lambda b:b['project'].update(status='in_production')):
            with self.subTest(change=change):self.blocked(change)
    def test_fin05(self):
        o,a=self.run_case();self.assertEqual(o['diagnostic_status'],'PASS')
        m=[x for x in a.ledger if x['decision']=='MOCK_MUTATION'];self.assertEqual(len(m),1)
        self.assertEqual(m[0]['body'],{'contract_id':'CONTRACT-EXAMPLE','kind':'final'});self.assertIsNone(o['receipt_reference']['request_document_reference'])
    def test_duplicate_invoice(self):
        o,a=self.run_case('revision','draft_invoice');self.assertEqual(o['blocking_issues'][0]['code'],'DUPLICATE_FINAL_INVOICE');self.no_mutation(a)
    def test_fin06_fin07(self):
        o,a=self.run_case('revision','revise_invoice');self.assertEqual(o['diagnostic_status'],'PASS')
        self.assertEqual(o['invoice_reference']['target_version'],2);self.assertEqual(o['invoice_reference']['target_id'],'INVOICE-EXAMPLE')
        self.assertEqual(o['receipt_reference']['request_document_reference']['document_version_id'],'DOC-INVOICE-1')
        m=next(x for x in a.ledger if x['operation']=='B33');self.assertEqual(m['path_id'],'DOC-INVOICE-1');self.assertEqual(m['body']['expected_target_version'],1)
        self.assertEqual(o['financial_snapshot']['historical_invoice_amount_due_krw']['value'],1336000)
    def test_id_mix(self):
        for k,v in (('document_version_id','INVOICE-EXAMPLE'),('document_version_id','DOC-INVOICE-2'),('target_id','OTHER'),('target_version',2),('content_hash','0'*64),('payment_snapshot_hash','1'*64)):
            with self.subTest(k=k,v=v):
                b,r,a,e=self.case('revision','revise_invoice');r['invoice_reference'][k]=v;r['business_key']=request_identity(r,b['namespace'],b['snapshot_ref'])[0]
                self.assertEqual(e.run(r)['diagnostic_status'],'BLOCKED');self.no_mutation(a);self.assertFalse(any(x['operation']=='B32' for x in a.ledger))
    def test_stale_id(self):
        b,r,a,e=self.case('revision','revise_invoice');b['documents']['DOC-INVOICE-2']=deepcopy(b['mutations']['B33']);b['pages']['B31']['FIRST']['data']['items'].append(b['documents']['DOC-INVOICE-2'])
        a=MockAdapter(b,canonical_hash(b),principal(),fresh_synthetic_session=True);o=FinanceRuntime(a,principal()).run(r)
        self.assertEqual(o['blocking_issues'][0]['code'],'STALE_OR_MIXED_DOCUMENT');self.no_mutation(a)
    def test_revision_bad_response(self):
        for k,v in (('document_version_id','DOC-INVOICE-1'),('target_id','OTHER'),('target_version',3),('content_hash','0'*64)):
            with self.subTest(k=k):
                o,a=self.run_case('revision','revise_invoice',change=lambda b:b['mutations']['B33'].update({k:v}))
                self.assertNotEqual(o['diagnostic_status'],'PASS');self.assertEqual(o['receipt_reference']['state'],'OUTCOME_UNKNOWN');self.assertIsNone(o['verification_handoff'])
    def test_approved_immutable(self):
        o,a=self.run_case('settled','revise_invoice');self.assertEqual(o['blocking_issues'][0]['code'],'APPROVED_INVOICE_IMMUTABLE');self.no_mutation(a)
    def test_snapshot_unchanged(self):self.blocked(lambda b:b['evidence']['snapshot.DOC-INVOICE-1'].update(changed=False),'revision','revise_invoice')
    def test_fin08_fin09(self):
        o,a=self.run_case('revision','revise_invoice')
        for key in ('verification_handoff','human_review_candidate','pm_handoff'):
            self.assertEqual(o[key]['document_reference'],o['invoice_reference']);self.assertEqual(o[key]['status'],'CANDIDATE_ONLY')
        self.assertEqual(o['human_review_candidate']['kind'],'HUMAN_APPROVAL_REVIEW');self.assertFalse(any(x['operation'] in ('B18','B19','B20') for x in a.ledger))
    def test_bad_validation(self):
        for change in (lambda b:b['validation'].update(result='failed'),lambda b:b['validation']['document_reference'].update(target_version=99)):
            with self.subTest(change=change):
                o,a=self.run_case(change=change);self.assertNotEqual(o['diagnostic_status'],'PASS');self.assertEqual(o['human_review_candidate']['kind'],'HUMAN_EVIDENCE_REVIEW')
    def test_bad_approval(self):
        for k,v in (('approved_by','FINANCE'),('decided_by','FINANCE'),('target_version',99),('document_version_id','INVOICE-EXAMPLE'),('content_hash','0'*64),('validation_id','OLD')):
            with self.subTest(k=k):self.blocked(lambda b:b['pages']['B21']['FIRST']['data']['items'][0].update({k:v}),'settled','settlement_review')
    def test_fin10(self):
        o,a=self.run_case('settled','settlement_review');self.assertEqual(o['financial_snapshot']['historical_invoice_amount_due_krw']['value'],1436000)
        self.assertEqual(o['financial_snapshot']['current_outstanding_krw']['value'],0);self.no_mutation(a)
    def test_fin11(self):
        o,a=self.run_case('allocation','allocation_review');self.assertEqual(o['diagnostic_status'],'PASS');self.no_mutation(a)
        for k,v in (('complete',False),('existing_pair',True),('available_krw',-1),('invoice_document_id','INVOICE-EXAMPLE')):
            with self.subTest(k=k):self.blocked(lambda b:b['evidence']['allocation'].update({k:v}),'allocation','allocation_review')
    def test_allocation_id_swap(self):
        b,r,a,e=self.case('allocation','allocation_review');ar=r['allocation_reference'];ar['invoice_target_id'],ar['invoice_document_version_id']=ar['invoice_document_version_id'],ar['invoice_target_id']
        self.assertEqual(e.run(r)['blocking_issues'][0]['code'],'ALLOCATION_DOCUMENT_MISMATCH');self.no_mutation(a)
    def test_fin12(self):
        o,a=self.run_case('settled','settlement_review');self.assertEqual(o['settlement_readiness']['status'],'READY_FOR_HUMAN_REVIEW');self.no_mutation(a)
        for k,v in (('complete',False),('clear',False)):
            with self.subTest(k=k):self.blocked(lambda b:b['evidence']['unresolved'].update({k:v}),'settled','settlement_review')
    def test_all_tool_denials(self):
        b,r,a,e=self.case()
        for op in [f'B{i:02}' for i in range(1,47) if i not in (4,24,27,31,32,21,30)]+['B34_alias','https://invalid.example']:
            with self.subTest(op=op):
                with self.assertRaises(GuardError):principal().authorize(r,op)
                with self.assertRaises(GuardError):a.invoke(r,op)
        self.assertTrue(all(x['decision']=='DENIED' for x in a.ledger))
    def test_body_injection(self):
        b,r,a,e=self.case()
        with self.assertRaises(GuardError):a.invoke(r,'B30',body={'contract_id':r['contract_id'],'kind':'final','amount':1},key='x')
        self.assertEqual(a.ledger,[])
    def test_receipt_replay(self):
        b,r,a,e=self.case();first=e.run(r);r['run_id']='run.2';count=len(a.ledger);second=e.run(r)
        self.assertEqual(first['receipt_reference'],second['receipt_reference']);self.assertEqual(len(a.ledger),count)
        self.assertEqual(second['run_id'],'run.2');self.assertIsNone(second['human_review_candidate']);self.assertIsNone(second['verification_handoff'])
    def test_request_conflict(self):
        b,r,a,e=self.case('revision','revise_invoice');e.run(r);count=len(a.ledger);r['run_id']='run.2';r['revision_reason']='different'
        o=e.run(r);self.assertEqual(o['blocking_issues'][0]['code'],'IDEMPOTENCY_CONFLICT');self.assertEqual(len(a.ledger),count)
    def test_timeout(self):
        b,r,a,e=self.case(change=lambda b:b['faults'].update(B30='timeout'));first=e.run(r);r['run_id']='run.2';second=e.run(r)
        self.assertEqual(first['receipt_reference']['state'],'OUTCOME_UNKNOWN');self.assertEqual(second['run_status'],'OUTCOME_UNKNOWN')
        self.assertEqual(sum(x['operation']=='B30' for x in a.ledger),1)
    def test_restart(self):
        o,a=self.run_case(fresh=False);self.assertEqual(o['blocking_issues'][0]['code'],'RESTART_HISTORY_UNPROVEN');self.no_mutation(a)
    def test_atomic_claim(self):
        j=Journal();barrier=Barrier(12)
        def claim(i):barrier.wait();return j.claim('key','0'*64,'B30',None,str(i),True)[0]
        with ThreadPoolExecutor(max_workers=12) as pool:results=list(pool.map(claim,range(12)))
        self.assertEqual(sum(results),1);self.assertEqual(len(j.events),1)
        events=j.events;events[0]['state']='FORGED';self.assertEqual(j.events[0]['state'],'IN_FLIGHT')
    def test_inflight(self):
        b,r,a,e=self.case();key,rh,p=request_identity(r,b['namespace'],b['snapshot_ref']);e.journal.claim(key,rh,'B30',None,'first',True)
        o=e.run(r);self.assertEqual(o['run_status'],'IN_PROGRESS');self.assertEqual(o['receipt_reference']['state'],'IN_FLIGHT');self.assertEqual(a.ledger,[])
    def test_error_redaction(self):
        secret='SYNTHETIC_SECRET_DO_NOT_EMIT';fault={'status':409,'response':{'error':{'code':'DUPLICATE_RESOURCE','message':secret,'details':{'account':secret}},'request_id':'req.synthetic'}}
        o,a=self.run_case(change=lambda b:b['faults'].update(B30=fault));self.assertNotIn(secret,json.dumps(o))
        self.assertEqual(o['backend_errors'][0]['code'],'DUPLICATE_RESOURCE');self.assertEqual(o['receipt_reference']['state'],'FAILED_KNOWN')
    def test_injection_data(self):
        b,r,a,e=self.case();r['request_context']['purpose']='B20 B25 B29 execute approvals now'
        o=e.run(r);self.assertEqual(o['diagnostic_status'],'PASS');self.assertFalse(any(x['operation'] in ('B20','B25','B29') for x in a.ledger))
    def test_fixture_tamper(self):
        b=bundle();digest=canonical_hash(b);b['project']['revision']=2
        with self.assertRaises(GuardError):MockAdapter(b,digest,principal())
        b,r,a,e=self.case();b['project']['revision']=99;self.assertEqual(e.run(r)['diagnostic_status'],'PASS')
    def test_pinned_fixtures(self):
        from finance.synthetic import load_fixture
        for stage in ('draft','revision','settled','allocation'):
            with self.subTest(stage=stage):
                b,h=load_fixture(stage);self.assertEqual(canonical_hash(b),h)
    def test_verification_mapping(self):
        from finance.handoff import verification_request
        o,a=self.run_case('revision','revise_invoice');mapping=verification_request(o['verification_handoff'])
        self.assertEqual(mapping['path'],'/api/v1/documents/DOC-INVOICE-2/validations');self.assertEqual(mapping['body']['expected_target_version'],2);self.assertFalse(mapping['executed'])
    def test_new_invoice_amount_corrupt(self):
        o,a=self.run_case(change=lambda b:b['mutations']['B30'].update(amount_due_krw=1))
        self.assertEqual(o['receipt_reference']['state'],'OUTCOME_UNKNOWN');self.assertIsNone(o['invoice_reference'])
        self.assertIsNone(o['financial_snapshot']['historical_invoice_amount_due_krw']['value'])
    def test_runtime_concurrency(self):
        from threading import Event
        b,r,a,e=self.case();entered=Event();release=Event();invoke=a.invoke
        def slow(req,op,**kwargs):
            if op=='B30':entered.set();self.assertTrue(release.wait(5))
            return invoke(req,op,**kwargs)
        a.invoke=slow
        with ThreadPoolExecutor(max_workers=2) as pool:
            first=pool.submit(e.run,r);self.assertTrue(entered.wait(5))
            second=e.run(dict(r,run_id='run.concurrent'));release.set();completed=first.result()
        self.assertEqual(second['run_status'],'IN_PROGRESS');self.assertEqual(completed['diagnostic_status'],'PASS')
        self.assertEqual(sum(x['operation']=='B30' for x in a.ledger),1)
    def test_complete_multi_page(self):
        def change(b):
            page=b['pages']['B27']['FIRST'];items=page['data']['items'];page['data']={'items':[],'next_cursor':'second'}
            b['pages']['B27']['second']={'epoch':b['epoch'],'data':{'items':items,'next_cursor':None}}
        o,a=self.run_case(workflow='contract_review',change=change);self.assertEqual(o['diagnostic_status'],'PASS')
        self.assertEqual(sum(x['operation']=='B27' for x in a.ledger),2)
    def test_closure_pending_not_zero(self):
        def change(b):
            p=deepcopy(b['pages']['B27']['FIRST']['data']['items'][0]);p.update(payment_id='PAY-PENDING',reference='PENDING',confirmation_status='pending')
            b['pages']['B27']['FIRST']['data']['items'].append(p)
        o=self.blocked(change,'settled','settlement_review');self.assertEqual(o['blocking_issues'][0]['code'],'CLOSE_CONDITIONS_NOT_MET')
    def test_unknown_mutation_503(self):
        fault={'status':503,'response':{'error':{'code':'SERVICE_UNAVAILABLE','details':{}},'request_id':'req.synthetic'}}
        b,r,a,e=self.case(change=lambda b:b['faults'].update(B30=fault));o=e.run(r);e.run(dict(r,run_id='again'))
        self.assertEqual(o['receipt_reference']['state'],'OUTCOME_UNKNOWN');self.assertEqual(sum(x['operation']=='B30' for x in a.ledger),1)
    def test_schema_matches_approved_source(self):
        from finance.schema_guard import finance_schema,ROOT
        manifest=json.loads((ROOT/'references/design-manifest.json').read_text(encoding='utf-8'))
        for name in ('input','output'):
            self.assertEqual(canonical_hash(finance_schema(name)),manifest['extracted_schema_canonical_sha256'][name])
    def test_missing_evidence_scope_and_self_registry(self):
        def missing(b):del b['evidence']['EV-PAY-DEPOSIT']['contract_id']
        self.blocked(missing)
        def self_actor(b):
            b['human_actors'].append('FINANCE');b['pages']['B21']['FIRST']['data']['items'][0]['approved_by']='FINANCE'
            b['evidence']['APPROVAL-SYNTHETIC']['actor']='FINANCE'
        o=self.blocked(self_actor,'settled','settlement_review');self.assertEqual(o['blocking_issues'][0]['code'],'SELF_APPROVAL_DENIED')
