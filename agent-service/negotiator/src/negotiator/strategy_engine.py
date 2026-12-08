"""분류·검증된 영향에서 대안을 제안한다. 실행·승인·금액 확정은 하지 않는다."""
from .schema_validation import validate


def propose_strategies(classification,assessments,impacts):
    kind=classification['response_type']; refs=classification['source_refs']
    plans=[]; questions=[]
    def add(code,proposal,tradeoffs):
        plans.append(dict(strategy_id='strategy-'+str(len(plans)+1),kind=code,proposal=proposal,
            tradeoffs=tradeoffs,prerequisites=['사람 검토 및 관련 Backend 검증 전 실행할 수 없습니다.'],source_refs=refs))
    if kind=='no_response':
        add('wait','추가 고객 응답을 기다리고 관측 기간을 검토합니다. 침묵을 승인으로 해석하지 않습니다.',['진행 일정이 지연될 수 있습니다.'])
    elif kind=='rejected':
        add('review_rejection','거절 사유와 후속 방향을 사람이 검토하도록 제안합니다. 자동 취소하지 않습니다.',[])
    elif kind=='explicit_acceptance':
        add('review_acceptance','최신 견적·전달·내부 승인·미해결 조건 및 고객 근거를 사람이 검토하도록 제안합니다. 계약을 확정하지 않습니다.',[])
    elif kind=='conditional_acceptance':
        add('clarify','조건을 보존하고 조건 충족 여부와 변경 범위를 재확인합니다. 최종 승인으로 처리하지 않습니다.',[])
        questions.append('승인의 전제가 되는 조건과 각 조건의 확인 기준은 무엇인가요?')
    if classification['completeness']=='incomplete' or any(a['status']!='verified' for a in assessments):
        add('clarify','불명확한 표현·기존 조건·요청 근거를 추가 확인한 뒤 다시 분석합니다.',[])
        questions.append('변경 대상, 기존 값, 요청 값과 근거를 구체적으로 확인해 주시겠어요?')
    elif kind=='question' and not impacts:
        add('maintain_scope','기존 제작 범위를 유지하며 검증 가능한 정보로 질문에 답변할 것을 제안합니다. 재계획·재견적을 요청하지 않습니다.',[])
    if impacts:
        categories={a['candidate']['category'] for a in assessments if a['status']=='verified'}
        if 'budget' in categories:
            add('maintain_scope','현재 제작 범위와 기존 견적을 유지하는 대안을 함께 검토합니다. 고객 요청 예산에 맞췄다고 주장하지 않습니다.',['기존 제안과 고객 희망 예산의 차이를 해소해야 합니다.'])
            add('adjust_scope','고객 우선순위를 확인하고 제작 범위·인력·장비·후반 납품 범위 조정을 Producer가 검토하도록 제안합니다. 예산 충족을 보장하지 않습니다.',['범위를 줄이면 품질이나 납품 구성이 달라질 수 있습니다.'])
            questions.append('반드시 유지해야 하는 제작 요소와 조정 가능한 우선순위는 무엇인가요?')
        if any(i['requires_plan_review'] for i in impacts):
            add('review_schedule','Producer의 재계획 검토를 제안합니다. 촬영·후반 작업·납품 일정 및 자원 가용성을 확인해야 합니다.',['추가 작업은 일정에 영향을 줄 수 있습니다.'])
        if any(i['requires_estimate_review'] for i in impacts):
            add('review_pricing','Estimator의 수정 견적과 Backend 계산·정책 검증 및 사람 검토를 제안합니다. 추가 비용이나 할인 가능 여부를 확정하지 않습니다.',['범위와 비용 사이의 조정이 필요할 수 있습니다.'])
    if not plans:
        add('clarify','고객 의도를 사람이 확인한 뒤 후속 방향을 정할 것을 제안합니다.',[])
        questions.append('원하시는 후속 조치를 구체적으로 알려 주시겠어요?')
    for strategy in plans: validate('Strategy',strategy)
    return plans,questions
