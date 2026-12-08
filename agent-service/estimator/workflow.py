"""Deterministic offline workflow; reviews are supplied by the host, never authored here."""
import ast
from copy import deepcopy
from datetime import date, timedelta
from hashlib import sha256
import json

from .contracts import (ROOT, ContractError, api_schema, validate, validate_context,
                        validate_response, validate_result, validate_wire)
from .mock_backend import MOCK_TOKEN, MockBackend


def review_hash(context):
    """Local Python JSON hash, NOT the Backend canonical document hash.

    Project revision alone is excluded: a state transition can increment it without
    altering input. Snapshot, complete plan, requirements and emails remain bound.
    """
    plan = deepcopy(context['plan'])
    plan.pop('project_revision', None)
    bound = {key: context[key] for key in ('plan_id', 'plan_version', 'requirements',
                                         'email_snapshot', 'equipment_confirmations')}
    bound['plan'] = plan
    try:
        encoded = json.dumps(bound, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':'), allow_nan=False).encode('utf-8')
    except (UnicodeError, ValueError) as exc:
        raise ContractError('INVALID_INPUT', '계획 검토 입력에 유효하지 않은 JSON/Unicode 값이 있습니다.') from exc
    return sha256(encoded).hexdigest()


def check_review(context):
    record = context['review']
    expected = dict(synthetic=True, actor_kind='human_fixture', decision='accepted',
                    project_id=context['plan']['project_id'], plan_id=context['plan_id'],
                    plan_version=context['plan_version'], option_id=context['selected_option_id'],
                    content_hash=review_hash(context))
    if not record or any(record.get(key) != value for key, value in expected.items()):
        raise ContractError('PRODUCTION_PLAN_REVIEW_REQUIRED',
            '기존 제작계획 검토가 현재 계획·옵션·요구사항·이메일을 포함하지 않습니다. '
            '촬영일 또는 인력·장비·납품 범위가 변경된 계획은 사람의 재검토가 필요합니다.')


def check_policy(context):
    # Read the committed loader's literal pins, never execute Backend imports or DB code.
    tree = ast.parse((ROOT / 'references' / 'policy-loader-source.txt').read_text(encoding='utf-8-sig'))
    pins = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == 'PINS' for t in node.targets))
    allowed = set()
    for name, (_, digest) in pins.items():
        if sha256((ROOT / 'references' / (name + '.md')).read_bytes()).hexdigest() != digest:
            raise ContractError('POLICY_INVALID', '정책 원본 해시 불일치')
        allowed.add(f'CHUNK-{name}-{digest}')
    ids = context['evidence_ids']
    mandatory = f"CHUNK-POL-01-{pins['POL-01'][1]}"
    if (not ids or len(ids) > 50 or len(ids) != len(set(ids)) or mandatory not in ids
            or not set(ids) <= allowed or context['fee_bps'] != 1000 or context['tax_bps'] != 1000
            or not date(2026, 12, 1) <= date.fromisoformat(context['pricing_date']) <= date(2026, 12, 31)):
        raise ContractError('POLICY_INVALID', 'POL-01 및 현재 합성 정책의 수수료·세율·유효기간 확인이 필요합니다.')


def select_items(context):
    plan = context['plan']
    option_id = context['selected_option_id']
    option_ids = [o['option_id'] for o in plan['options']]
    if option_id not in option_ids or len(option_ids) != len(set(option_ids)):
        raise ContractError('OPTION_REVIEW_REQUIRED', '사람이 선택한 단일 제작 옵션이 필요합니다.')
    option = next(o for o in plan['options'] if o['option_id'] == option_id)
    if (plan['decision'] != 'GO' or plan['handoff']['status'] != 'preview_only'
            or plan['handoff']['can_submit_estimate'] is not False
            or plan['missing_information'] or plan['conflicts'] or plan['clarification_questions']
            or any(r['state'] == 'open' for r in option['risks'])):
        raise ContractError('PLAN_BLOCKED', '미해결 정보·충돌·위험을 먼저 검토해야 합니다.')
    items = [(kind, item) for key, kind in [('crew','crew'),('equipment','equipment'),('post_production','crew')]
             for item in option[key]]
    refs = [i['item_ref'] for _, i in items]
    if not items or len(refs) != len(set(refs)):
        raise ContractError('COST_MAPPING_INVALID', '중복되거나 누락된 작업 항목')
    mapped = []
    cost_refs = []
    for cost in option['cost_items']:
        cost_refs.append(cost['cost_ref'])
        if cost['pricing_status'] != 'rate_candidate' or cost['kind'] not in ('crew','equipment','post'):
            raise ContractError('UNRESOLVED_POLICY', '필수 비용 및 정책을 임의로 제외할 수 없습니다.')
        if not cost['item_refs']:
            raise ContractError('COST_MAPPING_INVALID')
        for ref in cost['item_refs']:
            match = next(((k,i) for k,i in items if i['item_ref'] == ref), None)
            expected_kind = 'crew' if cost['kind'] == 'post' else cost['kind']
            if not match or match[0] != expected_kind or match[1]['phase'] != cost['phase']:
                raise ContractError('COST_MAPPING_INVALID', '비용 참조의 옵션·종류·단계 불일치')
        mapped.extend(cost['item_refs'])
    if sorted(mapped) != sorted(refs) or len(cost_refs) != len(set(cost_refs)):
        raise ContractError('COST_MAPPING_INVALID', '비용 항목 누락 또는 중복 매핑')
    for _, item in items:
        if item['rate_ref'] is None:
            raise ContractError('RATE_INVALID', '단가 매핑 누락', missing_item_refs=[item['item_ref']])
    return option, items


