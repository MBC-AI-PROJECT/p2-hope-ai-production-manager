"""Conservative deterministic command routing, no external model or business writes."""
import asyncio
from copy import deepcopy
from uuid import uuid4
from jsonschema import Draft202012Validator
from agent_runtime import Principal, ServiceError, canonical_hash
from integration.native import NativeAdapter
from integration.contracts import IntegrationError
from pm_orchestrator.interfaces import dispatch_state
from .context import ContextBuilder
from .specialists import SpecialistDispatcher, TASKS

SUPPORTED = {'analyze_inquiry', 'prepare_client_questions'}
FUTURE = {'prepare_preliminary_estimate', 'revise_estimate', 'prepare_invoice', 'revise_invoice'}
PHRASES = {
    '고객이 어떤 영상 제작을 원하는지 분석해 줘': 'analyze_inquiry',
    '고객이 어떤 영상을 원하는지 분석해 줘': 'analyze_inquiry',
    '고객 문의를 확인하고 필요한 정보를 정리해 줘': 'analyze_inquiry',
    '고객 문의를 분석해 줘': 'analyze_inquiry',
    '고객 문의를 분석해줘': 'analyze_inquiry',
    '고객 문의를 정리해 줘': 'analyze_inquiry',
    '고객 문의 분석해줘': 'analyze_inquiry',
    '부족한 정보와 고객에게 질문할 내용을 알려줘': 'prepare_client_questions',
    '고객에게 추가로 확인할 질문 초안을 만들어 줘': 'prepare_client_questions',
    '고객에게 확인할 질문을 정리해 줘': 'prepare_client_questions',
    '고객 질문 초안을 작성해 줘': 'prepare_client_questions',
    '고객 문의를 분석해 주세요': 'analyze_inquiry',
    '고객 문의 분석': 'analyze_inquiry',
    '고객 문의를 확인하고 어떤 영상 제작을 원하는지 분석해 줘. 부족한 정보와 고객에게 확인해야 할 질문을 정리해서 나에게 보고해 줘.': 'analyze_inquiry',
    '문의 분석': 'analyze_inquiry',
    '고객 질문 초안을 작성해 주세요': 'prepare_client_questions',
    '고객 질문 초안 생성': 'prepare_client_questions',
}

def normalize_command(command):
    return " ".join(command.split()).rstrip(".?!。？！").rstrip()


NORMALIZED_PHRASES = {
    normalize_command(phrase): task
    for phrase, task in PHRASES.items()
}


def resolve_command(command):
    command = command.strip()
    if command in SUPPORTED | FUTURE | TASKS:
        return command
    return NORMALIZED_PHRASES.get(normalize_command(command))


ID = {'type': 'string', 'minLength': 1, 'maxLength': 128, 'pattern': '^[A-Za-z0-9][A-Za-z0-9_.:-]*$'}
REQUEST_SCHEMA = {'$schema': 'https://json-schema.org/draft/2020-12/schema',
    'type': 'object', 'additionalProperties': False,
    'required': ['instruction_id', 'project_id', 'expected_project_revision', 'command'],
    'properties': {'instruction_id': ID, 'project_id': ID,
        'expected_project_revision': {'type': 'integer', 'minimum': 1},
        'command': {'type': 'string', 'minLength': 1, 'maxLength': 500}}}

