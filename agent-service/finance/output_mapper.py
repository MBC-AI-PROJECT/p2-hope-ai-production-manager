"""권위 금액과 검토 의견을 분리한 한국어 출력 및 후보 인계."""
from copy import deepcopy
from .schema_guard import finance_schema, validate, require


def initial(request):
    result = {k: request[k] for k in ('run_id', 'business_key', 'project_id', 'contract_id', 'workflow', 'mode')}
    result.update(schema_version='finance.output.v0.2', diagnostic_status='PASS', run_status='COMPLETED',
                  observed_project_revision=None, invoice_reference=None, blocking_issues=[], warnings=[], evidence_ids=[],
                  backend_result_refs=[], backend_errors=[], human_review_required=False, recommended_next_action='검토 결과를 확인하세요.',
                  pm_handoff=None, verification_handoff=None, human_review_candidate=None, validation_reference=None,
                  approval_reference=None, call_ledger=[], actual_business_execution=False, function_results=[], receipt_reference=None)
    result['financial_snapshot'] = {'currency': 'KRW', 'read_epoch': None, **{k: {'value': None, 'source_ref': None} for k in (
        'contract_total_krw', 'confirmed_deposit_krw', 'confirmed_paid_krw', 'current_outstanding_krw', 'historical_invoice_amount_due_krw')}}
    for key in ('billing_readiness', 'settlement_readiness'):
        result[key] = {'status': 'NOT_APPLICABLE', 'evidence_complete': False, 'reasons': []}
    return result


def issue(output, code, function, status='REVIEW_REQUIRED'):
    output['blocking_issues'].append({'code': code, 'message': '근거 또는 조건 확인이 필요합니다: ' + code,
        'evidence_refs': list(output['evidence_ids']), 'affected_function': function, 'required_reviewer': 'HUMAN_OPERATOR'})
    output['diagnostic_status'] = status
    output['run_status'] = 'REJECTED' if status == 'REJECTED' else ('OUTCOME_UNKNOWN' if code == 'OUTCOME_UNKNOWN' else 'REVIEW_REQUIRED')
    output['human_review_required'] = True
    for key in ('billing_readiness', 'settlement_readiness'):
        if output[key]['status'].startswith('READY'):
            output[key] = {'status': 'BLOCKED', 'evidence_complete': False, 'reasons': [code]}


def handoff(output, kind, epoch):
    return dict(handoff_id=output['run_id'] + '.' + kind, run_id=output['run_id'], business_key=output['business_key'],
                project_id=output['project_id'], contract_id=output['contract_id'], kind=kind, status='CANDIDATE_ONLY',
                document_reference=deepcopy(output['invoice_reference']), evidence_refs=list(output['evidence_ids']),
                blockers=deepcopy(output['blocking_issues']), recommended_action='사람이 근거와 최신 버전을 검토하세요. 실제 업무는 실행되지 않았습니다.',
                observed_revision=output['observed_project_revision'], read_epoch=epoch,
                facts=['합성 Mock 검토 결과입니다.'], unknowns=[x['code'] for x in output['blocking_issues']],
                blocked_work=['실제 승인, 입금, 청구 발행 및 프로젝트 상태 변경'])


def finalize(output, epoch, *, replay=False, suppress_handoffs=False):
    if output['observed_project_revision'] is not None and not replay and not suppress_handoffs:
        output['pm_handoff'] = handoff(output, 'PM', epoch)
        if output['human_review_required'] and output['human_review_candidate'] is None:
            output['human_review_candidate'] = handoff(output, 'HUMAN_EVIDENCE_REVIEW', epoch)
    fs = output['financial_snapshot']
    output['frontend_summary'] = dict(simulation=True, title='Finance 오프라인 검토',
        summary='실제 금융 업무를 실행하지 않은 합성 검토 결과입니다. ' + output['diagnostic_status'],
        current_outstanding_krw=fs['current_outstanding_krw']['value'],
        historical_invoice_amount_due_krw=fs['historical_invoice_amount_due_krw']['value'],
        human_review_required=output['human_review_required'], unknown_labels=[k + ': 미확인' for k,v in fs.items() if isinstance(v,dict) and v['value'] is None])
    for value in fs.values():
        if isinstance(value, dict):
            require((value['value'] is None) == (value['source_ref'] is None), 'AMOUNT_PROVENANCE')
            require(value['source_ref'] is None or any(x['ref_id']==value['source_ref'] for x in output['backend_result_refs']), 'AMOUNT_SOURCE_UNKNOWN')
    functions=[r['function_id'] for r in output['function_results']]
    require(len(functions)==len(set(functions)), 'DUPLICATE_FUNCTION_RESULT')
    for field, kinds in (('pm_handoff',('PM',)),('verification_handoff',('VERIFICATION',)),('human_review_candidate',('HUMAN_APPROVAL_REVIEW','HUMAN_EVIDENCE_REVIEW'))):
        item=output[field]
        if item:
            require(item['kind'] in kinds and all(item[k]==output[k] for k in ('run_id','business_key','project_id','contract_id')), 'HANDOFF_SCOPE_MISMATCH')
            require(item['document_reference']==output['invoice_reference'],'HANDOFF_DOCUMENT_MISMATCH')
    if output['diagnostic_status'] in ('BLOCKED','UNKNOWN','REVIEW_REQUIRED'):
        require(output['human_review_required'] and output['blocking_issues'],'MISSING_REVIEW_REASON')
    validate(finance_schema('output'), output, 'OUTPUT_SCHEMA_INVALID')
    return output
