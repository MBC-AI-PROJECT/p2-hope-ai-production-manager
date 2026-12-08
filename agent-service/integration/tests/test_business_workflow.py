from copy import deepcopy
import unittest
from integration.business import BusinessWorkflow
from integration.backend import BackendFailure
from integration.tests.test_business_handoff import make_case

class Backend:
    mode = 'mock'
    def __init__(self, case, verdict='passed'):
        self.case, self.calls, self.verdict = case, [], verdict
        pid = case['current_project']['project_id']
        self.doc = {'project_id':pid, 'document_version_id':'RETURNED-DOCUMENT-87',
            'target_id':'RETURNED-ESTIMATE-53', 'target_version':1, 'content_hash':'f'*64,
            'total_krw':73491, 'fee_bps':1000, 'tax_bps':1000, 'pricing_date':case['estimator_inputs']['pricing_date']}
    async def call(self, operation, **kw):
        self.calls.append((operation, deepcopy(kw)))
        if operation=='B04': return {'data':deepcopy(self.case['current_project'])}
        if operation=='candidateProductionPlanList': return {'data':{'items':[self.case['save_response']['data']], 'next_cursor':None}}
        if operation=='candidateProductionPlanDetail':return deepcopy(self.case['detail_response'])
        if operation=='B13':return deepcopy(self.case['rates_response'])
        if operation in ('B14','B17'):return {'data':deepcopy(self.doc)}
        if operation=='B18':return {'data':{'validation_id':'RETURNED-VAL-79','result':self.verdict,'errors':[] if self.verdict=='passed' else [{'code':'CALCULATION_INVALID'}]}}
        if operation in ('B06','B16'):return {'data':{'items':[], 'next_cursor':None}}
        raise AssertionError(operation)

