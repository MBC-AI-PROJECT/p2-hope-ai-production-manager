"""G01/G02/G03 candidate service; real writes only via a verified local TEST host.

The supported Communication steps stop at a documented REVIEW_REQUIRED boundary.
This is not an approved complete intake workflow or durable Backend run storage.
"""
import asyncio
from copy import deepcopy
import math
from uuid import uuid4

from jsonschema.exceptions import ValidationError

from agent_runtime import MemoryRunStore, ServiceError, identifier
from backend_adapter import BackendError
from backend_registry import HttpToolRegistry
from communication_agent import AgentError, load_package, validate
from communication_harness import Harness, ToolRegistry
from harness_context import PROMPT, PROMPT_VERSION, output_schema
from model_adapter import FakeInquiryModel

TRANSIENT = frozenset({'BACKEND_TRANSPORT_ERROR', 'SERVICE_UNAVAILABLE', 'TIME_LIMIT', 'EXECUTION_INTERRUPTED'})
NEVER_RETRY = frozenset({'STALE_VERSION', 'UNAUTHENTICATED', 'FORBIDDEN', 'PROJECT_FORBIDDEN',
    'IDEMPOTENCY_CONFLICT', 'PRINCIPAL_CHANGED', 'REVIEW_REQUIRED', 'WORKFLOW_REVIEW_REQUIRED',
    'UNTRUSTED_INSTRUCTION', 'INVALID_INPUT', 'DOCUMENT_REFERENCE_MISMATCH'})