def check_schedule_and_equipment(context, option, items):
    phases = {}
    for phase in option['schedule']:
        start, end = date.fromisoformat(phase['start_date']), date.fromisoformat(phase['end_date'])
        if end < start or (end - start).days > 366:
            raise ContractError('SCHEDULE_INVALID')
        phases.setdefault(phase['phase'], set()).update(
            (start + timedelta(days=n)).isoformat() for n in range((end-start).days+1))
    requirements = context['requirements']
    if (requirements['shoot_days'] != len(phases.get('production', set()))
            or requirements['deliverable_spec'] != option['deliverable_spec']
            or requirements['post_production'] != bool(option['post_production'])):
        raise ContractError('SCHEDULE_INVALID', '요구사항과 촬영 일정·납품·후반 범위가 일치하지 않습니다.')
    missing = []
    for kind, item in items:
        dates = set(item['work_dates'])
        if not dates <= phases.get(item['phase'], set()):
            raise ContractError('SCHEDULE_INVALID', '작업일과 일정 불일치')
        if kind == 'crew' and len(dates) != item['days']:
            raise ContractError('SCHEDULE_INVALID', '인력 작업일과 날짜 수 불일치')
        if kind == 'equipment':
            confirmation = context['equipment_confirmations'].get(item['item_ref'])
            if context['previous_estimate'] is not None:
                if (not confirmation or confirmation['rental_days'] != item['days']
                        or not phases.get('production', set()) <= set(confirmation['covered_work_dates'])
                        or not confirmation['reason'].strip()
                        or confirmation['decision'] not in ('extended','not_required')):
                    missing.append(item['item_ref'])
                elif confirmation['decision'] == 'extended' and len(dates) != item['days']:
                    missing.append(item['item_ref'])
            elif len(dates) != item['days']:
                missing.append(item['item_ref'])
    if missing:
        raise ContractError('EQUIPMENT_REVIEW_REQUIRED',
            '추가 촬영일의 장비 사용 조건과 대여 연장 여부를 확인해야 합니다.', missing_item_refs=missing)


def check_rates(context, items, response):
    validate(response, api_schema('Success_Items_Rate__'), 'RATE_INVALID')
    records = response['data']['items']
    keys = [(r['rate_id'], r['rate_version']) for r in records]
    if len(keys) != len(set(keys)):
        raise ContractError('RATE_INVALID', '중복 단가 응답')
    for kind, item in items:
        ref = item['rate_ref']
        rate = next((r for r in records if (r['rate_id'],r['rate_version']) == (ref['rate_id'],ref['rate_version'])), None)
        if (rate is None or rate['kind'] != kind or rate['unit'] != ref['unit']
                or ref['as_of'] != context['pricing_date'] or rate['currency'] != 'KRW'
                or rate['synthetic'] is not True
                or not rate['valid_from'] <= context['pricing_date'] <= rate['valid_until']):
            raise ContractError('RATE_INVALID', '유효한 단가·버전·종류·단위·적용일 확인 필요',
                                missing_item_refs=[item['item_ref']])


