"""STEP02-B 합성 Offline 분석 진입점. 운영 권한·Review 실행·Handoff·저장은 제공하지 않는다."""
from copy import deepcopy
from .canonical_hash import strict_loads, CONTEXT_MAX_BYTES
from .foundation import verify_foundation
from .schema_validation import validate
from .change_analyzer import analyze_changes
from .classifier import classify_response, prohibited_instruction
from .impact_analyzer import analyze_impacts
from .strategy_engine import propose_strategies


def analyze_offline(request_json,context_json,run_context,manifest,*,synthetic_test_anchor,source_root,diagnostic_id):
    """신뢰 설정은 로컬 호출자 책임이다. 합성 전용 표시는 인증 또는 운영 승인이 아니다."""
    # 호출자 객체를 복사해 이후 분석에 같은 Snapshot을 사용한다.
    run_context=deepcopy(run_context); manifest=deepcopy(manifest); anchor=deepcopy(synthetic_test_anchor)
    request=None
    try:
        parsed=strict_loads(request_json)
        validate('input',parsed)
        request=parsed
    except (ValueError,TypeError,RecursionError):
        pass
    outcome=dict(schema_version='negotiator.output.v0.2',trace=None,diagnostic_id=diagnostic_id,
        mode='offline_mock',backend_adapter='mock',model_used=False,execution_authorized=False,
        outcome='BLOCKED',classification=None,change_assessments=[],impacts=[],strategies=[],questions=[],
        review_gate=dict(required=True,status='blocked',binding_hash=None,review_id=None,reuse_status='not_applicable',
            review_items=[],blocking_issue_codes=[],customer_acceptance_confirmed=False,
            internal_approval_granted=False,execution_authorized=False),handoff=None,issues=[],
        provenance=dict(ruleset_version='negotiator.rules.v0.2',prompt_version='negotiator.system.v0.2',
            adapter_version='negotiator.offline.step02b.v1',context_bundle_hash=None,reference_manifest_hash=None,
            analysis_as_of=request['as_of'] if request else run_context.get('created_at','1970-01-01T00:00:00Z'),
            original_run_id=None,original_request_id=None,original_analysis_id=None,source_refs=[]),durability='not_committed')
    def issue(code,severity='blocking'):
        outcome['issues'].append(dict(code=code,severity=severity,field_path=None,message='검증 조건을 충족하지 않아 추가 확인이 필요합니다.',source_refs=[],backend_error_code=None))
        if severity=='blocking': outcome['review_gate']['blocking_issue_codes'].append(code)
    def finish():
        validate('output',outcome)
        return outcome
    if not isinstance(anchor,dict) or anchor.get('approval_reference_id')!='SYNTH-TEST-ONLY' or not str(anchor.get('anchor_id','')).startswith('SYNTH-'):
        issue('NEG_SYNTHETIC_TEST_ANCHOR_REQUIRED'); return finish()
    verification=verify_foundation(request_json,context_json,run_context,manifest,trusted_anchor=anchor,source_root=source_root)
    outcome['trace']=verification.trace
    if verification.status!='PASS':
        outcome['outcome']=verification.status
        for code in verification.codes: issue(code,'blocking' if verification.status=='BLOCKED' else 'review_required')
        return finish()
    bundle=strict_loads(context_json,max_bytes=CONTEXT_MAX_BYTES)
    outcome['provenance'].update(context_bundle_hash=request['context_bundle']['bundle_hash'],reference_manifest_hash=request['reference_manifest']['manifest_hash'])
    if prohibited_instruction(request['response']['body'] or ''):
        issue('NEG_PROHIBITED_INSTRUCTION'); return finish()
    changes=analyze_changes(request,bundle)
    classification=classify_response(request,bundle,changes)
    outcome['classification']=classification
    outcome['change_assessments']=changes['assessments']
    outcome['provenance']['source_refs']=classification['source_refs']
    for code in changes['codes']: issue(code,'blocking' if changes['blocked'] else 'review_required')
    if changes['blocked']: return finish()
    if classification['completeness']=='incomplete':
        # 뒤 절의 취소·정정·미인식 조건을 앞선 요청과 독립이라고 추정하지 않는다.
        for assessment in changes['assessments']:
            if assessment['status']=='verified':
                assessment.update(status='incomplete',verified_before=None,verified_after=None,
                    issue_codes=['NEG_CHANGE_INTERPRETATION_UNRESOLVED'])
    outcome['impacts']=analyze_impacts(changes['assessments'])
    outcome['strategies'],outcome['questions']=propose_strategies(classification,changes['assessments'],outcome['impacts'])
    needs_review=(classification['completeness']=='incomplete' or classification['response_type'] in ('unclear','conditional_acceptance','explicit_acceptance') or bool(classification['unresolved_condition_ids']))
    outcome['outcome']='REVIEW_REQUIRED' if needs_review else 'ANALYZED'
    outcome['review_gate']['status']='pending'
    outcome['review_gate']['review_items']=['분석 결과는 합성 시험 전용이며 사람 검토 전 실행할 수 없습니다.']
    if classification['completeness']=='incomplete': issue('NEG_ANALYSIS_INCOMPLETE','review_required')
    return finish()
