"""Generate actual offline examples and candidate schemas; no HTTP endpoint registration."""
import asyncio
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from agent_runtime import Principal
from backend_adapter import BackendAdapter
from mock_backend import MockBackend
from pm_commands import CommandRouter
from pm_commands.router import REQUEST_SCHEMA
from jsonschema import Draft202012Validator

async def main():
    folder = Path(__file__).parent
    mock = MockBackend('missing_shoot_date')
    backend = BackendAdapter(base_url='https://backend.example.invalid', read_token='offline-reader',
        project_ids={mock.project_id}, transport=mock.transport)
    try:
        router = CommandRouter(backend)
        principal = Principal('admin-demo', {mock.project_id}, {'pm:command', 'read', 'run'})
        request = {'project_id': mock.project_id, 'instruction_id': 'demo-instruction-1',
            'expected_project_revision': mock.project['revision'], 'command': '고객 질문 초안 생성'}
        success = await router.execute(request, principal)
        error_request = {**request, 'instruction_id': 'demo-stale', 'expected_project_revision': 999}
        failure = await router.execute(error_request, principal)
        assert success['status'] == 'REVIEW_REQUIRED', success
        assert failure['errors'] == ['STALE_VERSION'], failure
        response_schema = {'$schema': 'https://json-schema.org/draft/2020-12/schema', 'type': 'object',
            'required': ['project_id', 'instruction_id', 'run_id', 'task_type', 'status', 'source',
                'human_review_required', 'customer_delivery', 'writes_performed', 'errors',
                'message_ids', 'source_message_ids', 'document_refs', 'source_evidence', 'inquiry_summary', 'confirmed_conditions',
                'missing_information', 'client_questions_draft', 'next_task_suggestions'],
            'properties': {'project_id': {'type': ['string', 'null']}, 'instruction_id': {'type': ['string', 'null']},
                'run_id': {'type': 'string'}, 'task_type': {'type': ['string', 'null']},
                'status': {'enum': ['REVIEW_REQUIRED', 'BLOCKED', 'UNSUPPORTED', 'OUTCOME_UNKNOWN']},
                'source': {'enum': ['not_executed', 'deterministic_fake', 'fixture_replay', 'openai_sdk_mock', 'openai_live', 'offline_specialist']},
                'human_review_required': {'const': True}, 'customer_delivery': {'const': 'NOT_REQUESTED'},
                'message_ids': {'type': 'array', 'items': {'type': 'string'}},
                'source_message_ids': {'type': 'array', 'items': {'type': 'string'}},
                'document_refs': {'type': 'array', 'items': {'type': 'object'}},
                'source_evidence': {'type': 'array'}, 'inquiry_summary': {'type': ['string', 'null']},
                'confirmed_conditions': {'type': 'object'}, 'missing_information': {'type': 'array'},
                'client_questions_draft': {'type': ['object', 'null']}, 'next_task_suggestions': {'type': 'array'},
                'writes_performed': {'const': False}, 'errors': {'type': 'array', 'items': {'type': 'string'}}},
            'description': 'Internal STEP02 offline candidate only; additional report fields are extensible pending joint agreement.'}
        for response in (success, failure):
            Draft202012Validator(response_schema).validate(response)
        for name, data in [('request.schema.json', REQUEST_SCHEMA), ('response.schema.json', response_schema),
            ('evidence/examples.json', {'normal': {'request': request, 'response': success},
                                       'stale': {'request': error_request, 'response': failure}})]:
            (folder / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        print('Generated validated internal schemas and actual offline response examples')
    finally:
        await backend.close()

if __name__ == '__main__':
    asyncio.run(main())
