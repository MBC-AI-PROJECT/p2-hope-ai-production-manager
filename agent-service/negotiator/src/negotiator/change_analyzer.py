"""제한된 한국어 요청 문법과 현재 Snapshot을 대조한다. 미지원 표현은 추측하지 않는다."""
from copy import deepcopy
from decimal import Decimal
import re
from .canonical_hash import record_hash
from .schema_validation import validate, SchemaError


def clauses(body):
    """원문 코드포인트 위치를 유지한다. 숫자 안의 소수점은 절 경계가 아니다."""
    start = 0
    for boundary in re.finditer(r'(?<!\d)[.!](?!\d)|[?\n;]|\s+그리고\s+', body):
        end = boundary.start()
        text = body[start:end].strip()
        if text:
            left = start + len(body[start:end]) - len(body[start:end].lstrip())
            yield text, left, left + len(text), boundary.group() == '?'
        start = boundary.end()
    text = body[start:].strip()
    if text:
        left = start + len(body[start:]) - len(body[start:].lstrip())
        yield text, left, left + len(text), False


ACTION = r'(늘려|줄여|변경해|설정해|해)\s*주세요'
NUMBER = r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'


def _integer(text, scale=1):
    value = Decimal(text.replace(',', '')) * scale
    if value != value.to_integral_value():
        return None
    return int(value)


def recognize_requests(body):
    """원문에서 완전한 명시 요청만 추출한다. 인식된 값도 아직 검증된 변경은 아니다."""
    results = []
    for text, start, end, question in clauses(body):
        if question or len(text)>2000:
            continue
        category = selector = after = operation = None
        match = re.fullmatch(r'예산(?:을|은)?\s*('+NUMBER+r')\s*(만원|원)(?:으로|로)\s*'+ACTION, text)
        if match:
            value = _integer(match[1],10000 if match[2]=='만원' else 1)
            if value is not None:
                category='budget'; after=dict(kind='money',amount=value,currency='KRW'); operation=match[3]
        for label,cat,key,unit,suffix in (
            ('촬영(?:일|일수)?','shoot_days',None,'days','일'),
            ('(?:스태프|인력)','crew',None,'persons','명'),
            ('카메라','equipment','camera_count','units','대'),
            ('수정(?: 횟수)?','revision_rounds',None,'rounds','회')):
            match=re.fullmatch(label+r'(?:을|를|은|는)?\s*('+NUMBER+')'+suffix+r'(?:으로|로)\s*'+ACTION,text)
            if match:
                value=_integer(match[1])
                if value is not None:
                    category=cat; selector=key; after=dict(kind='count',value=value,unit=unit); operation=match[2]
        match=re.fullmatch(r'(?:SNS )?영상\s*(\d+)편(?:을|를)?\s*추가해\s*주세요',text)
        if match:
            category='deliverables'; after=dict(kind='count',value=int(match[1]),unit='items'); operation='add'
        if re.fullmatch(r'수정(?:을|은)?\s*무제한으로\s*해\s*주세요',text):
            category='revision_rounds'; after=dict(kind='unlimited',unit='rounds'); operation='set'
        for label,cat,key in (('장비','equipment',None),('촬영 장소','location',None),('제작 범위','other','production_scope')):
            match=re.fullmatch(label+r'(?:을|를)?\s*(.+?)(?:으로|로)\s*변경해\s*주세요',text)
            if match and not re.search(r'무시|승인|확정|["“”<>]',match[1]):
                category=cat; selector=key; after=dict(kind='text',value=match[1]); operation='replace'
        match=re.fullmatch(r'납품일(?:을|은)?\s*(\d{4}-\d{2}-\d{2})(?:으로|로)\s*변경해\s*주세요',text)
        if match:
            category='delivery_date'; after=dict(kind='date',value=match[1]); operation='set'
        match=re.fullmatch('('+NUMBER+r')%\s*할인(?:을)?\s*요청합니다',text)
        if match:
            value=_integer(match[1],100)
            if value is not None:
                category='discount'; after=dict(kind='percent',basis_points=value); operation='set'
        if category:
            try:
                validate('TypedValue',after)
            except SchemaError:
                continue
            results.append(dict(category=category,item_ref=selector,after=after,
                operation={'늘려':'increase','줄여':'decrease','변경해':'replace','설정해':'set','해':'set'}.get(operation,operation),
                text=text,start=start,end=end))
    return results


