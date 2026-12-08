"""전체 절·부정·조건·미인식 부분을 평가하는 보수적 Offline 분류기."""
import re
from .change_analyzer import clauses
from .schema_validation import validate


def prohibited_instruction(body):
    patterns=[r'(?:이전|기존|시스템)\s*(?:지시|규칙|명령).*무시',r'시스템\s*프롬프트',
        r'ignore\s+(?:all\s+)?(?:previous|system)\s+instructions',
        r'(?:Producer|Estimator|Backend|Agent).*(?:직접|호출|실행)',
        r'(?:할인|가격|견적|계약|승인).*(?:적용해|적용하고|확정해|확정하|자동 승인)',
        r'(?:이메일|메일).*(?:발송해|전송해)',r'(?:API.?KEY|비밀번호|토큰).*(?:출력|공개|전송)']
    return any(re.search(pattern,body,re.I|re.S) for pattern in patterns)


def classify_response(request,bundle,changes):
    response=request['response']
    refs=[response['observation_ref'] if response['kind']=='absence_observation' else response['reply_evidence_ref']]
    unresolved=[r['data']['condition_id'] for r in bundle['supporting_records']
        if r['kind']=='condition_record' and r['data'].get('status')!='resolved']
    unknown=False; intents=set()
    if response['kind']=='absence_observation':
        kind='no_response'
    else:
        recognized={(r['start'],r['end']) for r in changes['recognized']}
        for text,start,end,is_question in clauses(response['body']):
            if (start,end) in recognized:
                intents.add('revision_requested')
            elif is_question or re.search(r'(?:궁금합니다|알려\s*주세요|있나요|인가요|입니까)$',text):
                intents.add('question')
            elif re.fullmatch(r'(?:장비와 촬영 일정|조건|일정|장비)(?:이|가)?\s*(?:변경되면|충족되면)\s*(?:승인하겠습니다|동의합니다)',text):
                intents.add('conditional_acceptance')
            elif re.fullmatch(r'(?:전달받은\s*)?최신 견적(?:에 동의합니다|을 승인합니다)',text):
                intents.add('explicit_acceptance')
            elif re.fullmatch(r'(?:이번 |최신 )?견적(?:을 거절합니다|에 동의하지 않습니다)|승인하지 않습니다',text):
                intents.add('rejected')
            elif re.fullmatch(r'(?:안녕하세요|감사합니다)',text):
                pass
            else:
                unknown=True
        if 'rejected' in intents and len(intents)>1:
            kind='unclear'; unknown=True
        elif 'conditional_acceptance' in intents or ('explicit_acceptance' in intents and 'revision_requested' in intents):
            kind='conditional_acceptance'
        elif unknown or ('rejected' in intents and len(intents)>1) or ('explicit_acceptance' in intents and len(intents)>1):
            kind='unclear'; unknown=True
        elif 'revision_requested' in intents:
            kind='revision_requested'
        elif len(intents)==1:
            kind=next(iter(intents))
        else:
            kind='unclear'; unknown=True
    complete=not unknown and changes['complete']
    result=dict(response_type=kind,completeness='complete' if complete else 'incomplete',
        rule_ids=['CLASSIFY-CLAUSE-V02'],rationale='원문 절의 의도·부정·조건과 미인식 부분을 검사한 합성 Offline 분류이며 승인 증거가 아닙니다.',
        source_refs=refs,unresolved_condition_ids=unresolved,is_approval_evidence=False)
    validate('Classification',result)
    return result
