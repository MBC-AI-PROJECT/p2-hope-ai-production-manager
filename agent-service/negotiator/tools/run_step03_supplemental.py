"""NEG 상세 변형과 Human Review 안전성의 실제 호출 입출력 보강 증거."""
import argparse
import json
from run_step03_business_qa import ROOT,mapped,MAPPED


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=__import__('pathlib').Path,required=True); args=parser.parse_args()
    if args.output.exists(): raise SystemExit('기존 증거 보존')
    groups={
        15:['test_engine.EngineTests.test_scenario_d_revision_and_unlimited'],
        19:['test_engine.EngineTests.test_conflicting_requests','test_proposal_lifecycle.ProposalTests.test_H14_graph_and_change_ids'],
        25:['test_context.ContextTests.test_run_project_mismatch_has_no_verified_trace','test_context.ContextTests.test_foreign_email','test_context.ContextTests.test_evidence_wrong_email'],
        30:['test_engine.EngineTests.test_candidate_forgery_and_before_mismatch','test_engine.EngineTests.test_span_email_hash_and_quote_tampering'],
        39:['test_step03_business_regressions.BusinessRegressions.test_Q04_new_estimate_and_plan_reject_old_review','test_context.ContextTests.test_review_binding_invalidates_all_changed_fields'],
        0:['test_proposal_lifecycle','test_review_lifecycle','test_workflow_boundaries.Boundaries.test_X01_migration_rollback','test_workflow_boundaries.Boundaries.test_X04_old_retry_does_not_rewind','test_workflow_cli.WorkflowTests.test_W05_network_audit','test_workflow_cli.WorkflowTests.test_W06_gateways_blocked'],
        99:['test_step03_business_regressions']}
    records=[]
    for number,names in groups.items():
        MAPPED[number]=names; row=dict(test_id='안전성' if number==0 else '신규 회귀' if number==99 else f'NEG-T{number:02d}')
        try: mapped(number,row); row['status']='PASS'
        except Exception as error: row.update(status='FAIL',failure=str(error))
        records.append(row); print(row['test_id'],row['status'],row.get('failure',''),flush=True)
    with args.output.open('x',encoding='utf-8') as f: json.dump(dict(records=records,scope='기존 QA 변형의 추가 실행; 중복 수 합산 금지'),f,ensure_ascii=False,indent=2)
    return 1 if any(r['status']=='FAIL' for r in records) else 0

if __name__=='__main__': raise SystemExit(main())