class AgentService:
    def __init__(self, backend, *, model_factory=FakeInquiryModel, store=None, enable_mock_writes=False,
                 schemas=None, total_seconds=120, test_write_policy=None):
        if type(enable_mock_writes) is not bool or isinstance(total_seconds, bool) or not isinstance(total_seconds, (int, float)) or not math.isfinite(total_seconds) or total_seconds <= 0:
            raise ValueError('Invalid service configuration')
        self.backend = backend
        self.model_factory = model_factory
        self.store = store or MemoryRunStore()
        self.schemas = deepcopy(schemas or load_package()['schemas'])
        self.enable_mock_writes = enable_mock_writes
        if test_write_policy is not None and (enable_mock_writes or
                test_write_policy is not backend.test_write_policy or not backend.test_writes_enabled):
            raise ValueError('Invalid TEST write policy')
        self.test_write_policy = test_write_policy
        self.total_seconds = total_seconds
        self._lock = asyncio.Lock()
        # A bound Adapter owns its event journal. Serialize execution and retry
        # preflight reads so another run cannot enter this run's diagnostics.
        self._execution_lock = asyncio.Lock()

    def _validate(self, value, definition):
        try:
            validate(value, self.schemas['agent_proposal'], '#/$defs/' + definition)
        except (ValidationError, AgentError, TypeError, ValueError):
            raise ServiceError('INVALID_INPUT', 422) from None

    def _envelope(self, data, definition):
        result = {'data': deepcopy(data), 'meta': {'request_id': 'agent_req_' + uuid4().hex, 'schema_version': '1.1'}}
        try:
            validate(result, self.schemas['agent_proposal'], '#/$defs/' + definition)
        except (ValidationError, AgentError, TypeError, ValueError):
            raise ServiceError('INTERNAL_ERROR', 500) from None
        return result

    def _authorize(self, record, principal, permission='read'):
        principal.require(record['request']['project_id'], permission)
        if record['owner'] != principal.principal_id:
            raise ServiceError('FORBIDDEN', 403)

    def _record(self, request, principal):
        run_id = 'run_' + uuid4().hex
        snapshot = {'run_id': run_id, 'project_id': request['project_id'], 'workflow': 'intake', 'mode': 'demo',
            'status': 'queued', 'revision': 1, 'prompt_version': PROMPT_VERSION, 'stage': None,
            'output_refs': [], 'errors': [], 'events': [], 'communication_result': None, 'stage_results': []}
        return {'run_id': run_id, 'owner': principal.principal_id, 'write_permission': 'write' in principal.permissions,
            'backend_principal': self.backend.principal_id, 'request': deepcopy(request), 'snapshot': snapshot,
            'logical_id': run_id, 'checkpoints': {}, 'inputs': None, 'children': {}, 'failure': None,
            'effective_revision': request['expected_project_revision'], 'diagnostics': {
                'backend_transport': self.backend.transport_kind, 'llm_called': False, 'backend_called': False,
                'writes_performed': False, 'mock_write_calls': 0, 'harness': None, 'backend_events': []}}

    async def start(self, request, principal, idempotency_key):
        self._validate(request, 'StartRunRequest')
        if request['mode'] != 'demo' or request['workflow'] != 'intake':
            raise ServiceError('MODE_NOT_SUPPORTED', 422)
        principal.require(request['project_id'], 'read')
        principal.require(request['project_id'], 'run')
        if self.enable_mock_writes or self.test_write_policy is not None:
            principal.require(request['project_id'], 'write')
        if request['project_id'] not in self.backend.project_ids:
            raise ServiceError('FORBIDDEN', 403)
        identifier(idempotency_key, maximum=128)
        async with self._lock:
            saved = self.store.lookup(principal.principal_id, 'G01', idempotency_key, request)
            if saved is not None:
                return saved
            record = self._record(request, principal)
            response = self._envelope({'run_id': record['run_id'], 'status': 'queued',
                'poll_path': '/agent/v1/runs/' + record['run_id']}, 'RunAcceptedEnvelope')
            self.store.create(record)
            self.store.remember(principal.principal_id, 'G01', idempotency_key, request, response)
            return response

    async def get(self, run_id, principal):
        record = self.store.get(run_id)
        self._authorize(record, principal)
        return self._envelope(record['snapshot'], 'RunSnapshotEnvelope')

    async def diagnostics(self, run_id, principal):
        record = self.store.get(run_id)
        self._authorize(record, principal)
        return deepcopy(record['diagnostics'])

    def _save(self, record):
        record['snapshot']['revision'] += 1
        self.store.put(record)

    def _stage(self, record, stage, state, code, *, evidence=(), documents=(), tool=None):
        snapshot = record['snapshot']
        snapshot['stage'] = stage
        snapshot['stage_results'] = [item for item in snapshot['stage_results'] if item['stage'] != stage]
        snapshot['stage_results'].append({'stage': stage, 'state': state, 'evidence_ids': list(evidence),
                                         'document_version_ids': list(documents), 'summary': code})
        snapshot['events'].append({'sequence': len(snapshot['events']) + 1, 'stage': stage, 'event_type': state,
                                  'tool_name': tool, 'result_code': code, 'evidence_ids': list(evidence)})
        self._save(record)

    def _fail(self, record, code, *, uncertain=False):
        stage = record['snapshot']['stage'] or 'project_lookup'
        checkpoint = record['checkpoints'].get(stage)
        if uncertain and checkpoint is not None and checkpoint.get('state') == 'pending':
            checkpoint['state'] = 'unknown'
        state = 'unknown' if checkpoint and checkpoint.get('state') == 'unknown' else 'failed'
        record['failure'] = {'code': code, 'stage': stage, 'uncertain': state == 'unknown'}
        record['snapshot']['status'] = 'failed'
        record['snapshot']['errors'] = [{'code': code, 'message': 'Agent execution stopped: ' + code,
                                        'details': {'stage': stage}}]
        self._stage(record, stage, state, code)

    async def _current_revision(self, record):
        project = await self.backend.get_project(record['request']['project_id'])
        if project['data']['revision'] != record['effective_revision']:
            raise ServiceError('STALE_VERSION', 409)

    async def retry(self, run_id, request, principal, idempotency_key):
        async with self._execution_lock:
            return await self._retry(run_id, request, principal, idempotency_key)

    async def _retry(self, run_id, request, principal, idempotency_key):
        self._validate(request, 'RetryRunRequest')
        identifier(idempotency_key, maximum=128)
        async with self._lock:
            parent = self.store.get(run_id)
            self._authorize(parent, principal, 'run')
            principal.require(parent['request']['project_id'], 'read')
            if self.enable_mock_writes or self.test_write_policy is not None:
                principal.require(parent['request']['project_id'], 'write')
            if parent['backend_principal'] != self.backend.principal_id:
                raise ServiceError('PRINCIPAL_CHANGED', 403)
            operation = 'G03:' + run_id
            saved = self.store.lookup(principal.principal_id, operation, idempotency_key, request)
            if saved is not None:
                return saved
            snapshot, failure = parent['snapshot'], parent['failure']
            if snapshot['status'] != 'failed' or failure is None:
                raise ServiceError('RETRY_NOT_ALLOWED', 409)
            if request['expected_revision'] != snapshot['revision']:
                raise ServiceError('STALE_VERSION', 409)
            if request['failed_stage'] != failure['stage']:
                raise ServiceError('RETRY_STAGE_MISMATCH', 409)
            if failure['code'] in NEVER_RETRY or (failure['code'] not in TRANSIENT and not failure['uncertain']):
                raise ServiceError('RETRY_NOT_ALLOWED', 409)
            revision_key = str(snapshot['revision'])
            if revision_key in parent['children']:
                raise ServiceError('RETRY_ALREADY_CREATED', 409)
            # An unacknowledged B07 may already have advanced the revision. Replay
            # that same idempotent operation before applying the current guard.
            uncertain_b07 = failure['stage'] == 'requirements_store' and failure['uncertain']
            if not uncertain_b07:
                try:
                    await self._current_revision(parent)
                except BackendError as exc:
                    raise ServiceError(exc.code, exc.http_status or 503) from None
            child = deepcopy(parent)
            child_id = 'run_' + uuid4().hex
            child.update(run_id=child_id, children={}, failure=None)
            child['snapshot'].update(run_id=child_id, parent_run_id=run_id, status='queued', revision=1,
                                     errors=[], events=[], stage=None)
            child['diagnostics'] = {'backend_transport': self.backend.transport_kind, 'llm_called': False,
                'backend_called': False, 'writes_performed': False, 'mock_write_calls': 0,
                'harness': None, 'backend_events': []}
            response = self._envelope({'run_id': child_id, 'parent_run_id': run_id, 'status': 'queued',
                                      'poll_path': '/agent/v1/runs/' + child_id}, 'RetryAcceptedEnvelope')
            self.store.create(child)
            parent['children'][revision_key] = child_id
            self.store.put(parent)  # Preserve the parent snapshot and its failure history.
            self.store.remember(principal.principal_id, operation, idempotency_key, request, response)
            return response

    async def execute(self, run_id):
        async with self._execution_lock:
            return await self._execute_once(run_id)

    async def _execute_once(self, run_id):
        async with self._lock:
            record = self.store.get(run_id)
            if record['snapshot']['status'] != 'queued':
                raise ServiceError('RUN_NOT_QUEUED', 409)
            record['snapshot']['status'] = 'running'
            self._save(record)
        event_start = len(self.backend.events)
        try:
            if self.backend.principal_id != record['backend_principal']:
                raise ServiceError('PRINCIPAL_CHANGED', 403)
            await asyncio.wait_for(self._execute(record), timeout=self.total_seconds)
        except asyncio.CancelledError:
            self._fail(record, 'EXECUTION_INTERRUPTED', uncertain=True)
            raise
        except asyncio.TimeoutError:
            self._fail(record, 'TIME_LIMIT', uncertain=True)
        except BackendError as exc:
            self._fail(record, exc.code, uncertain=exc.uncertain_write)
        except ServiceError as exc:
            self._fail(record, exc.code)
        except Exception:
            self._fail(record, 'INTERNAL_ERROR')
        finally:
            events = deepcopy(self.backend.events[event_start:])
            record['diagnostics']['backend_events'] = events
            record['diagnostics']['backend_called'] = not self.backend.is_mock and bool(events)
            record['diagnostics']['mock_write_calls'] = sum(event['method'] != 'GET' for event in events) if self.backend.is_mock else 0
            http_writes = [e for e in events if e['method'] != 'GET' and e['transport'] == 'http']
            record['diagnostics']['http_write_calls'] = len(http_writes)
            record['diagnostics']['http_write_successes'] = sum(e['result'] == 'success' for e in http_writes)
            record['diagnostics']['http_write_unconfirmed'] = sum(
                e['result'] in ('request_started', 'response_validated', 'BACKEND_TRANSPORT_ERROR',
                                'BACKEND_RESPONSE_INVALID') or (e['http_status'] or 0) >= 500 or
                (e['result'] != 'success' and e['http_status'] is not None and e['http_status'] < 400)
                for e in http_writes)
            record['diagnostics']['writes_performed'] = any(e['result'] == 'success' for e in http_writes)
            self.store.put(record)
        return self._envelope(record['snapshot'], 'RunSnapshotEnvelope')

    async def _analyze(self, record):
        self._stage(record, 'requirements_analysis', 'running', 'ANALYSIS_STARTED')
        request = record['request']
        registry = (ToolRegistry(request, record['inputs'], self.schemas) if record['inputs'] is not None
                    else HttpToolRegistry(request, self.backend, self.schemas))
        model = self.model_factory()
        context = {'system': PROMPT.read_text(encoding='utf-8'), 'prompt_version': PROMPT_VERSION,
                   'request': deepcopy(request), 'messages': [], 'output_schema': output_schema(self.schemas['agent_proposal'])}
        result = await Harness(model, registry).run(context)
        record['diagnostics']['harness'] = deepcopy(result['execution'])
        record['diagnostics']['model_kind'] = getattr(model, 'kind', 'unknown')
        record['diagnostics']['llm_called'] = result['execution']['llm_called']
        for event in result['execution']['events']:
            if event['event'] in ('tool_request', 'tool_result'):
                stage = {'get_project': 'project_lookup', 'get_project_emails': 'email_lookup'}[event['name']]
                state = 'running' if event['event'] == 'tool_request' else 'succeeded'
                self._stage(record, stage, state, event['event'].upper(), tool=event['name'])
        if set(registry.retrieved) == {'project_response', 'emails_response'}:
            record['inputs'] = deepcopy(registry.retrieved)
        if 'error' in result:
            cause = getattr(registry, 'last_error', None)
            if cause is not None:
                raise cause
            preceding = [event for event in result['execution']['events'] if event['event'] != 'stopped']
            if not preceding or preceding[-1]['event'] != 'tool_request':
                self._stage(record, 'requirements_analysis', 'running', 'ANALYSIS_STOPPED')
            # Harness errors are fixed internal error codes, not model strings.
            raise ServiceError(result['error']['code'], 409)
        output = {key: deepcopy(result['data'][key]) for key in ('analysis_result', 'draft_preview')}
        record['snapshot']['communication_result'] = output
        analysis = output['analysis_result']
        record['snapshot']['input_context'] = {'selection_policy': 'project_context', 'project_id': request['project_id'],
            'project_revision': analysis['project_revision'], 'trigger_email_id': None,
            'source_email_ids': deepcopy(analysis['source_email_ids']), 'coverage': deepcopy(analysis['coverage']),
            'snapshot_status': 'fixed_inputs'}
        record['checkpoints']['requirements_analysis'] = {'state': 'succeeded'}
        self._stage(record, 'requirements_analysis', 'succeeded', 'OUTPUT_VALIDATED', evidence=analysis['source_email_ids'])
        self._stage(record, 'question_or_reply_drafting', 'succeeded', 'DRAFT_PREVIEW_READY', evidence=analysis['source_email_ids'])

    def _changes(self, record):
        analysis = record['snapshot']['communication_result']['analysis_result']
        current = record['inputs']['project_response']['data']['requirements']
        changes = {field: value for field, value in analysis['extracted_requirements'].items()
                   if value is not None and current[field] != value}
        if not changes:
            return None
        sources = {e['source_id'] for e in analysis['field_evidence'] if e['field'] in changes and e['source_type'] == 'email'}
        if len(sources) != 1:
            raise ServiceError('MULTIPLE_SOURCES_REVIEW_REQUIRED', 409)
        return {'expected_revision': record['effective_revision'], 'requirements': changes, 'source_email_id': next(iter(sources))}

    def _operation(self, record, stage, payload):
        saved = record['checkpoints'].get(stage)
        if saved is None:
            saved = {'state': 'pending', 'key': record['logical_id'] + ':' + stage, 'payload': deepcopy(payload)}
            record['checkpoints'][stage] = saved
        else:
            saved['state'] = 'pending'
        self._stage(record, stage, 'running', 'MOCK_WRITE_REQUESTED' if self.backend.is_mock else 'TEST_HTTP_WRITE_REQUESTED')
        return saved

    async def _execute(self, record):
        if 'requirements_analysis' not in record['checkpoints']:
            await self._analyze(record)
        mock_allowed = self.enable_mock_writes and self.backend.is_mock
        test_allowed = (self.test_write_policy is not None and
                        self.test_write_policy is self.backend.test_write_policy and self.backend.test_writes_enabled)
        if not ((mock_allowed or test_allowed) and self.backend.writes_enabled and record['write_permission']):
            self._stage(record, 'requirements_store', 'skipped', 'WRITES_NOT_ENABLED')
            raise ServiceError('WORKFLOW_REVIEW_REQUIRED', 409)
        checkpoint = record['checkpoints'].get('requirements_store')
        if not checkpoint or checkpoint['state'] not in ('succeeded', 'skipped'):
            self._stage(record, 'requirements_store', 'running', 'CONFIRMED_CHANGES_ONLY')
            payload = checkpoint['payload'] if checkpoint else self._changes(record)
            if payload is None:
                record['checkpoints']['requirements_store'] = {'state': 'skipped'}
                self._stage(record, 'requirements_store', 'skipped', 'NO_CONFIRMED_CHANGES')
            else:
                operation = self._operation(record, 'requirements_store', payload)
                response = await self.backend.update_requirements(record['request']['project_id'],
                    **deepcopy(operation['payload']), idempotency_key=operation['key'])
                operation.update(state='succeeded', response=deepcopy(response))
                record['effective_revision'] = response['data']['revision']
                self._stage(record, 'requirements_store', 'succeeded', 'B07_SAVED', tool='B07')
        checkpoint = record['checkpoints'].get('draft_store')
        if not checkpoint or checkpoint['state'] != 'succeeded':
            self._stage(record, 'draft_store', 'running', 'CHECK_PROJECT_REVISION')
            await self._current_revision(record)
            payload = checkpoint['payload'] if checkpoint else record['snapshot']['communication_result']['draft_preview']
            operation = self._operation(record, 'draft_store', payload)
            response = await self.backend.create_draft(deepcopy(operation['payload']), idempotency_key=operation['key'])
            operation.update(state='succeeded', response=deepcopy(response))
            receipt = {'operation': 'B08', 'request_id': response['meta']['request_id'], 'document': deepcopy(response['data'])}
            record['snapshot']['communication_result']['draft_save_receipt'] = receipt
            record['snapshot']['communication_result']['analysis_result']['stop_reason'] = 'COMMUNICATION_DRAFT_STORED'
            record['snapshot']['output_refs'] = [{'document_version_id': response['data']['document_version_id']}]
            self._stage(record, 'draft_store', 'succeeded', 'B08_SAVED', documents=[response['data']['document_version_id']], tool='B08')
        receipt = record['snapshot']['communication_result']['draft_save_receipt']['document']
        self._stage(record, 'draft_lookup', 'running', 'B09_LOOKUP', documents=[receipt['document_version_id']], tool='B09')
        response = await self.backend.get_draft(receipt['document_version_id'], project_id=record['request']['project_id'])
        actual = response['data']
        draft = record['snapshot']['communication_result']['draft_preview']
        if any(actual[field] != receipt[field] for field in ('document_version_id', 'target_id', 'target_type', 'target_version', 'content_hash')) or any(
                actual[field] != draft.get(field) for field in ('recipients', 'subject', 'body', 'related_estimate_document_id')):
            raise ServiceError('DOCUMENT_REFERENCE_MISMATCH', 409)
        record['checkpoints']['draft_lookup'] = {'state': 'succeeded', 'response': deepcopy(response)}
        self._stage(record, 'draft_lookup', 'succeeded', 'B09_MATCHED', documents=[receipt['document_version_id']], tool='B09')
        self._stage(record, 'document_validation', 'skipped', 'VALIDATION_APPROVAL_NOT_IMPLEMENTED')
        raise ServiceError('WORKFLOW_REVIEW_REQUIRED', 409)
