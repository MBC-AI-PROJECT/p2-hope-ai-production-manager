"""Targeted malformed-upstream tests. No DB, network or model provider calls."""
import asyncio
from copy import deepcopy
import json
import secrets
import unittest

import httpx2
from agent_runtime import ServiceError
from pm_commands.office_app import create_office_mock_app
from pm_commands.office_bridge import OfficeBackendBridge, VerifiedOfficeActor


class OfficeResponseTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        token, key = secrets.token_urlsafe(40), secrets.token_bytes(48)
        self.app = create_office_mock_app(token, key)
        async def actor(scope): return VerifiedOfficeActor('response-test-admin', 'ADMIN')
        async def access(actor, pid): return pid == 'OFFICE-PRJ-001'
        self.bridge = OfficeBackendBridge(service_token=token, signing_key=key, resolve_actor=actor,
            authorize_project=access, transport=httpx2.ASGITransport(app=self.app))
        self.request = dict(instruction_id='response-test-1', project_id='OFFICE-PRJ-001',
            message_id='OFFICE-MSG-002', expected_project_revision=3, command='analyze_inquiry')
        _, self.accepted = await self.bridge.submit({}, self.request, 'response-key')
        self.rid = self.accepted['data']['run_id']
        await asyncio.gather(*list(self.app.tasks))
        _, self.completed = await self.bridge.poll({}, self.request['project_id'], self.rid)

    async def asyncTearDown(self):
        await self.bridge.close()
        await self.app.close()

    async def inject(self, payload, *, method='GET', status=None, raw=None):
        status = status or (202 if method == 'POST' else 200)
        self.bridge.client._transport = httpx2.MockTransport(lambda req:
            httpx2.Response(status, **({'content':raw} if raw is not None else {'json':payload})))
        if method == 'POST': return await self.bridge.submit({}, self.request, 'response-key')
        return await self.bridge.poll({}, self.request['project_id'], self.rid)

    async def reject(self, payload, **kwargs):
        with self.assertRaises(ServiceError) as e:
            await self.inject(payload, **kwargs)
        self.assertEqual(e.exception.http_status, 502)
        self.assertIn(e.exception.code, {'AGENT_INVALID_RESPONSE', 'AGENT_RESPONSE_MISMATCH'})

    async def test_normal_acceptance_report_and_completed_post_replay(self):
        for payload, method in ((self.accepted,'POST'), (self.completed,'GET')):
            self.assertEqual((await self.inject(payload, method=method))[1], payload)
        completed_acceptance = deepcopy(self.completed)
        del completed_acceptance['data']['report']; del completed_acceptance['data']['error']
        self.assertEqual((await self.inject(completed_acceptance, method='POST'))[0],202)

    async def test_qa17_approved_sent_reproduction(self):
        p=deepcopy(self.completed)
        p['data'].update(status='APPROVED', human_review_required=False)
        p['data']['report'].update(status='APPROVED', human_review_required=False,
            approval='APPROVED', customer_delivery='SENT', writes_performed=True)
        await self.reject(p)

    async def test_safety_fields_individually_rejected(self):
        for key,value in [('approval','APPROVED'),('customer_delivery','SENT'),
                          ('human_review_required',False),('writes_performed',True)]:
            with self.subTest(key=key):
                p=deepcopy(self.completed); p['data']['report'][key]=value
                await self.reject(p)

    async def test_missing_required_fields_and_wrong_types(self):
        for level in ('data','report'):
            baseline=self.completed['data'] if level=='data' else self.completed['data']['report']
            fields=('project_id','message_id','instruction_id','run_id','project_revision','status','source','human_review_required')
            for field in fields:
                for mutation in ('missing','wrong_type'):
                    with self.subTest(level=level,field=field,mutation=mutation):
                        p=deepcopy(self.completed); target=p['data'] if level=='data' else p['data']['report']
                        if mutation=='missing': del target[field]
                        else: target[field]=[]
                        await self.reject(p)
        for field in ('approval','provenance','execution','llm_called'):
            p=deepcopy(self.completed); del p['data']['report'][field]
            await self.reject(p)

    async def test_ids_bound_in_report_and_context(self):
        for field,value in [('project_id','OTHER'),('message_id','OTHER'),('instruction_id','OTHER'),
                            ('run_id','pmhttp_'+'0'*32),('project_revision',4)]:
            for level in ('data','report'):
                with self.subTest(field=field,level=level):
                    p=deepcopy(self.completed); target=p['data'] if level=='data' else p['data']['report']
                    target[field]=value; await self.reject(p)
        for field,value in [('project_id','OTHER'),('revision',4),('selected_message_id','OTHER')]:
            p=deepcopy(self.completed);p['data']['report']['context'][field]=value
            await self.reject(p)
        p=deepcopy(self.completed);p['data']['poll_path']='/agent/v1/pm/runs/OTHER'
        await self.reject(p)

    async def test_state_report_inconsistency(self):
        for status in ('QUEUED','RUNNING','BLOCKED','UNSUPPORTED','OUTCOME_UNKNOWN','SENT'):
            with self.subTest(status=status):
                p=deepcopy(self.completed);p['data']['status']=status;await self.reject(p)
        for field in ('report','error'):
            p=deepcopy(self.completed);del p['data'][field];await self.reject(p)
        p=deepcopy(self.completed);p['data']['report']=None;await self.reject(p)
        p=deepcopy(self.completed);p['data']['error']='INTERNAL_ERROR';await self.reject(p)
        p=deepcopy(self.completed);p['data']['report']['errors']=['AGENT_FAILED'];await self.reject(p)

    async def test_pending_and_worker_failure_states_remain_valid(self):
        for status,error in [('QUEUED',None),('RUNNING',None),('BLOCKED','INTERNAL_ERROR'),('OUTCOME_UNKNOWN','EXECUTION_INTERRUPTED')]:
            p=deepcopy(self.completed);p['data'].update(status=status,report=None,error=error)
            self.assertEqual((await self.inject(p))[1],p)
        p=deepcopy(self.completed);p['data'].update(status='BLOCKED',report=None,error=None)
        await self.reject(p)

    async def test_execution_mode_is_host_selected(self):
        for mode in ('fixture_replay','openai_sdk_mock','openai_live','invented','not_executed'):
            p=deepcopy(self.completed);p['data']['source']=mode;p['data']['report']['source']=mode
            await self.reject(p)
        for key,value in [('source','openai_live'),('provider_requests',True),('provider_requests',1),('provider_requests',-1)]:
            p=deepcopy(self.completed);p['data']['report']['execution'][key]=value;await self.reject(p)
        p=deepcopy(self.completed);p['data']['report']['llm_called']=True;await self.reject(p)
        for key,value in [('model','openai_live'),('fixture_result_replay',True),('input',None),('execution','arbitrary_tool')]:
            p=deepcopy(self.completed);p['data']['report']['provenance'][key]=value;await self.reject(p)

    async def test_host_configured_fixture_and_sdk_mock_provenance(self):
        for mode in ('fixture_replay','openai_sdk_mock'):
            self.bridge.execution_mode=mode
            p=deepcopy(self.completed);p['data']['source']=mode;r=p['data']['report'];r['source']=mode
            r['provenance'].update(model=mode,fixture_result_replay=mode=='fixture_replay')
            r['execution'].update(source=mode,provider_requests=0 if mode=='fixture_replay' else 1)
            self.assertEqual((await self.inject(p))[1],p)

    async def test_evidence_and_internal_draft_binding(self):
        for field in ('message_ids','source_message_ids'):
            p=deepcopy(self.completed);p['data']['report'][field]=['OTHER'];await self.reject(p)
        p=deepcopy(self.completed);p['data']['report']['source_evidence'][0]['source_id']='OTHER';await self.reject(p)
        for field,value in [('project_id','OTHER'),('recipients',['customer@example.invalid']),('body',{}),('subject',None)]:
            p=deepcopy(self.completed);p['data']['report']['client_questions_draft']['draft'][field]=value;await self.reject(p)
        p=deepcopy(self.completed);p['data']['report']['client_questions_draft']['visibility']='PUBLIC';await self.reject(p)

    async def test_post_validates_entire_payload_before_registering_run(self):
        self.bridge.runs.clear()
        for field in ('source','human_review_required','durability'):
            p=deepcopy(self.accepted);del p['data'][field];await self.reject(p,method='POST')
        p=deepcopy(self.accepted);p['data']['status']='APPROVED';await self.reject(p,method='POST')
        self.assertEqual(self.bridge.runs,{})

    async def test_invalid_json_duplicate_keys_and_nonfinite_numbers(self):
        for raw in (b'not-json',b'{"data":{},"data":{}}',b'{"data":NaN}',b'\xff'):
            await self.reject(None,raw=raw)

    async def test_malformed_error_response_sanitized(self):
        for payload in ([],{'error':[]},{'error':{'code':[]}}, {'error':{'code':'private detail'}}):
            with self.assertRaises(ServiceError) as e: await self.inject(payload,status=500)
            self.assertEqual(e.exception.code,'AGENT_REQUEST_FAILED')


if __name__ == '__main__': unittest.main()
