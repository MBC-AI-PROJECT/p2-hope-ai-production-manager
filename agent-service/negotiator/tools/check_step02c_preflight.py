"""기존 Journal의 Review 수명주기 한계를 재현한다. 제품 구현·운영 승인 생성 아님."""
import copy
import importlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from datetime import datetime, timezone, timedelta

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(ROOT/'tests'))
from run_foundation_tests import run
from engine_fixtures import make_case
from context_fixtures import reseal, link
from negotiator.canonical_hash import canonical_hash
from negotiator.context_validator import review_matches
from negotiator.negotiation_engine import analyze_offline
from negotiator.journal import Journal
from negotiator.schema_validation import validate


def analysis(case, diagnostic):
    request,bundle,run_context,manifest,anchor=case
    return analyze_offline(json.dumps(request,ensure_ascii=False),json.dumps(bundle,ensure_ascii=False),
        run_context,manifest,synthetic_test_anchor=anchor,source_root=ROOT/'references',diagnostic_id=diagnostic)


def new_attempt(case,suffix):
    case=copy.deepcopy(case)
    request,_,run_context,_,_=case
    for field in ('run_id','request_id','analysis_id'):
        request['trace'][field]+=suffix
        run_context[field]=request['trace'][field]
    request['run_context_id']=run_context['run_id']
    request['idempotency_key']+=suffix
    return case


def synthetic_review_fixture(case,output,identifier):
    """사전 진단용 합성 값. 사람 Review를 발급하는 Runtime API가 아니다."""
    request,bundle,_,_,_=case
    def refs(kind):
        return [link(record,'/data') for record in bundle['supporting_records'] if record['kind']==kind]
    subject={key:output[key] for key in ('classification','change_assessments','impacts','strategies','questions','issues')}
    subject['handoff_steps']=[]
    binding=dict(schema_version='negotiator.review-binding.v0.2',project_id=request['trace']['project_id'],
        project_revision=request['trace']['project_revision'],latest_estimate=request['trace']['baseline_estimate'],
        latest_plan=request['trace']['baseline_plan'],response_event_id=request['trace']['response_event_id'],
        response_body_hash=request['response']['body_hash'],absence_observation_ref=None,
        context_bundle=request['context_bundle'],evidence_refs=refs('reply_evidence'),delivery_refs=refs('delivery_proof'),
        approval_refs=refs('approval_proof'),validation_refs=refs('validation_proof'),condition_refs=refs('condition_record'),
        unresolved_condition_ids=[],policy_refs=refs('policy'),reference_manifest=request['reference_manifest'],
        ruleset_version=request['ruleset_version'],prompt_version=request['prompt_version'],
        review_subject_hash=canonical_hash('proposal',subject))
    record=dict(review_id=identifier,review_version=1,target_trace=copy.deepcopy(request['trace']),
        binding=binding,binding_hash=canonical_hash('review_binding',binding),decision='accepted',
        reviewer_id='SYNTH-TEST-HUMAN',reviewed_at=request['as_of'],reason='사전 검토용 합성 fixture',
        origin='human_review_fixture',authority='analysis_review_only',execution_authorized=False)
    validate('review',record)
    assert review_matches(record,binding)
    candidate=copy.deepcopy(output)
    candidate['review_gate'].update(status='accepted_for_analysis',binding_hash=record['binding_hash'],
        review_id=identifier,reuse_status='matched')
    validate('output',candidate)
    return record,candidate


def reproduce():
    local=ROOT/'.local'; local.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=local) as directory:
        journal=Journal(Path(directory)/'preflight.sqlite3')
        first_case=make_case('촬영을 3일로 늘려 주세요.')
        first=analysis(first_case,'DIAG-PREFLIGHT-1')
        saved=journal.commit(first_case[0],first_case[2],first,attempt_id='ATT-PREFLIGHT-1',diagnostic_id='DIAG-PREFLIGHT-1')
        assert saved.status=='committed'

        same_case=new_attempt(first_case,'-2')
        same_output=analysis(same_case,'DIAG-PREFLIGHT-2')
        same_review,same_candidate=synthetic_review_fixture(same_case,same_output,'SYNTH-FRESH-REVIEW-2')
        repeated=journal.commit(same_case[0],same_case[2],same_candidate,attempt_id='ATT-PREFLIGHT-2',diagnostic_id='DIAG-PREFLIGHT-2')

        new_case=new_attempt(first_case,'-3')
        new_case[1]['captured_at']='2026-12-04T00:01:00Z'
        reseal(new_case[0],new_case[1])
        new_output=analysis(new_case,'DIAG-PREFLIGHT-3')
        fresh_review,new_candidate=synthetic_review_fixture(new_case,new_output,'SYNTH-FRESH-REVIEW-3')
        changed=journal.commit(new_case[0],new_case[2],new_candidate,attempt_id='ATT-PREFLIGHT-3',diagnostic_id='DIAG-PREFLIGHT-3')
        return {
            'scope':'기존 모듈만 사용한 합성 사전 진단. STEP02-C 구현 또는 운영 승인 아님',
            'initial':{'journal_status':saved.status,'review_status':saved.result['review_gate']['status']},
            'same_context_fresh_review':{'review_schema':'PASS','review_matches':True,
                'submitted_review_id':same_review['review_id'],'journal_status':repeated.status,
                'returned_review_status':repeated.result['review_gate']['status'],
                'returned_review_id':repeated.result['review_gate']['review_id'],
                'implementation_status':'REVIEW_REQUIRED'},
            'new_context_fresh_review':{'foundation_engine_outcome':new_output['outcome'],
                'review_schema':'PASS','review_matches':True,'submitted_review_id':fresh_review['review_id'],
                'journal_status':changed.status,'error_code':changed.error_code,
                'implementation_status':'REVIEW_REQUIRED'},
            'journal_counts':journal.get_counts(),
        }


if __name__=='__main__':
    loader=unittest.TestLoader()
    foundation=run(unittest.TestSuite(loader.loadTestsFromModule(importlib.import_module(name)) for name in
        ('test_canonical','test_context','test_foundation','test_journal','test_references','test_schemas')))
    engine=run(loader.loadTestsFromModule(importlib.import_module('test_engine')))
    spec=importlib.util.spec_from_file_location('jcs_preflight',ROOT.parent/'test_negotiator_jcs_dependency_step02a.py')
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    jcs=run(loader.loadTestsFromModule(module))
    evidence=dict(executed_at_kst=datetime.now(timezone(timedelta(hours=9))).isoformat(),
        foundation=foundation,engine=engine,jcs=jcs,review_lifecycle=reproduce())
    (ROOT/'evidence/step02c_preflight.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for label,result in (('Foundation',foundation),('Engine',engine),('JCS',jcs)):
        print(label,result['tests'],result['passed'],result['failures'],result['errors'])
    print(json.dumps(evidence['review_lifecycle'],ensure_ascii=True))
    raise SystemExit(0 if all(r['successful'] for r in (foundation,engine,jcs)) else 1)