class BusinessWorkflowTests(unittest.IsolatedAsyncioTestCase):
    async def test_http_boundary_pipeline_without_network(self):
        import httpx2
        import tempfile
        from pathlib import Path
        from integration.backend import CommonBackendAdapter, HTTPActivationGrant
        from integration.recovery import FileReservationLedger
        from integration.host import fixture_input
        from integration.tests.test_backend_step04 import receipt, success
        case=make_case()
        original=case['current_project']
        project=fixture_input()['project']
        project.update(project_id=original['project_id'],revision=2,status='estimating')
        case['current_project']=deepcopy(project)
        case['transition']['response']={'data':deepcopy(project)}
        case['transition']['before']={**deepcopy(project),'revision':1,'status':'planning'}
        document=receipt()
        document.update(project_id=project['project_id'],fee_bps=1000,
            pricing_date=case['estimator_inputs']['pricing_date'])
        seen=[]
        def handler(request):
            seen.append((request.method,request.url.path,request.headers['Authorization']))
            path=request.url.path
            if path.endswith('/validations'):return success({'validation_id':'VAL-BOUNDARY-9','result':'passed','errors':[]})
            if request.method=='POST':return success(document,201)
            if path.endswith('/production-plans'):return success({'items':[case['save_response']['data']],'next_cursor':None})
            if '/production-plans/' in path:return success(case['detail_response']['data'])
            if path.endswith('/rates'):return success(case['rates_response']['data'])
            if '/estimates/' in path:return success({**document,'created_at':'2026-12-07T00:00:00Z','items':[],'scope':{},'evidence_refs':[]})
            return success(project)
        grant=HTTPActivationGrant('http://boundary.invalid',frozenset({project['project_id']}),
            frozenset({'B04','B13','B17','candidateProductionPlanList','candidateProductionPlanDetail'}),
            frozenset({'B14','B18'}),'SYNTHETIC_IN_PROCESS_TEST_ONLY')
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            async with CommonBackendAdapter(base_url=grant.base_url,project_ids=grant.project_ids,
                    read_token='test-reader',agent_token='test-agent',mode='http',activation=grant,
                    recovery_ledger=FileReservationLedger(directory),transport=httpx2.MockTransport(handler)) as adapter:
                result=await BusinessWorkflow(adapter).estimate_reviewed(case,key='http-boundary')
        self.assertEqual(result['state'],'HUMAN_APPROVAL_REQUIRED',(result,seen))
        self.assertEqual(result['mode'],'in_process_http')
        self.assertEqual(sum(method=='POST' for method,_,_ in seen),2)
        self.assertTrue(all(token==('Bearer test-reader' if method=='GET' else 'Bearer test-agent') for method,_,token in seen))
    async def test_candidate_receipts_drive_estimate_validation_and_wait(self):
        self.evidence={}
        for option in ('A','B'):
            case=make_case(option);backend=Backend(case);flow=BusinessWorkflow(backend)
            result=await flow.estimate_reviewed(case,key='business-'+option)
            self.evidence[option]=result
            self.assertEqual(result['state'],'HUMAN_APPROVAL_REQUIRED',result)
            self.assertFalse(result['human_approval']['approved'])
            self.assertEqual(result['document']['document_version_id'],'RETURNED-DOCUMENT-87')
            self.assertEqual(result['document']['total_krw'],73491)
            validation=next(k for op,k in backend.calls if op=='B18')
            self.assertEqual(validation['resource_id'],'RETURNED-DOCUMENT-87')
            self.assertEqual(validation['content_hash'],'f'*64)
            self.assertFalse(any(op in ('B20','B23','B29') for op,_ in backend.calls))
    async def test_no_review_no_estimate(self):
        case=make_case();case['review_request']['decision']='rejected'
        backend=Backend(case)
        result=await BusinessWorkflow(backend).estimate_reviewed(case,key='no-review')
        self.assertEqual(result['state'],'BLOCKED')
        self.assertFalse(any(op=='B14' for op,_ in backend.calls))
    async def test_failed_validation_never_approves(self):
        case=make_case();backend=Backend(case,'failed')
        result=await BusinessWorkflow(backend).estimate_reviewed(case,key='failed-validation')
        self.assertEqual(result['state'],'BLOCKED')
        self.assertEqual(result['error'],'BACKEND_VALIDATION_FAILED')
    async def test_replay_conflict_and_unknown_do_not_repeat_write(self):
        case=make_case();backend=Backend(case);flow=BusinessWorkflow(backend)
        result=await flow.estimate_reviewed(case,key='one');calls=len(backend.calls)
        self.assertEqual(await flow.estimate_reviewed(case,key='one'),result)
        self.assertEqual(len(backend.calls),calls)
        conflict=await flow.estimate_reviewed(make_case('B'),key='one')
        self.assertEqual(conflict['error'],'IDEMPOTENCY_CONFLICT')
        class Unknown(Backend):
            async def call(self,op,**kw):
                if op=='B14':
                    self.calls.append((op,kw));raise BackendFailure('TIMEOUT',state='OUTCOME_UNKNOWN')
                return await super().call(op,**kw)
        unknown=Unknown(case);flow=BusinessWorkflow(unknown)
        first=await flow.estimate_reviewed(case,key='timeout')
        second=await flow.estimate_reviewed(case,key='timeout')
        self.assertEqual(first,second);self.assertEqual(first['state'],'OUTCOME_UNKNOWN')
        self.assertEqual(sum(op=='B14' for op,_ in unknown.calls),1)
    async def test_read_probe_records_returned_revision_without_writes(self):
        case=make_case();backend=Backend(case);project=case['current_project']
        result=await BusinessWorkflow(backend).read_project(project['project_id'],project['revision'],'2026-12-06')
        self.assertEqual(result['project_revision'],project['revision'])
        self.assertTrue(result['complete_pages'])
        self.assertTrue(all(op in ('B04','B06','B13','B16','candidateProductionPlanList') for op,_ in backend.calls))