class Estimator:
    def __init__(self, backend, *, allow_network=False, model=None):
        if type(backend) is not MockBackend or allow_network is not False or model is not None:
            raise ContractError('OFFLINE_ONLY', '정확한 MockBackend만 허용하며 HTTP/LLM은 사용할 수 없습니다.')
        self.backend = backend

    def run(self, context, *, idempotency_key):
        result = dict(mode='MOCK / SYNTHETIC', status='REVIEW_REQUIRED', can_submit_estimate=False,
                      reason_code=None, reason=None, next_action=None, request=None, response=None,
                      error_envelope=None, missing_item_refs=[], clarification_questions=[],
                      prompt_version='estimator-v0.1', model_version=None, execution=[])
        try:
            validate_context(context)
            context = deepcopy(context)
            if context['source_kind'] == 'producer_output':
                # Official schema currently requires both policies to remain pending.
                raise ContractError('UNRESOLVED_POLICY',
                    '공식 ProducerOutput의 예비비·별도 Producer Fee 정책이 pending_review입니다. 공동 계약 검토가 필요합니다.')
            option, items = select_items(context)
            check_review(context)
            result['execution'].append('PLAN_REVIEW_MATCHED_SYNTHETIC')
            check_schedule_and_equipment(context, option, items)
            check_policy(context)
            previous = context['previous_estimate']
            operation = 'B15' if previous is not None else 'B14'
            body = dict(items=[dict(rate_id=i['rate_ref']['rate_id'], rate_version=i['rate_ref']['rate_version'],
                        quantity=i['quantity'], days=i['days']) for _, i in items],
                        fee_bps=context['fee_bps'], tax_bps=context['tax_bps'], evidence_ids=context['evidence_ids'])
            target = context['plan']['project_id']
            if previous is not None:
                validate_response(previous)
                if previous['data']['project_id'] != target:
                    raise ContractError('INVALID_INPUT', '기존 견적의 프로젝트 불일치')
                body.update(expected_target_version=previous['data']['target_version'], change_reason=context['change_reason'])
                target = previous['data']['document_version_id']
            validate_wire(operation, body)
            try:
                rates = self.backend.get_rates(context['pricing_date'])
            except (TimeoutError, ConnectionError) as exc:
                raise ContractError('BACKEND_UNAVAILABLE', 'Mock 단가 조회 오류. 재시도 없이 중단합니다.') from exc
            check_rates(context, items, rates)
            result['request'] = deepcopy(body)
            try:
                status, response = self.backend.write(operation, target, body, token=MOCK_TOKEN,
                                                      idempotency_key=idempotency_key)
            except (TimeoutError, ConnectionError) as exc:
                raise ContractError('BACKEND_UNAVAILABLE', 'Mock 쓰기 결과가 불명확합니다. 버전 확인 전 재시도하지 않습니다.') from exc
            result['execution'].append(f'{operation}_MOCK_{status}')
            if status != 201:
                validate(response, api_schema('Failure'), 'BACKEND_RESPONSE_INVALID')
                result['error_envelope'] = deepcopy(response)
                code = response['error']['code']
                if code == 'STALE_VERSION':
                    result['next_action'] = '사람이 최신 견적 버전을 확인해야 합니다. B16/B17 재조회는 향후 연동이며 이번에는 호출하지 않습니다.'
                raise ContractError(code, 'Mock Backend 오류로 중단했습니다. 자동 재시도나 대체 견적 생성은 하지 않습니다.')
            validate_response(response)
            self.backend.validate_saved_response(operation, target, body, response)
            data = response['data']
            if (data['project_id'] != context['plan']['project_id'] or data['pricing_date'] != context['pricing_date']
                    or data['fee_bps'] != body['fee_bps'] or data['tax_bps'] != body['tax_bps']):
                raise ContractError('BACKEND_RESPONSE_INVALID', '요청과 응답의 프로젝트·가격정책 불일치')
            if previous:
                old = previous['data']
                if (data['target_id'] != old['target_id'] or data['target_version'] != old['target_version'] + 1
                        or data['document_version_id'] == old['document_version_id'] or data['content_hash'] == old['content_hash']):
                    raise ContractError('BACKEND_RESPONSE_INVALID', '새 견적 버전·식별자·해시 불일치')
            elif data['target_version'] != 1:
                raise ContractError('BACKEND_RESPONSE_INVALID')
            result.update(status='MOCK_DRAFT_READY', response=deepcopy(response),
                          next_action='합성 Mock 초안입니다. 실제 제출·승인·통합은 별도 사람 검토가 필요합니다.')
        except ContractError as exc:
            result.update(reason_code=exc.code, reason=exc.message, missing_item_refs=exc.missing_item_refs)
            result['next_action'] = result['next_action'] or 'Producer 계획을 갱신하고 사람의 재검토를 요청하세요.'
            if exc.code == 'EQUIPMENT_REVIEW_REQUIRED':
                result['clarification_questions'] = [
                    '추가 촬영일에도 기존 장비를 사용할 예정인가요? 기존 대여 계약에 추가 촬영일이 포함되어 있나요, 아니면 별도의 대여 연장이 필요한가요?']
            result['execution'].append('STOPPED:' + exc.code)
        return validate_result(result)
