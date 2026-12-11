"""STEP08 V3.4 office_response.py adapted to the Office FastAPI boundary.

Schema files remain the published contract. This boundary additionally rejects
contradictory combinations that JSON Schema alone does not express.
"""
import json
from pathlib import Path
import re

from jsonschema import Draft202012Validator
from fastapi import HTTPException

RESPONSE_SCHEMA = json.loads(Path(__file__).with_name('office-http-response.schema.json').read_text(encoding='utf-8'))
VALIDATOR = Draft202012Validator(RESPONSE_SCHEMA)
MODES = frozenset({'deterministic_fake', 'fixture_replay', 'openai_sdk_mock', 'openai_live'})


def require(condition):
    if not condition:
        raise HTTPException(502, 'AGENT_RESPONSE_MISMATCH')


def validate_response(payload, method, execution_mode):
    if not VALIDATOR.is_valid(payload):
        raise HTTPException(502, 'AGENT_INVALID_RESPONSE')
    data = payload['data']
    rid, mid, pid = data['run_id'], data['message_id'], data['project_id']
    require(type(data['project_revision']) is int)
    require(re.fullmatch(r'pmhttp_[a-f0-9]{32}', rid) is not None)
    require(data['poll_path'] == '/agent/v1/pm/runs/' + rid)
    require(data['source'] in {execution_mode, 'not_executed'})
    if data['source'] == 'not_executed':
        require(data['status'] in {'BLOCKED', 'UNSUPPORTED', 'OUTCOME_UNKNOWN'})

    # Idempotent POST can return an already finished run, but contains no report.
    if method == 'POST':
        require('report' not in data and 'error' not in data)
        return
    require(method == 'GET' and 'report' in data and 'error' in data)
    report, error = data['report'], data['error']
    if data['status'] in {'QUEUED', 'RUNNING'}:
        require(report is None and error is None and data['source'] == execution_mode)
        return
    if report is None:
        # HTTP worker failures have no router report, and must remain failures.
        require((data['status'], error) in {
            ('BLOCKED', 'INTERNAL_ERROR'), ('OUTCOME_UNKNOWN', 'EXECUTION_INTERRUPTED')})
        require(data['source'] == execution_mode)
        return

    require(error is None)
    for field in ('project_id', 'message_id', 'instruction_id', 'run_id', 'project_revision', 'status', 'source'):
        require(report[field] == data[field])
    require(report.get('approval') == 'NOT_REQUESTED')
    require(report['human_review_required'] is True and report['writes_performed'] is False)
    require(report['customer_delivery'] == 'NOT_REQUESTED' and report['visibility'] == 'ADMIN_INTERNAL')
    require(report['message_ids'] in ([], [mid]) and report['source_message_ids'] == report['message_ids'])
    context = report.get('context')
    snapshot = context.get('project_snapshot', {}) if isinstance(context, dict) else {}
    form = snapshot.get('requirements', {}) if isinstance(snapshot, dict) else {}
    require(isinstance(form, dict))
    fields = {'video_type', 'budget_krw', 'shoot_date', 'location_label', 'delivery_date', 'deliverable_spec'}
    provided = {field for field in fields if form.get(field) is not None}
    form_evidence = set()
    message_evidence = set()
    for evidence in report['source_evidence']:
        require(isinstance(evidence, dict) and isinstance(evidence.get('excerpt'), str))
        field = evidence.get('field')
        if evidence.get('source_type') == 'office_project_requirements':
            require(isinstance(field, str) and field in provided and field not in form_evidence)
            require(snapshot.get('project_id') == pid and snapshot.get('revision') == data['project_revision'])
            require(evidence.get('source_id') == pid and evidence.get('json_pointer') == '/requirements/' + field)
            require(evidence['excerpt'] == str(form[field]))
            form_evidence.add(field)
        else:
            require(evidence.get('source_type') == 'office_message' and evidence.get('source_id') == mid)
            require(evidence.get('json_pointer') == '/body')
            if isinstance(field, str):
                message_evidence.add(field)

    if data['status'] == 'REVIEW_REQUIRED' and provided:
        conflicts = report.get('requirement_conflicts')
        require(isinstance(conflicts, dict) and set(conflicts) <= provided)
        require(form_evidence == provided and not provided.intersection(report['missing_information']))
        question_draft = report.get('client_questions_draft')
        require(isinstance(question_draft, dict) and isinstance(question_draft.get('questions'), list))
        for question in question_draft['questions']:
            require(isinstance(question, dict) and isinstance(question.get('field'), str)
                    and question['field'] not in provided)
        confirmed = report['confirmed_conditions']
        for field in provided:
            if field in conflicts:
                pair = conflicts[field]
                require(field in message_evidence and field not in confirmed and isinstance(pair, dict))
                require(set(pair) == {'form', 'message'} and pair['form'] == form[field] and pair['message'] != pair['form'])
                require(any(e.get('source_type') == 'office_message' and e.get('field') == field
                            and str(pair['message']) in e['excerpt'].replace(',', '')
                            for e in report['source_evidence']))
            else:
                require(type(confirmed.get(field)) is type(form[field]) and confirmed[field] == form[field])

    success = data['status'] == 'REVIEW_REQUIRED'
    if success:
        require(data['source'] == execution_mode and not report['errors'])
        require(report['task_type'] in {'analyze_inquiry', 'prepare_client_questions'})
        require(report.get('stop_reason') == 'HUMAN_REVIEW_REQUIRED')
        require(report['message_ids'] == [mid])
        require(all(isinstance(f, str) for f in report['missing_information']))
        require(all(isinstance(f, str) for f in report['next_task_suggestions']))
        draft = report['client_questions_draft']
        require(isinstance(draft, dict) and draft.get('visibility') == 'INTERNAL_ONLY')
        require(isinstance(draft.get('questions'), list) and isinstance(draft.get('draft'), dict))
        preview = draft['draft']
        require(preview.get('project_id') == pid and preview.get('recipients') == [])
        require(isinstance(preview.get('subject'), str) and isinstance(preview.get('body'), str))
    else:
        require(bool(report['errors']) and report.get('stop_reason') in report['errors'])
        require(report['client_questions_draft'] is None)

    # Optional on early failures, mandatory after completed model execution.
    if success or 'provenance' in report:
        provenance = report.get('provenance')
        require(isinstance(provenance, dict))
        require(provenance.get('model') == data['source'])
        require(provenance.get('execution') == 'native_communication')
        require(isinstance(provenance.get('input'), str) and bool(provenance['input']))
        require(provenance.get('fixture_result_replay') is (data['source'] == 'fixture_replay'))
    if success or 'llm_called' in report:
        require(report.get('llm_called') is (data['source'] == 'openai_live'))
    if success or 'execution' in report:
        execution = report.get('execution')
        require(isinstance(execution, dict) and execution.get('source') == data['source'])
        count = execution.get('provider_requests')
        require(type(count) is int and count >= 0)
        if data['source'] in {'deterministic_fake', 'fixture_replay', 'not_executed'}:
            require(count == 0)
        elif success:
            require(type(count) is int and count > 0)
        if 'llm_called' in execution:
            require(execution['llm_called'] is (data['source'] == 'openai_live'))

    if 'context' in report:
        context = report['context']
        require(isinstance(context, dict))
        require(context.get('project_id') == pid and context.get('revision') == data['project_revision'])
        require(context.get('selected_message_id') == mid)
        messages = context.get('messages')
        require(isinstance(messages, list) and len(messages) == 1 and isinstance(messages[0], dict))
        require(messages[0].get('message_id') == mid and messages[0].get('project_id') == pid)
        require(messages[0].get('project_revision') == data['project_revision'])
