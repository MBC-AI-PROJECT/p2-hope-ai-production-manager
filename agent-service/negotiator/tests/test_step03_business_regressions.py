"""STEP03에서 재현한 V0.2 업무 검토 항목 누락 회귀."""
import json
import unittest
import copy
from pathlib import Path
import tempfile
from engine_fixtures import make_case,ROOT
from negotiator.negotiation_engine import analyze_offline


class BusinessRegressions(unittest.TestCase):
    def result(self,body):
        c=make_case(body)
        return analyze_offline(json.dumps(c[0]),json.dumps(c[1]),c[2],c[3],synthetic_test_anchor=c[4],source_root=ROOT/'references',diagnostic_id='DIAG-QA')

    def test_Q01_shoot_decrease_minimum_commitment(self):
        out=self.result('촬영을 1일로 줄여 주세요.')
        self.assertIn('최소',out['impacts'][0]['rationale'])
        self.assertIn('비례',out['impacts'][0]['rationale'])
        self.assertFalse(out['execution_authorized'])

    def test_Q02_equipment_compatibility(self):
        out=self.result('장비를 시네마 장비로 변경해 주세요.')
        self.assertIn('호환',out['impacts'][0]['rationale'])
        self.assertIn('인력',out['impacts'][0]['rationale'])

    def test_Q03_location_permits_and_transport(self):
        out=self.result('촬영 장소를 부산으로 변경해 주세요.')
        for word in ('이동','허가','설비'): self.assertIn(word,out['impacts'][0]['rationale'])

    def test_Q04_new_estimate_and_plan_reject_old_review(self):
        from negotiator.proposal_journal import ProposalJournal
        from negotiator.workflow import Workflow
        from negotiator.canonical_hash import canonical_hash
        from check_step02c_preflight import new_attempt
        from context_fixtures import reseal,link
        def record(c,p,identifier):
            return dict(review_id=identifier,review_version=1,target_trace=c[0]['trace'],binding=p['binding'],
                binding_hash=canonical_hash('review_binding',p['binding']),decision='accepted',reviewer_id='SYNTH-QA-HUMAN',
                reviewed_at=c[0]['as_of'],reason='명시적 합성 문서 버전 QA',origin='human_review_fixture',authority='analysis_review_only',execution_authorized=False)
        with tempfile.TemporaryDirectory(dir=ROOT/'.local') as folder:
            path=Path(folder)/'version.sqlite3'; j=ProposalJournal(path); c=make_case('촬영을 3일로 늘려 주세요.')
            self.assertEqual(Workflow(j).analyze_case(c,None)['status'],'committed')
            old=record(c,j.get_proposal('AN1'),'OLD-QA')
            receiver=ProposalJournal(path,synthetic_review_hashes={canonical_hash('record',old)})
            self.assertEqual(receiver.submit_review(old,idempotency_key='OLD',expected_current_analysis_id='AN1').status,'committed')
            newer=list(new_attempt(c,'-2'))
            def change(value):
                if isinstance(value,dict):
                    if value.get('document_version_id')=='DOC-E1': value.update(document_version_id='DOC-E2',target_version=2)
                    for key,item in value.items(): value[key]=change(item)
                elif isinstance(value,list): return [change(item) for item in value]
                elif value=='EVENT1': return 'EVENT2'
                elif value=='MAIL1': return 'MAIL2'
                elif value=='SYNTH-REPLY:SEND1:one': return 'SYNTH-REPLY:SEND1:two'
                return value
            newer=change(newer); request,bundle=newer[:2]; bundle['captured_at']='2026-12-04T00:01:00Z'
            payload=json.loads((ROOT/'references/P2_BE_ProductionPlan_EXPECTED_20261203_v0.2.json').read_text(encoding='utf-8'))['detail']
            payload['data']['project_id']='P1'
            for ref in payload['data']['source_refs']:
                if ref['kind']=='project': ref['target_id']='P1'
            plan={k:payload['data'][k] for k in ('plan_id','plan_version_id','version','content_hash')}
            entry=copy.deepcopy(bundle['backend_records'][2]); entry.update(ref_id='plan-detail',operation_id='candidateProductionPlanDetail',response_schema='#/components/schemas/Success_PlanDetail_',payload=payload)
            bundle['backend_records'].append(entry); bundle['backend_records'][4]['payload']['data']['items']=[copy.deepcopy(plan)]
            bundle['snapshot_index']['latest_plan_record_ref']=link(entry,'/payload/data'); request['trace']['baseline_plan']=copy.deepcopy(plan)
            reseal(request,bundle)
            outcome=Workflow(j).analyze_case(newer,'AN1'); self.assertEqual(outcome['status'],'committed',outcome)
            wrong=copy.deepcopy(old); wrong.update(review_id='REUSED-QA',target_trace=copy.deepcopy(request['trace']))
            receiver=ProposalJournal(path,synthetic_review_hashes={canonical_hash('record',wrong)})
            self.assertEqual(receiver.submit_review(wrong,idempotency_key='WRONG',expected_current_analysis_id='AN1-2').status,'blocked')
            self.assertEqual(j.workflow_state('P1').result['gate_status'],'pending')
            fresh=record(newer,j.get_proposal('AN1-2'),'FRESH-QA')
            receiver=ProposalJournal(path,synthetic_review_hashes={canonical_hash('record',fresh)})
            self.assertEqual(receiver.submit_review(fresh,idempotency_key='FRESH',expected_current_analysis_id='AN1-2').status,'committed')
