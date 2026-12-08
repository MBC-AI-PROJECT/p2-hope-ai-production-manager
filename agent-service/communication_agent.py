"""Local, read-only fixture playback. Not a live model or Agent HTTP API."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
from uuid import uuid4

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError, SchemaError
from referencing.exceptions import Unresolvable

DEFAULT_FIXTURE = Path(__file__).resolve().parents[1] / 'docs' / 'communication-agent' / (
    'P2_AI_Communication_Agent_FE_Mock_김형석_20261202_v0.2.json')
SCENARIOS = ('normal_inquiry', 'missing_shoot_date', 'reply_draft_preview')


class AgentError(Exception):
    def __init__(self, code, message):
        self.code, self.message = code, message


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key] = value
    return result


def read_json(path):
    def reject_constant(value):
        raise ValueError('Non-standard JSON number')
    return json.loads(Path(path).read_text(encoding='utf-8-sig'),
                      object_pairs_hook=unique_object, parse_constant=reject_constant)


def load_package(path=DEFAULT_FIXTURE):
    return read_json(path)


def validate(value, root, ref):
    # Never resolve a network/file URI from an untrusted schema.
    def check_refs(node, is_root=False):
        if isinstance(node, dict):
            for key, item in node.items():
                if key in ('$ref', '$dynamicRef') and not item.startswith('#/'):
                    raise AgentError('FIXTURE_INVALID', '외부 Schema 참조는 지원하지 않습니다.')
                if key == '$id' and not (is_root and item == 'urn:hope:communication-agent:fe-proposal:0.2'):
                    raise AgentError('FIXTURE_INVALID', 'Schema 식별자 재지정은 지원하지 않습니다.')
                check_refs(item)
        elif isinstance(node, list):
            for item in node:
                check_refs(item)
    check_refs(root, is_root=True)
    schema = dict(root, **{'$ref': ref})
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(value)


def require(condition, message):
    if not condition:
        raise AgentError('FIXTURE_INVALID', message)


def preview(request, scenario_name, package):
    agent_schema = package['schemas']['agent_proposal']
    try:
        validate(request, agent_schema, '#/$defs/StartRunRequest')
    except ValidationError:
        raise AgentError('INVALID_INPUT', '요청 필드·자료형·revision을 확인하세요.') from None
    if request['mode'] != 'demo' or request['workflow'] != 'intake' or scenario_name not in SCENARIOS:
        raise AgentError('INVALID_INPUT', '명시적 Mock의 demo/intake 미리보기만 지원합니다.')

    selected = deepcopy(package['scenarios'][scenario_name])
    backend_schema = package['schemas']['backend_openapi_subset']
    backend = selected['backend']
    for key, schema_name in (('project_response', 'Success_ProjectDetail_'),
                             ('emails_response', 'Success_Page_Email__')):
        response = backend[key]
        if 'error' in response:
            validate(response, backend_schema, '#/components/schemas/Failure')
            raise AgentError('MOCK_LOOKUP_FAILED', 'Fixture 조회 실패 응답입니다. 실제 Backend 호출은 없습니다.')
        validate(response, backend_schema, '#/components/schemas/' + schema_name)
    project = backend['project_response']['data']
    page = backend['emails_response']['data']
    emails = page['items']
    if request['project_id'] != project['project_id']:
        raise AgentError('NOT_FOUND', '선택한 Fixture에서 프로젝트를 찾지 못했습니다.')
    if request['expected_project_revision'] != project['revision']:
        raise AgentError('STALE_VERSION', 'Fixture 프로젝트 revision과 요청이 다릅니다.')
    if page['next_cursor'] is not None or not emails:
        raise AgentError('INCOMPLETE_CONTEXT', '이메일이 없거나 일부 페이지만 조회되어 미리보기를 중단했습니다.')
    ids = [email['email_id'] for email in emails]
    require(len(set(ids)) == len(ids), '중복 이메일 ID입니다.')
    require(project['synthetic'] is True and all(
        e['synthetic'] is True and e['project_id'] == project['project_id'] for e in emails),
        '합성 여부 또는 이메일 프로젝트 소속이 다릅니다.')

    view = selected['view_model']
    validate(view, agent_schema, '#/$defs/PreviewViewModel')
    analysis = view['analysis_result']
    draft = view['draft_preview']
    require(view['run'] is None and view['human_approval'] == {'state': 'not_requested', 'approval_id': None}
            and view['draft_persistence'] == {'state': 'not_saved', 'document_ref': None}
            and view['document_validation'] == {'state': 'not_requested', 'validation_id': None}
            and view['sending'] == {'state': 'not_requested', 'send_record_id': None},
            '미리보기에 저장·승인·발송 기록을 표시할 수 없습니다.')
    require(analysis['project_id'] == project['project_id']
            and analysis['project_revision'] == project['revision']
            and analysis['source_email_ids'] == ids
            and analysis['coverage'] == {'email_count': len(emails), 'complete': True, 'next_cursor': None},
            '분석 입력 참조 또는 coverage가 일치하지 않습니다.')
    fields = analysis['extracted_requirements']
    missing = [key for key, value in fields.items() if value is None]
    require(set(missing) == set(analysis['missing_fields']), '누락 필드와 분석 값이 일치하지 않습니다.')
    require(analysis['stop_reason'] == 'READ_ONLY_ANALYSIS_PREVIEW' and not analysis['conflicts'],
            '저장·승인·충돌 시나리오는 이 미리보기 범위가 아닙니다.')
    require(analysis['outcome'] == ('needs_information' if missing else 'requirements_complete')
            and analysis['next_action'] == ('ask_missing_information' if missing else 'review_reply_draft'),
            '분석 결과와 다음 행동이 일치하지 않습니다.')
    by_id = {email['email_id']: email for email in emails}
    evidenced = set()
    for evidence in analysis['field_evidence']:
        require(evidence['source_type'] == 'email' and evidence['source_id'] in by_id,
                '근거 이메일을 찾지 못했습니다.')
        require(evidence['json_pointer'] in ('/subject', '/body'), '지원하지 않는 근거 위치입니다.')
        original = by_id[evidence['source_id']][evidence['json_pointer'][1:]]
        require(bool(evidence['excerpt']) and evidence['excerpt'] in original, '근거가 원문에 없습니다.')
        evidenced.add(evidence['field'])
    require(evidenced == {key for key, value in fields.items() if value is not None},
            '확인된 필드와 근거 목록이 다릅니다.')
    for detail in analysis['additional_details']:
        require(detail['source_email_id'] in by_id and bool(detail['excerpt']) and
                detail['excerpt'] in by_id[detail['source_email_id']]['body'], '추가 정보의 근거가 없습니다.')
    require(set(missing) == {q['field'] for q in analysis['questions'] if q['kind'] == 'required_missing'},
            '누락 필드의 확인 질문이 일치하지 않습니다.')
    require(draft['project_id'] == project['project_id'] and
            set(draft['recipients']) == {e['sender'] for e in emails} and
            all(address.endswith('@example.invalid') for address in draft['recipients']),
            '초안의 프로젝트 또는 합성 수신자가 다릅니다.')
    # The result is intentionally the supplied expected fixture, not generated text.
    return view


def failure(code, message):
    return {'error': {'code': code, 'message': message, 'details': {}},
            'request_id': 'mock_local_' + uuid4().hex}


def execute(request, scenario, package):
    execution = {'kind': 'fixture_playback', 'transport': 'mock', 'llm_called': False,
                 'backend_called': False, 'writes_performed': False,
                 'contract_status': 'REVIEW_REQUIRED', 'scenario': scenario}
    try:
        view = preview(request, scenario, package)
        result = {'data': view, 'meta': {'request_id': 'mock_local_' + uuid4().hex, 'schema_version': '1.1'}}
    except AgentError as exc:
        result = failure(exc.code, exc.message)
    except (KeyError, TypeError, ValueError, ValidationError, SchemaError, Unresolvable):
        # Do not echo arbitrary input, paths, secrets, or schema exception payloads.
        result = failure('FIXTURE_INVALID', 'Fixture 구조·Schema·날짜를 확인하세요.')
    result['execution'] = execution  # Local CLI wrapper, not a proposed G01/G02 response.
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', required=True, choices=['mock'])
    parser.add_argument('--scenario', required=True)
    parser.add_argument('--request', required=True, type=Path, help='StartRunRequest-shaped local JSON; no run is created')
    parser.add_argument('--fixture', type=Path, default=DEFAULT_FIXTURE)
    args = parser.parse_args(argv)
    try:
        request = read_json(args.request)
    except (OSError, ValueError, UnicodeError):
        result = failure('INVALID_INPUT', '입력 JSON을 읽을 수 없습니다.')
    else:
        try:
            package = load_package(args.fixture)
        except (OSError, ValueError, UnicodeError):
            result = failure('FIXTURE_UNAVAILABLE', 'Fixture JSON을 읽을 수 없습니다.')
        else:
            result = execute(request, args.scenario, package)
            result['execution']['fixture_sha256'] = hashlib.sha256(args.fixture.read_bytes()).hexdigest()
    if 'execution' not in result:
        result['execution'] = {'kind': 'fixture_playback', 'transport': 'mock', 'llm_called': False,
                               'backend_called': False, 'writes_performed': False}
    sys.stdout.reconfigure(encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 1 if 'error' in result else 0


if __name__ == '__main__':
    raise SystemExit(main())
