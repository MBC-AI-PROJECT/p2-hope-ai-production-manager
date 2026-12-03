"""One-off OFFLINE capability audit; no production changes or prewritten model answer."""
import asyncio
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from jsonschema.exceptions import ValidationError
from communication_agent import AgentError, execute, load_package, preview, validate
from communication_harness import Harness
from harness_context import prepare
from model_adapter import FakeInquiryModel

DEST = Path(__file__).resolve().parent
PROJECT = 'MOCK-PERFORMANCE-001'
EMAIL = 'MOCK-PERFORMANCE-EMAIL-001'
BODY = '서울 공연 촬영 견적 부탁드립니다.'
FIELDS = ['video_type', 'budget_krw', 'shoot_date', 'location_label', 'delivery_date', 'deliverable_spec']


def save(name, value):
    (DEST / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def schema_probe(root, definition, candidate, expected_valid):
    try:
        validate(candidate, root, '#/$defs/' + definition)
        valid, failure = True, None
    except ValidationError as exc:
        valid = False
        failure = {'validator': exc.validator, 'instance_path': list(exc.absolute_path)}
    assert valid == expected_valid, definition
    return {'definition': definition, 'candidate_origin': 'AUDITOR_SCHEMA_PROBE_NOT_MODEL_OUTPUT',
            'candidate': candidate, 'schema_valid': valid, 'expected_valid': expected_valid,
            'verification_status': 'PASS', 'failure': failure}


async def main():
    # Reuse ONLY the unmodified schemas. No original scenario/view model is copied.
    schemas = deepcopy(load_package()['schemas'])
    request = {'project_id': PROJECT, 'workflow': 'intake', 'mode': 'demo', 'expected_project_revision': 1}
    project = {'project_id': PROJECT, 'client_id': 'MOCK-PERFORMANCE-CLIENT-001',
               'project_family_id': 'MOCK-PERFORMANCE-FAMILY-001', 'title': '독립 합성 문의',
               'status': 'inquiry', 'revision': 1, 'synthetic': True,
               'requirements': {**dict.fromkeys(FIELDS), 'missing_fields': list(FIELDS)},
               'contract_id': None, 'contract': None}
    email = {'email_id': EMAIL, 'project_id': PROJECT, 'source_message_id': 'SYNTH-PERFORMANCE-MSG-001',
             'sender': 'performance-test@example.invalid', 'received_at': '2026-12-03T00:00:00Z',
             'subject': '[합성 문의]', 'body': BODY, 'synthetic': True}
    backend = {
        'project_response': {'data': project, 'meta': {'request_id': 'mock_performance_project', 'schema_version': '1.1'}},
        'emails_response': {'data': {'items': [email], 'next_cursor': None},
                            'meta': {'request_id': 'mock_performance_emails', 'schema_version': '1.1'}}}
    # Existing prepare() allows only three scenario keys. The key is reused, NOT its fixture contents.
    package = {'schemas': schemas, 'scenarios': {'normal_inquiry': {'backend': backend}}}
    save('input.json', {'provenance': 'Independent synthetic input for offline audit; all business fields unknown',
                        'request': request, 'backend': backend})
    context, registry = prepare(package, 'normal_inquiry', request)
    model = FakeInquiryModel()
    result = await Harness(model, registry).run(context)
    save('fake-result.json', result)
    save('model-contexts.json', model.contexts)
    assert 'data' in result, result.get('error')
    analysis = result['data']['analysis_result']
    original_result = deepcopy(result)
    assert result['execution']['kind'] == 'fake_model_harness'
    assert result['execution']['model_calls'] == 3 and result['execution']['tool_calls'] == 2
    assert all(result['execution'][key] is False for key in ('llm_called', 'backend_called', 'writes_performed'))
    assert analysis['project_id'] == PROJECT and analysis['source_email_ids'] == [EMAIL]
    assert analysis['extracted_requirements'] == dict.fromkeys(FIELDS)
    assert analysis['missing_fields'] == FIELDS
    assert analysis['field_evidence'] == [] and analysis['additional_details'] == []
    assert {q['field'] for q in analysis['questions']} == set(FIELDS)
    assert result['data']['run'] is None
    assert result['data']['human_approval'] == {'state': 'not_requested', 'approval_id': None}
    for snapshot in model.contexts:
        assert snapshot['request']['project_id'] == PROJECT
        for message in snapshot['messages']:
            if message['role'] == 'assistant':
                assert message['arguments'] == {'project_id': PROJECT}
            elif message['role'] == 'tool':
                data = message['content']['data']
                if message['name'] == 'get_project':
                    assert data['project_id'] == PROJECT and 'requirements' not in data
                else:
                    assert data['items'] == [email] and data['next_cursor'] is None
    encoded = json.dumps(model.contexts, ensure_ascii=False)
    for forbidden in ('PRJ-001', 'EML-001', '기업 홍보영상', 'SYNTH-SET-001', '2026-12-06',
                      '2026-12-12', '5000000', 'view_model', '4K 홍보영상'):
        assert forbidden not in encoded

    # The original playback path has no analyzer and cannot use raw backend input without a view_model.
    playback = execute(request, 'normal_inquiry', package)
    assert playback['error']['code'] == 'FIXTURE_INVALID'
    try:
        prepare(package, 'performance_inquiry', request)
        raise AssertionError('Unexpected support for arbitrary scenario key')
    except AgentError as exc:
        scenario_error = exc.code
        assert scenario_error == 'INVALID_INPUT'

    agent_schema = schemas['agent_proposal']
    question = {'question_id': 'AUDIT-Q-REHEARSAL-001', 'field': None,
                'kind': 'optional_followup', 'text': '리허설도 촬영하나요?'}
    expected = {'rehearsal': {'included': True, 'start_time': None, 'end_time': None}}
    probes = [
        schema_probe(agent_schema, 'Question', question, True),
        schema_probe(agent_schema, 'Question', {**question, 'reason': '리허설 촬영 범위를 확인하기 위해'}, False),
        schema_probe(agent_schema, 'Question', {**question, 'answer': '네.'}, False),
        schema_probe(agent_schema, 'Question', {**question, 'field': 'rehearsal.included'}, False),
        schema_probe(agent_schema, 'RequirementsFields', {**dict.fromkeys(FIELDS), **expected}, False),
        # No source_email_id is fabricated for an operator answer.
        schema_probe(agent_schema, 'AdditionalDetail', {'key': 'rehearsal.included', 'value': True,
                                                       'excerpt': '네.'}, False),
        schema_probe(agent_schema, 'AdditionalDetail', {'key': 'rehearsal.start_time', 'value': None,
                                                       'excerpt': '네.'}, False),
        schema_probe(agent_schema, 'AdditionalDetail', {'key': 'rehearsal.end_time', 'value': None,
                                                       'excerpt': '네.'}, False),
        schema_probe(agent_schema, 'Evidence', {'field': 'video_type', 'source_type': 'operator',
                                               'json_pointer': '/answer', 'excerpt': '네.'}, False),
    ]
    # A proposed question can be displayed without changing requirements or creating an approval.
    # This is validation of an auditor-created candidate, never a model-generated rehearsal question.
    question_view = deepcopy(result['data'])
    question_view['analysis_result']['questions'].append(question)
    question_package = {'schemas': schemas, 'scenarios': {
        'normal_inquiry': {'backend': backend, 'view_model': question_view}}}
    checked = preview(request, 'normal_inquiry', question_package)
    assert checked['analysis_result']['missing_fields'] == FIELDS
    assert checked['human_approval'] == {'state': 'not_requested', 'approval_id': None}
    assert result == original_result  # No answer or proposal has been applied to the actual output.
    save('schema-probes.json', probes)
    save('clarification-expectation-PROPOSAL-ONLY.json', {
        'status': 'REVIEW_REQUIRED', 'origin': 'USER_EXPECTATION_NOT_MODEL_OUTPUT_NOT_CONTRACT',
        'question': question['text'], 'operator_answer': '네.', 'expected_meaning': expected,
        'existing_missing_fields_to_preserve': analysis['missing_fields'],
        'answer_applied': False, 'saved_to_backend': False, 'source_email_id_created': False,
        'note': 'Positive inclusion does not answer either time or any prior missing requirement.'})
    report = {
        'scope': 'OFFLINE CAPABILITY AUDIT; unchanged Fake Model + Mock Backend + current v0.2 proposal schemas',
        'command': '.venv/Scripts/python.exe -B ' + str(Path(__file__).relative_to(ROOT)),
        'audit_status': 'PASS', 'contract_status': 'REVIEW_REQUIRED',
        'input': BODY, 'project_id': PROJECT, 'email_id': EMAIL,
        'run_status': 'PASS', 'input_isolation': 'PASS', 'llm_called': False,
        'backend_called': False, 'writes_performed': False,
        'fake_model_calls': result['execution']['model_calls'], 'mock_tool_calls': result['execution']['tool_calls'],
        'extracted_requirements': analysis['extracted_requirements'], 'missing_fields': analysis['missing_fields'],
        'question_count': len(analysis['questions']), 'field_evidence_count': 0, 'additional_details_count': 0,
        'extraction_quality': 'FAIL',
        'quality_note': 'Human-readable Seoul/performance filming are missed by fixed-syntax regex. Schema-valid output is not successful language understanding.',
        'playback_raw_input_error': playback['error']['code'], 'new_scenario_key_error': scenario_error,
        'required_information_scope': FIELDS,
        'rehearsal_question_display_schema': 'PASS', 'rehearsal_question_generated_by_fake': False,
        'question_reason_and_answer': 'REVIEW_REQUIRED', 'structured_rehearsal_and_operator_evidence': 'REVIEW_REQUIRED',
        'schema_probes': {'count': len(probes), 'passed': len(probes)},
        'existing_missing_fields_preserved_in_readonly_probes': 'PASS', 'answer_processing_or_resume': 'NOT_TESTED',
        'approval_state': 'not_requested', 'fake_source_email_id_created': False,
        'g03_retry_used': False, 'production_files_changed': False,
        'regression_suite': 'NOT_TESTED_THIS_TASK; prior 111 PASS evidence preserved, no runtime changes',
        'actual_llm_quality': 'NOT_TESTED', 'backend_save_resume': 'NOT_TESTED',
        'source_sha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in (
            'communication_agent.py', 'communication_harness.py', 'harness_context.py',
            'model_adapter.py', 'prompts/communication_v0.1.md')},
    }
    save('report.json', report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    asyncio.run(main())