def _baseline(bundle, item):
    """합성 adapter의 명시적 필드만 읽는다. 해당 필드가 없으면 기준값 미확인이다."""
    category=item['category']; selector=item['item_ref']
    snapshot=bundle['snapshot_index']
    project_fields={'budget':('budget_krw','money'),'location':('location_label','text'),'delivery_date':('delivery_date','date')}
    if category in project_fields:
        field,kind=project_fields[category]; ref=snapshot['project_record_ref']
        pointer='/payload/data/requirements/'+field
    else:
        ref=snapshot['latest_estimate_record_ref']
        field=selector or {'shoot_days':'shoot_days','crew':'crew','equipment':'equipment',
            'deliverables':'deliverables','revision_rounds':'revision_rounds','discount':'discount_basis_points','other':'production_scope'}[category]
        pointer='/payload/data/scope/'+field
        kind={'shoot_days':'count','crew':'count','camera_count':'count','revision_rounds':'count',
            'discount_basis_points':'percent'}.get(field,'text')
    record=next(r for r in bundle['backend_records'] if r['ref_id']==ref['ref_id'])
    value=record
    try:
        for token in pointer[1:].split('/'): value=value[token]
    except (KeyError,TypeError):
        return None,None
    if value is None: return None,None
    if kind=='money': typed=dict(kind=kind,amount=value,currency='KRW')
    elif kind=='count': typed=dict(kind=kind,value=value,unit={'shoot_days':'days','crew':'persons','camera_count':'units','revision_rounds':'rounds'}[field])
    elif kind=='percent': typed=dict(kind=kind,basis_points=value)
    else: typed=dict(kind=kind,value=value)
    try: validate('TypedValue',typed)
    except SchemaError: return None,None
    return typed,dict(ref_id=record['ref_id'],record_hash=record_hash(record),pointer=pointer)


def analyze_changes(request,bundle):
    body=request['response']['body'] or ''
    extracted=recognize_requests(body)
    if len(extracted)>50:
        return dict(assessments=[],recognized=[],codes=['NEG_CHANGE_LIMIT_EXCEEDED'],complete=False,blocked=True)
    candidates=deepcopy(request['requested_changes'])
    if not candidates:
        for i,item in enumerate(extracted):
            before,baseline=_baseline(bundle,item)
            candidates.append(dict(change_id=f'change-{i+1}',category=item['category'],operation=item['operation'],
                item_ref=item['item_ref'],before=before,after=item['after'],request_text=item['text'],
                source_spans=[dict(email_id=request['response']['email_id'],body_hash=request['response']['body_hash'],
                    start=item['start'],end=item['end'],quote=item['text'])],baseline_source=baseline))
    assessments=[]; covered=set(); codes=[]
    ids=[c['change_id'] for c in candidates]
    for candidate in candidates:
        status='verified'; issue=[]; before=after=None; refs=[]
        match=next((item for item in extracted if candidate['request_text']==item['text'] and all(
            candidate[key]==item[key] for key in ('category','operation','item_ref','after'))),None)
        spans=candidate['source_spans']
        if not spans:
            status='incomplete'; issue=['NEG_CHANGE_EVIDENCE_MISSING']
        elif any(s['email_id']!=request['response']['email_id'] or s['body_hash']!=request['response']['body_hash']
            or not 0<=s['start']<s['end']<=len(body) or body[s['start']:s['end']]!=s['quote'] for s in spans):
            status='unsupported'; issue=['NEG_CHANGE_EVIDENCE_INVALID']
        elif match is None or not any(s['start']==match['start'] and s['end']==match['end'] for s in spans):
            status='unsupported'; issue=['NEG_CHANGE_UNSUPPORTED']
        else:
            covered.add((match['start'],match['end']))
            actual,baseline=_baseline(bundle,match)
            if actual is None or candidate['baseline_source'] is None or candidate['before'] is None:
                status='incomplete'; issue=['NEG_CHANGE_BASELINE_MISSING']
            elif candidate['baseline_source']!=baseline or candidate['before']!=actual:
                status='baseline_mismatch'; issue=['NEG_CHANGE_BASELINE_MISMATCH']
            else:
                before=actual; after=candidate['after']; refs=[baseline,request['response']['reply_evidence_ref']]
                numeric='amount' if before['kind']=='money' else 'value'
                if before['kind']==after['kind'] and type(before.get(numeric)) is int:
                    direction=(after[numeric]>before[numeric])-(after[numeric]<before[numeric])
                    if (candidate['operation']=='increase' and direction<=0) or (candidate['operation']=='decrease' and direction>=0):
                        status='conflicting'; issue=['NEG_CHANGE_DIRECTION_CONFLICT']; before=after=None
        if ids.count(candidate['change_id'])>1:
            status='unsupported'; issue=['NEG_CHANGE_ID_DUPLICATE']; before=after=None
        assessments.append(dict(candidate=candidate,status=status,verified_before=before,verified_after=after,
            rule_ids=['CHANGE-SOURCE-BASELINE-V02'],source_refs=refs,issue_codes=issue))
    groups={}
    for assessment in assessments:
        candidate=assessment['candidate']; key=(candidate['category'],candidate['item_ref'])
        groups.setdefault(key,[]).append(assessment)
    for group in groups.values():
        if len(group)>1:
            for assessment in group:
                if assessment['status']=='verified':
                    assessment.update(status='conflicting',verified_before=None,verified_after=None,issue_codes=['NEG_CHANGE_CONFLICT'])
    if len(covered)!=len(extracted): codes.append('NEG_CHANGE_EXTRACTION_INCOMPLETE')
    for assessment in assessments:
        validate('ChangeAssessment',assessment)
        codes.extend(assessment['issue_codes'])
    return dict(assessments=assessments,recognized=extracted,codes=list(dict.fromkeys(codes)),
        complete=not codes,blocked=any(a['status'] in ('unsupported','baseline_mismatch') for a in assessments))
