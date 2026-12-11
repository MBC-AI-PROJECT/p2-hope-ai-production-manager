"""Present the validated Communication result in existing PM report fields.

No new Agent, inference model, permission, approval or persistence. A purpose is
quoted only from an explicitly labelled customer line, never inferred from type.
"""
import re

LABELS={'video_type':'영상 종류','deliverable_spec':'납품 범위','budget_krw':'희망 예산',
        'shoot_date':'촬영 시작일','location_label':'촬영 장소','delivery_date':'납품 희망일'}
QUESTIONS={'video_type':'어떤 종류의 영상을 제작하고 싶으신가요?',
           'deliverable_spec':'필요한 영상의 길이, 편수, 화면 비율과 납품 파일 형식을 알려주세요.',
           'budget_krw':'생각하고 계신 제작 예산 범위를 알려주세요.',
           'shoot_date':'희망 촬영일 또는 가능한 촬영 기간을 알려주세요.',
           'location_label':'촬영 장소가 정해졌나요? 정해졌다면 알려주세요.',
           'delivery_date':'최종 영상을 받으셔야 하는 날짜를 알려주세요.'}


def present_business_report(report):
    """Keep machine field IDs and V3.4 shape; add no unsigned input or claims."""
    if report.get('status')!='REVIEW_REQUIRED':return report
    message=report['context']['messages'][0]
    body=message['body']
    purposes=re.findall(r'(?m)^\s*(?:영상 제작 목적|제작 목적|목적)\s*[:：]\s*([^\r\n]+)',body)
    purposes=list(dict.fromkeys(p.strip() for p in purposes if p.strip()))
    purpose=' / '.join('“'+p+'”' for p in purposes) if purposes else '미확인 — 고객에게 제작 목적 확인 필요'
    values=report['confirmed_conditions']
    def display(field):
        value=values.get(field)
        if value is None:return '미확인'
        return f'{value:,}원' if field=='budget_krw' and type(value) is int else str(value)
    draft=report['client_questions_draft']
    # Only localize the deterministic test model's generic field-name questions.
    if report['source']=='deterministic_fake':
        for question in draft['questions']:
            if question.get('field') in QUESTIONS:question['text']=QUESTIONS[question['field']]
    has_form = 'requirement_conflicts' in report
    # Use the validated field list so free-text model drafts cannot repeat answered questions.
    if has_form:
        draft['questions'] = [
            dict(question, text=QUESTIONS[question['field']])
            for question in draft['questions'] if question['field'] in report['missing_information']
        ]
    questions=[q['text'] for q in draft['questions']]
    if not purposes:questions.insert(0,'이 영상으로 이루고 싶은 목적과 주요 시청 대상을 알려주세요.')
    missing=[LABELS.get(field,field) for field in report['missing_information']]
    if not purposes:missing.insert(0,'제작 목적·주요 시청 대상')
    if len(purposes)>1:
        questions.insert(0,'여러 제작 목적 중 가장 우선하는 목적을 확인해 주세요.')
    provided='\n'.join(f'- {LABELS.get(k,k)}: {display(k)}' for k in values) or '- 구조화해서 확인된 제작 조건 없음'
    question_text='\n'.join(f'{i}. {q}' for i,q in enumerate(questions,1)) or '현재 분석 항목 외에 추가 요구사항이 있는지 확인해 주세요.'
    conflicts = report.get('requirement_conflicts', {})
    conflict_lines = '\n'.join(
        f'- {LABELS[field]}: 입력 폼 {pair["form"]} / 문의 원문 분석 {pair["message"]}'
        for field, pair in conflicts.items()
    )
    review = '\n\n관리자 검토 필요 — 입력값 불일치\n' + conflict_lines if conflicts else ''
    report['inquiry_summary']=(
        f'고객의 제작 목적 (명시한 원문)\n{purpose}\n\n'
        f'요청한 영상 및 납품 범위\n영상 종류: {display("video_type")}\n납품 범위: {display("deliverable_spec")}\n\n'
        f'고객이 제공한 정보\n{provided}{review}\n\n고객 문의 원문:\n{body}\n\n'
        f'부족한 정보\n{", ".join(missing) if missing else "현재 분석 항목에서 누락 없음 — 관리자 확인 필요"}\n\n'
        f'고객에게 확인할 질문\n{question_text}\n\n'
        '다음 업무 제안\n관리자가 분석과 질문 초안을 검토하고 고객 전달 여부를 결정해 주세요. '
        '고객 답변 확인 후 제작 계획과 예비 견적 검토를 진행할 수 있습니다.\n'
        '상태: 내부 검토용 초안. 승인·고객 발송·견적 확정은 수행하지 않았습니다.')
    if has_form or report['source']=='deterministic_fake':
        draft['draft']['body']=('문의 감사합니다. 다음 제작 조건을 확인했습니다.\n'+provided+
            '\n\n추가로 확인 부탁드립니다.\n'+question_text+
            '\n제작 가능 일정과 견적은 내부 검토 후 안내드리겠습니다.')
    report['analysis_limits'].append('제작 목적은 고객이 목적: 또는 제작 목적:으로 명시한 문구만 인용하며 의미를 추정하지 않습니다.')
    return report
