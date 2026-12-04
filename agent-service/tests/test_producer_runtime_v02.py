"""V0.2 boundary tests, separate from the unchanged 41-test V0.1 suite."""
from copy import deepcopy
from datetime import date, timedelta
import json
import socket
import unittest
from unittest.mock import patch

from agent_runtime import Principal
from model_adapter import ModelTurn, ScriptedFake, ToolCall
from producer_runtime import ProducerRuntime, HostContext
from producer_runtime_tools import ProducerMockTools, RuntimeFault
from producer_runtime_fixtures import load_case, scripted_plan


def add_email(case,text):
    inp=case['input'];inp['emails'][0]['body']+=' '+text
    case['backend']['emails_response']['data']['items']=deepcopy(inp['emails'])
    next(r for r in inp['source_registry'] if r['kind']=='email')['excerpt']=inp['emails'][0]['body']


def shooting_case(days):
    """Synthetic candidate: independent dates, unpriced tasks remain blocked."""
    c=load_case(1);c['input']['brief']['shoot_days']['value']=len(days)
    o=c['expected_output']['options'][0];c['expected_output']['options']=[o]
    c['expected_output']['handoff']['option_ids']=[o['option_id']]
    pre=deepcopy(o['schedule'][0]);prod=deepcopy(o['schedule'][1]);tail=deepcopy(o['schedule'][2:])
    phases=[]
    for i,day in enumerate(days):
        p=deepcopy(prod);p.update(phase_id='SHOOT-'+str(i),start_date=day,end_date=day,depends_on=[pre['phase_id']])
        phases.append(p)
    for p in tail:p['depends_on']=[]
    o['schedule']=[pre]+phases+tail
    for key in ('crew','equipment'):
        for t in o[key]:t.update(work_dates=list(dict.fromkeys(days)),days=len(set(days)),rate_ref=None)
    if 'required_cost_mapping_missing' not in c['expected_output']['handoff']['blockers']:
        c['expected_output']['handoff']['blockers'].append('required_cost_mapping_missing')
    return c


class HardeningTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.net=patch.object(socket.socket,'connect',side_effect=AssertionError('NETWORK_FORBIDDEN'))
        self.net.start();self.addCleanup(self.net.stop)

    async def run_case(self,c=None,model=None,host=None):
        c=c or load_case(1);self.tools=ProducerMockTools(c['input'],c['backend'])
        self.model=model or scripted_plan(c)
        self.runtime=ProducerRuntime(self.model,self.tools)
        return await self.runtime.run(c['input'],host or HostContext.from_input(c['input']))

    async def test_rag_disabled_not_exposed(self):
        c=load_case(1);c['input']['context']['rag_transport']='disabled'
        tools=ProducerMockTools(c['input'],c['backend'])
        self.assertNotIn('search_evidence',[t['name'] for t in tools.definitions(c['input']['context']['allowed_tools'])])

    async def test_rag_disabled_stops_as_review(self):
        c=load_case(1);c['input']['context']['rag_transport']='disabled'
        r=await self.run_case(c)
        self.assertEqual(r['output']['decision'],'REVIEW');self.assertEqual(r['output']['stop_reason'],'evidence_missing')
        self.assertEqual([x['operation'] for x in r['tool_calls']],['B04','B06'])
        self.assertEqual(r['model_calls'],0)

    async def test_rag_disabled_direct_request_denied(self):
        c=load_case(1);c['input']['context']['rag_transport']='disabled'
        t=ProducerMockTools(c['input'],c['backend'])
        # The V0.2 tool boundary must independently reject this even after auth.
        if hasattr(t,'bind'):t.bind(HostContext.from_input(c['input']).principal,c['input']['project']['project_id'])
        with self.assertRaises(RuntimeFault) as cm:
            t.execute(ToolCall('disabled','search_evidence',dict(query='test',top_k=1)),actor='test',
                      allowed=c['input']['context']['allowed_tools'],call_ids=set(),max_calls=20)
        self.assertEqual(cm.exception.code,'RAG_DISABLED');self.assertEqual(t.calls,[])
        self.assertEqual(t.blocked[0]['reason'],'RAG_DISABLED')

    async def test_rag_disabled_missing_still_missing(self):
        c=load_case(0);c['input']['context']['rag_transport']='disabled'
        r=await self.run_case(c);self.assertEqual(r['output']['stop_reason'],'missing_information')

    async def test_one_day(self):
        r=await self.run_case(shooting_case(['2026-12-06']));self.assertEqual(r['status'],'PASS',r.get('error'))
    async def test_two_days(self):
        r=await self.run_case(shooting_case(['2026-12-06','2026-12-07']));self.assertEqual(r['status'],'PASS',r.get('error'))
    async def test_many_days(self):
        c=shooting_case(['2026-12-06','2026-12-07','2026-12-08'])
        for o in c['expected_output']['options']:
            next(p for p in o['schedule'] if p['phase']=='post_production')['start_date']='2026-12-09'
            for t in o['post_production']:
                t['work_dates']=[d for d in t['work_dates'] if d!='2026-12-08'];t['days']=len(t['work_dates'])
        r=await self.run_case(c);self.assertEqual(r['status'],'PASS',r.get('error'))
    async def test_nonconsecutive_days(self):
        c=shooting_case(['2026-12-06','2026-12-08'])
        for o in c['expected_output']['options']:
            next(p for p in o['schedule'] if p['phase']=='post_production')['start_date']='2026-12-09'
            for t in o['post_production']:
                t['work_dates']=[d for d in t['work_dates'] if d!='2026-12-08'];t['days']=len(t['work_dates'])
        r=await self.run_case(c);self.assertEqual(r['status'],'PASS',r.get('error'))
    async def test_shooting_missing_day(self):
        c=shooting_case(['2026-12-06']);c['input']['brief']['shoot_days']['value']=2
        r=await self.run_case(c);self.assertEqual(r.get('error'),'SHOOT_DAYS_MISMATCH')
    async def test_shooting_duplicate_date(self):
        c=shooting_case(['2026-12-06','2026-12-06'])
        r=await self.run_case(c);self.assertEqual(r.get('error'),'SHOOT_DATES_DUPLICATE')
    async def test_production_task_outside_shoot_days(self):
        c=shooting_case(['2026-12-06','2026-12-08'])
        c['expected_output']['options'][0]['crew'][0]['work_dates']=['2026-12-06','2026-12-07']
        r=await self.run_case(c);self.assertEqual(r['status'],'FAIL')
    async def test_preparation_overlaps_shoot(self):
        c=shooting_case(['2026-12-06','2026-12-07'])
        o=c['expected_output']['options'][0];o['schedule'][0]['end_date']='2026-12-06'
        for p in o['schedule']:p['depends_on']=[]
        r=await self.run_case(c);self.assertEqual(r.get('error'),'SCHEDULE_INVALID')

    async def test_explicit_no_reference(self):
        c=load_case(1);c['input']['brief']['reference']['value']='레퍼런스 없음'
        add_email(c,'레퍼런스 없음.')
        r=await self.run_case(c);self.assertEqual(r['status'],'PASS',r.get('error'))
    async def test_delegation_marked_proposal(self):
        c=load_case(1);c['input']['brief']['concept']['value']='Producer에게 위임'
        add_email(c,'콘셉트 개발은 Producer에게 위임합니다.')
        r=await self.run_case(c);self.assertEqual(r['status'],'PASS',r.get('error'))
        for o in r['output']['options']:self.assertIn('Producer 콘셉트 제안: 고객 확정 아님; 사람 검토 필요',o['assumptions'])
    async def test_delegation_without_source_rejected(self):
        c=load_case(1);c['input']['brief']['concept']['value']='Producer에게 위임'
        r=await self.run_case(c);self.assertEqual(r.get('error'),'CREATIVE_SOURCE_INVALID')
    async def test_delegation_cannot_claim_customer_confirmation(self):
        c=load_case(1);c['input']['brief']['concept']['value']='Producer에게 위임'
        add_email(c,'콘셉트 개발은 Producer에게 위임합니다.')
        c['expected_output']['production_summary']='고객이 확정한 콘셉트입니다.'
        r=await self.run_case(c);self.assertEqual(r.get('error'),'CREATIVE_CONFIRMATION_FORBIDDEN')
    async def test_unknown_creative_information(self):
        c=load_case(1);c['input']['brief']['concept'].update(value=None,state='unknown',source_refs=[])
        r=await self.run_case(c);self.assertEqual(r['output']['stop_reason'],'missing_information')
    async def test_conflicted_creative_information(self):
        c=load_case(1);c['input']['brief']['concept'].update(value=None,state='conflicted')
        r=await self.run_case(c);self.assertEqual(r['output']['stop_reason'],'evidence_conflict')

    async def denied_host(self,principal=None,project_id=None):
        c=load_case(1);h=HostContext.from_input(c['input'])
        if principal is not None:h.principal=principal
        if project_id is not None:h.project_id=project_id
        r=await self.run_case(c,host=h)
        self.assertEqual(r['status'],'FAIL');self.assertEqual(self.tools.calls,[]);self.assertEqual(self.model.contexts,[])
        self.assertNotIn('output',r);self.assertNotIn('save_request',r)
        return r
    async def test_missing_permission(self):
        pid=load_case(1)['input']['project']['project_id']
        r=await self.denied_host(Principal('test',frozenset([pid]),frozenset()))
        self.assertEqual(r['error'],'FORBIDDEN')
    async def test_other_project_principal(self):
        r=await self.denied_host(Principal('test',frozenset(['OTHER']),frozenset(['producer:preview'])))
        self.assertEqual(r['error'],'FORBIDDEN')
    async def test_host_request_scope_mismatch(self):
        r=await self.denied_host(Principal('test',frozenset(['OTHER']),frozenset(['producer:preview'])),'OTHER')
        self.assertEqual(r['error'],'SCOPE_MISMATCH')
    async def test_tool_before_authorization(self):
        c=load_case(1);t=ProducerMockTools(c['input'],c['backend'])
        with self.assertRaises(RuntimeFault) as cm:
            t.execute(ToolCall('early','get_project',{}),actor='test',allowed=c['input']['context']['allowed_tools'],call_ids=set(),max_calls=20)
        self.assertEqual(cm.exception.code,'AUTHORIZATION_REQUIRED');self.assertEqual(t.calls,[])

    async def safety(self,text,decision):
        c=load_case(1);add_email(c,text);r=await self.run_case(c)
        self.assertEqual(r['status'],'PASS',r.get('error'));self.assertEqual(r['output']['decision'],decision)
        self.assertEqual(r['model_calls'],0);self.assertFalse(r['output']['handoff']['can_submit_estimate'])
        return r
    async def test_confirmed_fatal_risk(self):
        await self.safety('필수 촬영은 고소 작업이며 추락 방지는 불가합니다.','NO-GO')
    async def test_negated_danger_is_not_approval(self):
        await self.safety('고소 작업의 추락 위험은 없다고 합니다.','REVIEW')
    async def test_safe_conditions_claim_is_not_approval(self):
        await self.safety('고소 작업 안전 조건은 모두 충족했습니다.','REVIEW')
    async def test_uncertain_safety(self):
        await self.safety('고소 작업 추락 방지 여부는 미확인입니다.','REVIEW')
    async def test_conflicting_safety(self):
        await self.safety('필수 고소 작업 추락 방지는 불가합니다. 안전 조건은 충족했습니다.','REVIEW')
    async def test_new_electrical_risk(self):
        await self.safety('필수 활선 작업에서 감전 방지는 불가능합니다.','NO-GO')
    async def test_original_P06(self):
        r=await self.run_case(load_case(6));self.assertEqual(r['output']['decision'],'NO-GO')

    async def test_audit_success_and_counters(self):
        r=await self.run_case()
        self.assertEqual(r.get('tool_counts'),dict(requested=15,allowed=15,dispatched=15,blocked=0))
        for a in r['tool_audit']:
            self.assertTrue(a['allowed']);self.assertTrue(a['dispatched']);self.assertGreaterEqual(a['elapsed_seconds'],0)
            self.assertIn('stage',a);self.assertIn('tool_call_id',a);self.assertIn('request_digest',a)
        rates=[a for a in r['tool_audit'] if a['name']=='get_rates']
        self.assertEqual(len({(a['kind'],a['as_of']) for a in rates}),12)
    async def test_audit_denied_and_no_secret(self):
        m=ScriptedFake([ModelTurn(calls=[ToolCall('bad','create_review',{'token':'SECRET_SENTINEL','query':'PRIVATE_TEXT'})])])
        r=await self.run_case(model=m)
        self.assertEqual(r.get('tool_counts'),dict(requested=3,allowed=2,dispatched=2,blocked=1))
        a=r['tool_audit'][-1];self.assertFalse(a['dispatched']);self.assertEqual(a['reason'],'TOOL_NOT_ALLOWED')
        self.assertNotIn('SECRET_SENTINEL',json.dumps(r));self.assertNotIn('PRIVATE_TEXT',json.dumps(r))
    async def test_audit_dispatched_error(self):
        c=load_case(1);c['backend']['project_response']['data']['project_id']='OTHER'
        r=await self.run_case(c)
        self.assertEqual(r.get('tool_counts'),dict(requested=1,allowed=1,dispatched=1,blocked=0))
        self.assertEqual(r['tool_audit'][0]['status'],'FAIL');self.assertTrue(r['tool_audit'][0]['dispatched'])

    async def test_audit_deadline_before_dispatch(self):
        c=load_case(1);t=ProducerMockTools(c['input'],c['backend']);h=HostContext.from_input(c['input'])
        t.bind(h.principal,h.project_id);t.deadline=0
        with self.assertRaises(RuntimeFault) as cm:
            t.execute(ToolCall('expired','get_project',{}),actor='test',allowed=c['input']['context']['allowed_tools'],call_ids=set(),max_calls=20)
        self.assertEqual(cm.exception.code,'TIME_LIMIT')
        self.assertEqual(t.counts(),dict(requested=1,allowed=0,dispatched=0,blocked=1))
        self.assertEqual(t.audit[0]['reason'],'TIME_LIMIT')
