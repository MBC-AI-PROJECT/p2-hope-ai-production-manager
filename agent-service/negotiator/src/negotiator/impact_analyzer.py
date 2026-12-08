"""검증된 요청의 정성적 영향만 제안한다. 단가·세금·확정 비용은 계산하지 않는다."""
from .schema_validation import validate

DIMENSIONS={
    'budget':['scope','cost','quality','approval'],
    'shoot_days':['schedule','resources','cost','approval'],
    'crew':['resources','schedule','cost','quality','approval'],
    'equipment':['resources','cost','quality','approval'],
    'location':['schedule','resources','cost','approval'],
    'deliverables':['scope','schedule','resources','cost','quality','approval'],
    'revision_rounds':['scope','schedule','resources','cost','approval'],
    'delivery_date':['schedule','resources','cost','quality','approval'],
    'discount':['cost','approval'],
    'other':['scope','schedule','resources','cost','quality','approval'],
}


def analyze_impacts(assessments):
    impacts=[]
    for assessment in assessments:
        if assessment['status']!='verified': continue
        candidate=assessment['candidate']; category=candidate['category']
        before=assessment['verified_before']; after=assessment['verified_after']
        if before==after: continue
        direction='unknown'
        if category in ('shoot_days','crew','equipment','deliverables','revision_rounds'):
            if candidate['operation'] in ('increase','add') or after['kind']=='unlimited': direction='potentially_up'
            elif candidate['operation'] in ('decrease','remove'): direction='potentially_down'
        rationale={
            'budget':'요청 예산은 비용 확정값이 아닙니다. 범위·우선순위·품질 유지 가능성과 재계획·재견적을 검토해야 합니다.',
            'deliverables':'납품 범위 증가에 따른 Scope Creep, 편집·색보정·자막 및 납품 일정과 추가 제작 비용 검토가 필요합니다.',
            'revision_rounds':'수정 범위 변경은 후반 작업·일정·비용과 승인 조건에 영향을 줄 수 있으며 무제한 작업을 수락하지 않습니다.',
            'discount':'고객 희망 할인율만 기록합니다. 정책과 Backend 계산·사람 검토 없이 할인을 적용하지 않습니다.',
            'shoot_days':'촬영 일정·인력 일수·장비 대여·후반 작업·납품 일정 및 비용 영향을 검토해야 합니다.',
            'equipment':'장비 호환성·제작 범위·추가 인력·후반 작업과 비용 영향을 확인해야 합니다. 사용 가능성과 금액을 확정하지 않습니다.',
            'location':'이동 시간·운송·촬영 허가·현장 설비와 일정·비용 영향을 확인해야 합니다. 허가와 실행 가능성을 확정하지 않습니다.',
        }.get(category,'제작 범위·자원·일정·품질 및 승인 조건의 영향을 검토해야 합니다. 금액과 실행 가능성을 확정하지 않습니다.')
        if category=='shoot_days' and candidate['operation']=='decrease':
            rationale+=' 최소 구속 일수·기존 계약·취소 조건을 확인해야 하며 촬영일 감소에 비례한 금액 인하를 보장하지 않습니다.'
        item=dict(change_id=candidate['change_id'],dimensions=DIMENSIONS[category],cost_direction=direction,
            requires_plan_review=category!='discount',requires_estimate_review=True,rationale=rationale,source_refs=assessment['source_refs'])
        validate('Impact',item); impacts.append(item)
    return impacts