class CommandRouter:
    """Principal must be injected by a trusted authenticated host, never request JSON.

    pm:command is an ADMIN-only host grant, not a client-supplied role.
    Idempotency is process-local; one instance per host/event loop; no restart guarantee.
    """
    def __init__(self, backend, *, communication=None, specialists=None, context_builder=None, request_schema=None, allowed_tasks=None):
        self.context = context_builder if context_builder is not None else ContextBuilder(backend)
        self.request_schema = deepcopy(request_schema or REQUEST_SCHEMA)
        self.allowed_tasks = frozenset(allowed_tasks) if allowed_tasks is not None else None
        self._lock = asyncio.Lock()
        self._records = {}
        self._communication = communication or NativeAdapter('communication').communication
        self._source = getattr(communication, 'source', 'deterministic_fake')
        self._specialists = specialists or SpecialistDispatcher()

    async def execute(self, request, principal):
        async with self._lock:
            return await self._execute(request, principal)

    async def _execute(self, request, principal):
        report = {'project_id': None, 'instruction_id': None, 'run_id': 'pmcmd_' + uuid4().hex,
            'task_type': None, 'status': 'BLOCKED', 'source': 'not_executed',
            'human_review_required': True, 'customer_delivery': 'NOT_REQUESTED',
            'approval': 'NOT_REQUESTED', 'writes_performed': False,
            'memory': 'process_local', 'message_ids': [], 'source_message_ids': [], 'document_refs': [], 'source_evidence': [],
            'inquiry_summary': None, 'confirmed_conditions': {}, 'missing_information': [],
            'client_questions_draft': None, 'next_task_suggestions': [], 'errors': []}
        identity = None
        claimed = False
        phase = 'request'
        try:
            if not Draft202012Validator(self.request_schema).is_valid(request):
                raise ServiceError('INVALID_INPUT', 400)
            request = deepcopy(request)
            pid, revision = request['project_id'], request['expected_project_revision']
            report.update(project_id=pid, instruction_id=request['instruction_id'])
            if type(principal) is not Principal:
                raise ServiceError('UNAUTHENTICATED', 401)
            for permission in ('pm:command', 'read', 'run'):
                principal.require(pid, permission)
            task = resolve_command(request['command'])
            report['task_type'] = task
            if task is None:
                raise ServiceError('AMBIGUOUS_COMMAND', 409)
            if self.allowed_tasks is not None and task not in self.allowed_tasks:
                raise ServiceError('TASK_NOT_ALLOWED', 403)
            if task not in SUPPORTED | TASKS:
                report['status'] = 'UNSUPPORTED'
                raise ServiceError('TASK_NOT_CONNECTED', 409)
            phase = 'backend'
            selected = {'message_id': request['message_id']} if 'message_id' in request else {}
            context, inputs = await self.context.build(pid, revision, **selected)
            identity = (principal.principal_id, request['instruction_id'])
            digest = canonical_hash(request)
            old = self._records.get(identity)
            if old:
                if old['digest'] != digest:
                    raise ServiceError('IDEMPOTENCY_CONFLICT', 409)
                if old['context_digest'] != canonical_hash(inputs):
                    raise ServiceError('CONTEXT_CHANGED', 409)
                return deepcopy(old['report'])
            if len(self._records) >= 100:
                raise ServiceError('RUN_CAPACITY_EXCEEDED', 503)
            self._records[identity] = {'digest': digest, 'context_digest': canonical_hash(inputs),
                'report': {**deepcopy(report), 'status': 'OUTCOME_UNKNOWN', 'errors': ['EXECUTION_INTERRUPTED']}}
            claimed = True
            phase = 'agent'
            if task in TASKS:
                report['source'] = 'offline_specialist'
                special = await self._specialists.execute(task, context, principal, report['run_id'])
                await self.context.verify(pid, revision, inputs, **selected)
                report.update(special, context=context, message_ids=[e['email_id'] for e in inputs['emails']],
                    source_message_ids=[e['source_message_id'] for e in inputs['emails']])
                self._records[identity]['report'] = deepcopy(report)
                return report
            report['source'] = self._source
            native = await self._communication({'input': inputs, 'key': report['run_id']})
            phase = 'backend'
            await self.context.verify(pid, revision, inputs, **selected)
            phase = 'agent'
            analysis = native['analysis']
            output = native['snapshot']['data']['communication_result']
            if analysis['project_id'] != pid or analysis['project_revision'] != revision:
                raise ServiceError('AGENT_CONTEXT_MISMATCH', 409)
            # Existing native adapter validates Schema, evidence and the read-only stop boundary.
            report.update(status='REVIEW_REQUIRED', source=self._source,
                dispatch_state=dispatch_state({'status': 'REVIEW_REQUIRED'}),
                context=context, agent_run_id=native['snapshot']['data']['run_id'],
                message_ids=analysis['source_email_ids'], source_message_ids=[e['source_message_id'] for e in inputs['emails']], source_evidence=analysis['field_evidence'],
                inquiry_summary='; '.join(k + ': ' + str(v) for k, v in analysis['extracted_requirements'].items() if v is not None) or '확인된 제작 조건 없음',
                analysis_limits=['기존 FakeInquiryModel은 첫 이메일만 추출; 후속 응답 통합 해석 미지원'],
                provenance={'input': 'synthetic_fixture', 'execution': 'native_communication', 'model': self._source, 'fixture_result_replay': self._source == 'fixture_replay'},
                confirmed_conditions={k: v for k, v in analysis['extracted_requirements'].items() if v is not None},
                missing_information=analysis['missing_fields'],
                client_questions_draft={'visibility': 'INTERNAL_ONLY', 'questions': analysis['questions'],
                    'draft': output['draft_preview']},
                next_task_suggestions=['human_review'],
                stop_reason='HUMAN_REVIEW_REQUIRED', llm_called=self._source == 'openai_live',
                execution=native.get('execution', {'source': self._source, 'provider_requests': 0}), document_refs=[])
        except asyncio.CancelledError:
            raise  # Reserved record remains OUTCOME_UNKNOWN; replay never starts a second Agent.
        except (ServiceError, IntegrationError) as exc:
            code = exc.code if isinstance(exc, ServiceError) or report['task_type'] in TASKS else 'AGENT_FAILED'
            report['errors'] = [code]
            report['stop_reason'] = code
        except Exception:
            code = 'BACKEND_LOOKUP_FAILED' if phase == 'backend' else 'AGENT_FAILED' if phase == 'agent' else 'INVALID_INPUT'
            report['errors'] = [code]
            report['stop_reason'] = code
        if claimed:
            self._records[identity]['report'] = deepcopy(report)
        return report
