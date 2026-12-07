"""검토 전에 업무 Step을 완성한다. 실행·승인·Review 발급은 하지 않는다."""
from copy import deepcopy
from .schema_validation import validate
from .journal import Journal, _Rejected

SUBJECT_FIELDS=('classification','change_assessments','impacts','strategies','questions','issues')
SAFE_ACTIONS=('CLARIFY_CUSTOMER','RESOLVE_CONTEXT','WAIT','REVIEW_POLICY')


def validate_steps(steps,output):
    for step in steps: validate('HandoffStep',step)
    try: Journal._validate_graph({'steps':steps})
    except _Rejected as error: raise ValueError(str(error)) from error
    ids={a['candidate']['change_id'] for a in output['change_assessments'] if a['status']=='verified'}
    if any(cid not in ids for s in steps for cid in s['change_ids']): raise ValueError('NEG_STEP_CHANGE_UNKNOWN')
    if output['outcome']=='REVIEW_REQUIRED' and any(s['action'] not in SAFE_ACTIONS+('REVIEW_ACCEPTANCE','REVIEW_REJECTION') for s in steps):
        raise ValueError('NEG_UNVERIFIED_STEP')


def make_steps(output):
    if output['outcome']=='BLOCKED' or output['classification'] is None: return []
    kind=output['classification']['response_type']; steps=[]
    ids=[a['candidate']['change_id'] for a in output['change_assessments'] if a['status']=='verified']
    def add(action,owner,reason,changes=None):
        steps.append(dict(step_id='STEP-'+str(len(steps)+1),action=action,suggested_owner=owner,
            depends_on=[],change_ids=changes or [],reason=reason,prerequisites=['사람 및 Backend 검증 전 실행 금지']))
    if kind=='no_response': add('WAIT','HUMAN','완전한 관측 범위의 무응답이며 승인으로 해석하지 않습니다.')
    elif kind=='rejected': add('REVIEW_REJECTION','HUMAN','거절 사유와 후속 방향을 검토합니다. 자동 취소하지 않습니다.')
    elif kind=='explicit_acceptance': add('REVIEW_ACCEPTANCE','HUMAN','최신 문서·전달·조건 및 고객 근거를 검토합니다. 계약을 확정하지 않습니다.')
    elif kind in ('question','unclear','conditional_acceptance') or output['outcome']=='REVIEW_REQUIRED':
        add('CLARIFY_CUSTOMER','HUMAN','고객 의도·조건·근거를 추가 확인합니다.')
    else:
        if any(i['requires_plan_review'] for i in output['impacts']): add('REVIEW_PRODUCTION_PLAN','PRODUCER','제작 범위·자원·일정의 재계획을 검토합니다.',ids)
        if any(i['requires_estimate_review'] for i in output['impacts']): add('REVIEW_ESTIMATE','ESTIMATOR','수정 견적 및 정책을 검토합니다. 가격을 확정하지 않습니다.',ids)
        if not steps: add('REVIEW_POLICY','HUMAN','정책과 변경 근거를 확인합니다.')
    validate_steps(steps,output)
    return steps


def make_subject(output):
    return {**{k:deepcopy(output[k]) for k in SUBJECT_FIELDS},'handoff_steps':make_steps(output)}


def pending_draft(output):
    if output['classification'] is None: return []
    action='WAIT' if output['classification']['response_type']=='no_response' else 'CLARIFY_CUSTOMER'
    return [dict(step_id='DRAFT-1',action=action,suggested_owner='HUMAN',depends_on=[],change_ids=[],
        reason='검토 대기 중 확인·대기 초안입니다. 최종 Handoff가 아닙니다.',prerequisites=['사람 검토 필요'])]
