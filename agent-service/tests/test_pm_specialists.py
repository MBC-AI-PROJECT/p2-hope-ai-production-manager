import unittest
from copy import deepcopy
from agent_runtime import Principal, ServiceError, canonical_hash
from pm_commands.specialists import SpecialistDispatcher, TASKS
from pm_commands.router import CommandRouter
from backend_adapter import BackendAdapter
from mock_backend import MockBackend
from integration.extended_native import build_synthetic_context

class SpecialistTests(unittest.IsolatedAsyncioTestCase):
    async def test_router_missing_context_all_specialists(self):
        mock=MockBackend()
        backend=BackendAdapter(base_url='https://backend.example.invalid',read_token='offline',project_ids={mock.project_id},transport=mock.transport)
        try:
            router=CommandRouter(backend)
            principal=Principal('admin',{mock.project_id},{'pm:command','read','run'})
            for task in TASKS:
                result=await router.execute(dict(instruction_id=task,project_id=mock.project_id,
                    expected_project_revision=mock.project['revision'],command=task),principal)
                self.assertEqual(result['status'],'BLOCKED',result)
                self.assertEqual(result['errors'],['SPECIALIST_CONTEXT_NOT_CONNECTED'])
        finally: await backend.close()
    async def dispatch(self,task,payload,pid,revision,**context):
        dispatcher=SpecialistDispatcher({(pid,task):dict(project_id=pid,revision=revision,payload=payload)})
        return await dispatcher.execute(task,dict(project_id=pid,revision=revision,**context),
            Principal('specialist-test',{pid},{'read','run','finance_handoff'}),'specialist-1')
    async def test_estimator_native_and_review_gate(self):
        payload=build_synthetic_context('A')
        gate=payload['gate']
        from integration.contracts import IntegrationError
        with self.assertRaisesRegex(IntegrationError, 'ESTIMATOR_POLICY_INVALID'):
            await self.dispatch('prepare_preliminary_estimate',payload,gate['project_id'],gate['project_revision'])
        payload['context']['review']=None
        with self.assertRaises(Exception):
            await self.dispatch('prepare_preliminary_estimate',payload,gate['project_id'],gate['project_revision'])
    async def test_producer_native(self):
        from integration.host import fixture_input, IntegrationHost
        inp=fixture_input()
        context=IntegrationHost.context_for(inp)
        payload={'input':inp,'context':context}
        result=await self.dispatch('prepare_production_plan',payload,inp['project']['project_id'],
            inp['project']['revision'],project_snapshot=inp['project'])
        self.assertEqual(result['status'],'REVIEW_REQUIRED',result)
        self.assertEqual(result['native_result']['disposition'],'REVIEW_REQUIRED')
    async def test_existing_verification_and_finance_boundaries(self):
        from test_final_readonly_flow import inputs
        data=inputs(); pid=data['approved']['project']['project_id']; rev=data['approved']['project']['revision']
        result=await self.dispatch('verify_estimate',data['verification_bundle'],pid,rev)
        self.assertEqual(result['status'],'REVIEW_REQUIRED',result)
        result=await self.dispatch('check_finance_conditions',data['approved'],pid,rev)
        self.assertEqual(result['status'],'REVIEW_REQUIRED',result)
        self.assertFalse(result['business_execution'])
    async def test_negotiator_missing_foundation_fails_closed(self):
        payload=dict(request_json='{}',context_json='{}',run_context={},manifest={},synthetic_test_anchor={})
        result=await self.dispatch('analyze_client_response',payload,'PRJ-001',1)
        self.assertEqual(result['status'],'BLOCKED',result)
        self.assertFalse(result['native_result']['execution_authorized'])
    async def test_cross_project_embedded_payload(self):
        with self.assertRaises(ServiceError):
            await self.dispatch('check_finance_conditions',{'project':{'project_id':'OTHER'}},'PRJ-001',1)
    async def test_negotiator_existing_trust_context(self):
        import json
        from pathlib import Path
        root=Path(__file__).resolve().parents[1]/'negotiator'
        data=json.loads((root/'demo/A.input.json').read_text(encoding='utf-8-sig'))
        config=json.loads((root/'demo/config.json').read_text(encoding='utf-8-sig'))
        payload=dict(request_json=json.dumps(data['request']),context_json=json.dumps(data['context']),
            run_context=data['run_context'],manifest=config['manifest'],synthetic_test_anchor=config['anchor'])
        pid=data['context']['project_id']
        result=await self.dispatch('analyze_client_response',payload,pid,1)
        self.assertEqual(result['status'],'REVIEW_REQUIRED',result)
        self.assertEqual(result['native_result']['outcome'],'ANALYZED')
        self.assertFalse(result['native_result']['execution_authorized'])
        payload['synthetic_test_anchor']['approved_manifest_hash']='0'*64
        result=await self.dispatch('analyze_client_response',payload,pid,1)
        self.assertEqual(result['status'],'BLOCKED')
