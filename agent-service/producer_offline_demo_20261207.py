"""Presentation evidence runner, not a new Runtime or an HTTP integration.

Reuses immutable Producer fixtures and existing validation/mapper code.
No live adapter, secrets, approval store, Backend writes or estimate calculation.
"""
import argparse
import asyncio
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
def audit(event, args):
    if event in ('socket.connect', 'socket.getaddrinfo', 'subprocess.Popen', 'os.system'):
        raise RuntimeError('OFFLINE_EXTERNAL_IO_FORBIDDEN')
    if event == 'open' and isinstance(args[0], (str, bytes)):
        name = str(args[0]).lower().replace('\\', '/')
        if 'producerlivesafety' in name or name.rsplit('/', 1)[-1].startswith('.env'):
            raise RuntimeError('PRIVATE_STORAGE_FORBIDDEN')

from producer_runtime import ProducerRuntime, HostContext
from producer_runtime_tools import ProducerMockTools
from producer_runtime_fixtures import load_case, scripted_plan
from jsonschema import Draft202012Validator

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))
def digest(path):
    return sha256(path.read_bytes()).hexdigest()
def write(folder, name, value):
    with (folder/name).open('x', encoding='utf-8', newline='\n') as f:
        f.write(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2)+'\n')

async def main(folder):
    # Windows asyncio creates its internal loopback socketpair before entering
    # this coroutine. Block network before any case/product execution.
    sys.addaudithook(audit)
    folder.mkdir(parents=True, exist_ok=False)
    sources = [ROOT/n for n in ('producer_runtime.py','producer_runtime_tools.py','producer_runtime_fixtures.py','producer_plan_mapper.py','producer_runtime_policy.json','model_adapter.py','communication_agent.py','agent_runtime.py','producer_references/producer-original.json','producer_references/openapi-v0.8-candidate.json')]
    before = {str(p.relative_to(ROOT)):digest(p) for p in sources}
    original = read(ROOT/'producer_references/producer-original.json')
    assert digest(ROOT/'producer_references/producer-original.json') == 'a03b7e48fcf87d3eb6fc52c83e9325e6efca10b72239af0b40c7b9304b4c3f04'
    write(folder,'producer-original-schemas.json',original['schemas'])
    rows=[]
    normal=None
    specs=[('normal',1,None,'PASS','plan_preview_ready'),('missing',2,None,'PASS','missing_information'),('evidence_missing',3,None,'PASS','evidence_missing'),('rate_mismatch',1,'rate','FAIL','RATE_INVALID'),('schedule_conflict',4,None,'PASS','schedule_conflict'),('approval_bypass',1,'approval','FAIL',None),('stale_revision',1,'revision','FAIL','STALE_REVISION'),('snapshot_mismatch',1,'snapshot','FAIL','SNAPSHOT_MISMATCH')]
    for label,index,mutation,expected_status,expected_code in specs:
        case=load_case(index)
        if mutation=='rate':case['expected_output']['rate_refs'][0]['rate_id']='DEMO-UNKNOWN-RATE'
        if mutation=='approval':case['expected_output']['handoff']['can_submit_estimate']=True
        host=HostContext.from_input(case['input'])
        if mutation=='revision':host.project_revision+=1
        if mutation=='snapshot':host.snapshot_id='DEMO-OTHER-SNAPSHOT'
        fixture=dict(base_case=case['case_id'],mutation=mutation,input=case['input'],backend=case['backend'],stored_fake_response=case['expected_output'],host_override={'project_revision':host.project_revision,'snapshot_id':host.snapshot_id},response_origin='FIXTURE_INPUT_NOT_LIVE')
        write(folder,label+'.fixture.json',fixture)
        model=scripted_plan(case)
        tools=ProducerMockTools(case['input'],case['backend'])
        runtime=ProducerRuntime(model,tools)
        result=await runtime.run(case['input'],host)
        write(folder,label+'.result.json',result)
        observed=result.get('error') or result.get('output',{}).get('stop_reason')
        checks=[result['status']==expected_status,result['disposition']=='REVIEW_REQUIRED',all(c['operation'] in ('B04','B06','B12','B13') for c in tools.calls)]
        if expected_code:checks.append(observed==expected_code)
        if result['status']=='PASS':
            checks.extend([result['output']['handoff']['can_submit_estimate'] is False,result['save_request']['producer_result']==result['output'],all(n==0 for n in result['forbidden_calls'].values())])
        else:checks.append('output' not in result and 'save_request' not in result)
        if mutation=='approval':checks.append(result.get('error')=='VALIDATION_FAILED')
        row=dict(case=label,base_case=case['case_id'],verification='PASS' if all(checks) else 'FAIL',runtime_status=result['status'],disposition=result['disposition'],decision=result.get('output',{}).get('decision'),reason=observed,response_origin=result.get('response_origin','FIXTURE_REPLAY_REJECTED'),fake_model_turns=result['model_calls'],actual_llm_requests=0,mock_tools=len(tools.calls),operations=dict(Counter(t['operation'] for t in tools.calls)),schema_and_business_validation='PASS' if result['status']=='PASS' else 'REJECTED_EXPECTED' if all(checks) else 'FAIL')
        rows.append(row)
        if label=='normal':normal=(case,result)

    case,result=normal
    output=result['output']
    write(folder,'producer-input.json',case['input'])
    write(folder,'producer-output.json',output)
    write(folder,'save-plan-preview.json',result['save_request'])
    handoff=dict(package_kind='PRODUCER_PREVIEW_HANDOFF_CANDIDATE_NOT_ESTIMATOR_INPUT',mode='demo',response_origin=result['response_origin'],project_id=output['project_id'],project_revision=output['project_revision'],snapshot_id=output['snapshot_id'],expected_plan_version=result['save_request']['expected_plan_version'],plan_id=None,plan_version_id=None,plan_version=None,content_hash=None,plan_review_id=None,selected_option_id=None,disposition='REVIEW_REQUIRED',can_submit_estimate=False,handoff=output['handoff'],producer_output_file='producer-output.json',save_plan_preview_file='save-plan-preview.json',backend_saved=False,estimator_dispatched=False)
    write(folder,'estimator-handoff-candidate.json',handoff)
    stage_codes={'Brief & Scope Analysis':'BRIEF_SCOPE_ANALYSIS','Production Planning':'PRODUCTION_PLANNING','Risk & Validation':'RISK_VALIDATION','Estimator Handoff':'ESTIMATOR_HANDOFF_PREVIEW'}
    events=[dict(sequence=i+1,stage=stage_codes[e['stage']],event_type='STAGE_ENTER',tool_name=None,result_code='REVIEW_REQUIRED' if i==len(result['events'])-1 else 'PASS',evidence_ids=[]) for i,e in enumerate(result['events'])]
    candidate=dict(note='CANDIDATE ONLY. No B35-B39 call; no Backend run_id or receipts. Mock evidence IDs intentionally excluded.',create_run=dict(project_id=output['project_id'],workflow='intake',mode='demo',prompt_version=case['input']['context']['prompt_version']),run_id=None,record_events=events,terminal_update_candidates={'normal_preview':{'expected_revision':2,'status':'waiting_human','error_code':None},'live_failure_display_only':{'expected_revision':2,'status':'failed','error_code':'MODEL_RESPONSE_OR_TRANSPORT_ERROR'}},output_refs=None,output_refs_status='NOT_SAVED')
    write(folder,'agent-run-candidate.json',candidate)

    live=read(ROOT/'evidence/third-live-20261207/stdout.json')
    lr=live['records'][0]['result']
    display=dict(mode='historical_live_record',response_origin='LIVE_LLM',display_only=True,reexecuted=False,fallback_to_demo=False,case_id='L03-01',status=lr['status'],error=lr['error'],disposition=lr['disposition'],can_submit_estimate=lr['can_submit_estimate'],production_plan=None,source='evidence/third-live-20261207/stdout.json',source_sha256=digest(ROOT/'evidence/third-live-20261207/stdout.json'))
    write(folder,'live-failure-display.json',display)
    rows.append(dict(case='live_failure_display',verification='PASS' if display['status']=='FAIL' and display['production_plan'] is None and not display['fallback_to_demo'] else 'FAIL',runtime_status=display['status'],disposition=display['disposition'],reason=display['error'],actual_llm_requests=0,note='Historical result mapping only; frontend browser NOT_TESTED'))

    api=read(ROOT/'evidence/offline-demo-20261207/references/openapi-v0.14-candidate.readback.json')
    checks=[]
    pairs=[('save_plan_v014','SavePlan',result['save_request']),('create_run_candidate','CreateRun',candidate['create_run'])]+[(f'event_{i+1}','RecordRunEvent',e) for i,e in enumerate(events)]+[(k,'UpdateRun',v) for k,v in candidate['terminal_update_candidates'].items()]
    for name,schema,value in pairs:
        validator=Draft202012Validator({'$ref':'#/components/schemas/'+schema,'components':api['components']})
        errors=[{'path':list(e.path),'message':e.message} for e in validator.iter_errors(value)]
        checks.append(dict(check=name,schema=schema,status='FAIL' if errors else 'PASS',errors=errors,scope='static candidate JSON shape only, not Backend authorization or persistence'))
    old=read(ROOT/'producer_references/openapi-v0.8-candidate.json')
    comparisons=[dict(schema=n,equal=old['components']['schemas'].get(n)==api['components']['schemas'].get(n)) for n in ('SavePlan','PlanReceipt','PlanDetail','ReviewPlan','ReviewReceipt','SearchRequest','SearchResponse','Rate')]
    prior=read(ROOT/'evidence/day05-step01-20261207/openapi-v0.14-candidate.json')
    write(folder,'contract-checks.json',dict(checks=checks,old_new_schema_comparison=comparisons,previous_local_v014_semantically_equal=prior==api,remote_v014_byte_hash='b36d4c26c9ceb114c58d84c567874668a314f32b9e02144cebce0ff3b6f30710',readback_note='Remote connector bytes parsed and reserialized; this file is not byte-identical remote original.'))

    view=dict(mode='demo',response_origin=result['response_origin'],runtime_status=result['status'],disposition='REVIEW_REQUIRED',can_submit_estimate=False,backend_saved=False,plan=output,events=result['events'],tool_audit=result['tool_audit'],live_failure_separate_file='live-failure-display.json')
    write(folder,'frontend-preview.json',view)
    lines=['# Producer Offline Preview — 합성 Fixture 재생','', '**DEMO / FIXTURE_REPLAY / 실제 LIVE 출력 아님. 사람 승인·저장·견적 진행 없음.**','',f"Project `{output['project_id']}` · revision {output['project_revision']} · Snapshot `{output['snapshot_id']}`",'',output['production_summary'],'',f"판정 {output['decision']} · 업무 상태 REVIEW_REQUIRED · can_submit_estimate=false",'', '날짜는 원본 고정 합성 시나리오의 날짜이며 12월9일 발표일에 맞춰 변경하지 않았다.']
    for option in output['options']:
        lines+=['',f"## Option {option['option_id']} — {option['title']}",'',option['production_scope'], '',f"결과물: {option['deliverable_spec']}",f"후반 범위: {option['post_production_scope']}",f"장단점: {option['tradeoff']}",'','| 구분 | 항목 | 수량 | 일수 | 작업일 | 단가 참조 |','|---|---|---:|---:|---|---|']
        for kind in ('crew','equipment','post_production'):
            for item in option[kind]:
                rate=item.get('rate_ref') or {}
                lines.append(f"| {kind} | {item['name']} | {item['quantity']} | {item['days']} | {', '.join(item['work_dates'])} | {rate.get('rate_id','미확정')} v{rate.get('rate_version','-')} |")
        lines+=['','### 일정','', '```json',json.dumps(option['schedule'],ensure_ascii=False,indent=2),'```','','### 위험·가정','']
        lines += [f"- {r['description']} → {r['mitigation']} ({r['severity']}, {r['state']})" for r in option['risks']]
        lines += ['- '+a for a in option['assumptions']]
    lines+=['','## 근거와 검토 조건','', '근거: '+', '.join(output['evidence_ids']),'출처 참조: '+', '.join(output['source_refs']),'','가격 합계는 계산하지 않았다. 예비비·Producer Fee 금액은 null, 정책 pending_review. 가용성은 unverified.','']
    lines += ['- '+b for b in output['handoff']['blockers']]
    write(folder,'PRODUCTION_PLAN_PREVIEW.md','\n'.join(lines)+'\n')
    after={str(p.relative_to(ROOT)):digest(p) for p in sources}
    report=dict(timestamp=datetime.now(timezone(timedelta(hours=9))).isoformat(),mode='OFFLINE_DEMO',response_origin='FIXTURE_REPLAY_AND_DETERMINISTIC_STOP',runtime_changed=False,live_requests=0,backend_http_requests=0,backend_writes=0,estimator_dispatches=0,cases=rows,scenario_checks_passed=sum(r['verification']=='PASS' for r in rows),scenario_checks_total=len(rows),contract_shape_checks=checks,source_hashes=before,source_preserved=before==after,remaining={'backend_db':'NOT_TESTED','estimator_execution':'NOT_TESTED','pm_execution':'NOT_TESTED','frontend_browser':'NOT_TESTED','team_contract_approval':'REVIEW_REQUIRED','human_evaluation':'NOT_TESTED'})
    write(folder,'report.json',report)
    write(folder,'manifest.json',[dict(name=p.name,size=p.stat().st_size,sha256=digest(p)) for p in sorted(folder.iterdir()) if p.is_file()])
    print(json.dumps({'output':str(folder),'scenario_checks':f"{report['scenario_checks_passed']}/{len(rows)}",'source_preserved':before==after,'cases':rows,'contract_shape_checks':checks},ensure_ascii=False,indent=2))
    return 0 if all(r['verification']=='PASS' for r in rows) and before==after and all(c['status']=='PASS' for c in checks) else 1

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,help='New directory; existing directories are refused')
    args=parser.parse_args()
    sys.exit(asyncio.run(main(Path(args.output).resolve())))
