"""Candidate ASGI facade (8010 suggested only); import never opens a listener.

G01 four-field request and G02 snapshot envelopes retained. The /result extension
adds a display-only workspace. G03 is blocked; it is never an approval resume.
Execution is awaited in-request, serialized, and process-local, without tasks.
An injected executor accepts ``(request, *, key)`` and returns a host result.
Business authorization requires an embedding-supplied async authorize(scope)
callback returning a Principal. No default credentials or production claim.
"""
import asyncio
from copy import deepcopy
import json
import re
from uuid import uuid4

from agent_runtime import Principal, ServiceError, canonical_hash, identifier
from .frontend import workspace_view


# Fixed public identifiers only: host error text and arbitrary Backend payloads
# may contain credentials. Keep review gates and unknown codes conservative.
_PUBLIC_BLOCKING_CODES = frozenset({
    'BACKEND_PLANNING_REQUIRED', 'MISSING_REQUIREMENTS', 'SERVICE_UNAVAILABLE',
    'STALE_REVISION', 'BACKEND_VALIDATION_FAILED', 'LATEST_PLAN_NOT_PROVEN',
    'RECOVERY_RECONCILIATION_REQUIRED', 'OUTCOME_UNKNOWN_NO_RETRY',
})


def _blocking_reason(result):
    if result['state'] in ('REVIEW_REQUIRED', 'HUMAN_APPROVAL_REQUIRED'):
        return 'HUMAN_REVIEW_REQUIRED'
    for field in ('error', 'reason'):
        code = result.get(field)
        if isinstance(code, str) and code in _PUBLIC_BLOCKING_CODES:
            return code
    return 'HOST_BLOCKED_REVIEW_REQUIRED'



def _diagnostic_projection(value):
    """Allowlisted display-only fields; never serialize raw host payloads."""
    if not isinstance(value, dict):
        return None
    fixed = {'scope': 'LOCAL_READ_ONLY_DIAGNOSTIC', 'pm_mode': 'integration_fixture',
             'input_mode': 'FRESH_GET_BASELINE_THEN_LOCAL_SNAPSHOT_REPLAY',
             'execution_enabled': False, 'customer_acceptance': False, 'business_api_calls': 0}
    if any(type(value.get(k)) is not type(v) or value.get(k) != v for k, v in fixed.items()):
        return None
    allowed = {'verification': ('PASS', 'FAIL', 'BLOCKED', 'NOT_AVAILABLE'),
               'negotiator': ('PREPARED_READ_ONLY', 'BLOCKED', 'NOT_AVAILABLE'),
               'finance': ('CANDIDATE_ONLY', 'BLOCKED', 'NOT_AVAILABLE')}
    if any(value.get(k) not in states for k, states in allowed.items()):
        return None
    return {**fixed, **{k: value[k] for k in allowed}}


class IntegrationService:
    def __init__(self, *, mode='offline', executor=None, authorized=False, authorize=None, max_runs=100):
        if mode not in ('offline', 'business') or type(max_runs) is not int or max_runs < 1:
            raise ValueError('Invalid service configuration')
        if mode == 'business' and (authorized is not True or not callable(executor) or not callable(authorize)):
            raise ValueError('Business mode requires an externally authorized executor')
        self.mode, self.executor, self.max_runs = mode, executor, max_runs
        self.authorize = authorize
        self.lock, self.runs, self.keys = asyncio.Lock(), {}, {}

    async def _offline(self, request, *, key):
        from .host import IntegrationHost, fixture_input
        inp = fixture_input()
        if request['project_id'] != inp['project']['project_id'] or request['expected_project_revision'] != inp['project']['revision']:
            return {'state': 'BLOCKED', 'error': 'FIXTURE_CONTEXT_MISMATCH'}
        async with IntegrationHost() as host:
            return await host.run(inp, key=key)

    def envelope(self, data):
        return {'data': deepcopy(data), 'meta': {'request_id': 'agent_req_' + uuid4().hex, 'schema_version': '1.1'}}

    async def start(self, request, key, principal=None):
        fields = {'project_id', 'workflow', 'mode', 'expected_project_revision'}
        if not isinstance(request, dict) or set(request) != fields:
            raise ServiceError('INVALID_INPUT', 422)
        identifier(request['project_id'])
        identifier(key, maximum=128)
        if self.mode == 'business' or self.authorize is not None:
            if not isinstance(principal, Principal):
                raise ServiceError('UNAUTHENTICATED', 401)
            principal.require(request['project_id'], 'read')
            principal.require(request['project_id'], 'run')
        owner = principal.principal_id if principal else 'offline'
        operation_key = (owner, key)
        revision = request['expected_project_revision']
        if type(revision) is not int or not 1 <= revision <= 2147483647:
            raise ServiceError('INVALID_INPUT', 422)
        if request['workflow'] != 'intake' or request['mode'] != ('demo' if self.mode == 'offline' else 'live'):
            raise ServiceError('MODE_NOT_SUPPORTED', 422)
        digest = canonical_hash(request)
        async with self.lock:
            if operation_key in self.keys:
                old, accepted = self.keys[operation_key]
                if old != digest:
                    raise ServiceError('IDEMPOTENCY_CONFLICT', 409)
                return deepcopy(accepted)
            if len(self.runs) >= self.max_runs:
                raise ServiceError('RUN_CAPACITY_EXCEEDED', 503)
            run_id = 'run_' + uuid4().hex
            accepted = self.envelope({'run_id': run_id, 'status': 'queued', 'poll_path': '/agent/v1/runs/' + run_id})
            self.keys[operation_key] = (digest, accepted)
            self.runs[run_id] = {'owner': owner, 'request': deepcopy(request), 'state': 'OUTCOME_UNKNOWN', 'workspace': None,
                                 'blocking_reasons': ['EXECUTION_INTERRUPTED_NO_AUTOMATIC_RETRY']}
            try:
                execution_key = 'svc_' + canonical_hash({'owner': owner, 'key': key})
                result = await (self.executor or self._offline)(deepcopy(request), key=execution_key)
                if not isinstance(result, dict) or result.get('state') not in ('REVIEW_REQUIRED', 'HUMAN_APPROVAL_REQUIRED', 'BLOCKED', 'OUTCOME_UNKNOWN'):
                    raise ValueError('Invalid host result')
                view = workspace_view(result)
                # Only known display fields are projected; raw host payloads and
                # exception messages (which can include secrets) never leave here.
                view = {k: view[k] for k in ('schema_version', 'human_approval', 'state')}
                view['mode'] = self.mode
                diagnostic = _diagnostic_projection(result.get('diagnostic_handoff'))
                if self.mode == 'business' and diagnostic is not None:
                    view['diagnostic_handoff'] = diagnostic
                document = (result.get('document', {}) if self.mode == 'business'
                            else workspace_view(result).get('document', {}))
                if not isinstance(document, dict):
                    raise ValueError('Invalid document projection')
                if document and any(v is not None for v in document.values()) and document.get('project_id') != request['project_id']:
                    self.runs[run_id].update(state='BLOCKED', workspace=None,
                                            blocking_reasons=['DOCUMENT_PROJECT_MISMATCH'])
                    return deepcopy(accepted)
                view['document'] = {}
                for field in ('project_id', 'document_version_id', 'target_id', 'target_version', 'content_hash'):
                    value = document.get(field)
                    if field == 'target_version':
                        valid = type(value) is int and value >= 1
                    elif field == 'content_hash':
                        valid = isinstance(value, str) and bool(re.fullmatch(r'[a-fA-F0-9]{64}', value))
                    else:
                        valid = isinstance(value, str) and bool(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}', value)) and not any(s in value.lower() for s in ('token', 'secret', 'password', 'bearer', 'sk-'))
                    view['document'][field] = value if valid else None
                option = result.get('selected_option_id')
                view['selected_option_id'] = option if option in ('A', 'B', 'C') else None
                view['requested_project_revision'] = request['expected_project_revision']
                revision = result.get('project_revision')
                view['project_revision'] = revision if type(revision) is int and 1 <= revision <= 2147483647 else None
                transport = result.get('mode')
                view['backend_transport'] = transport if transport in ('http', 'in_process_http', 'mock_contract_test', 'offline_fixture', 'offline_synthetic') else None
                reason = _blocking_reason(result)
                self.runs[run_id].update(state=result['state'], workspace=view, blocking_reasons=[reason])
                view['blocking_reasons'] = [reason]
            except asyncio.CancelledError:
                raise
            except Exception:
                self.runs[run_id]['blocking_reasons'] = ['EXECUTION_FAILED_NO_AUTOMATIC_RETRY']
            return deepcopy(accepted)

    async def __call__(self, scope, receive, send):
        if scope['type'] == 'lifespan':
            while True:
                event = await receive()
                if event['type'] == 'lifespan.startup':
                    await send({'type': 'lifespan.startup.complete'})
                elif event['type'] == 'lifespan.shutdown':
                    await send({'type': 'lifespan.shutdown.complete'})
                    return
        if scope['type'] != 'http':
            return
        try:
            path, method = scope['path'], scope['method']
            principal = None
            if (self.mode == 'business' or self.authorize is not None) and path != '/health':
                try:
                    principal = await self.authorize(scope)
                except Exception:
                    raise ServiceError('UNAUTHENTICATED', 401) from None
                if not isinstance(principal, Principal):
                    raise ServiceError('UNAUTHENTICATED', 401)
            body = bytearray()
            while True:
                event = await receive()
                if event['type'] == 'http.disconnect':
                    return
                body.extend(event.get('body', b''))
                if len(body) > 65536:
                    raise ServiceError('REQUEST_TOO_LARGE', 413)
                if not event.get('more_body', False):
                    break
            headers = {}
            for name, value in scope.get('headers', []):
                name = name.lower()
                if name in headers and name == b'idempotency-key':
                    raise ServiceError('INVALID_INPUT', 422)
                headers[name] = value
            if path == '/health' and method == 'GET':
                response, status = self.envelope({'status': 'ok', 'mode': self.mode, 'durability': 'PROCESS_LOCAL_ONLY', 'candidate_port': 8010}), 200
            elif path == '/agent/v1/runs' and method == 'POST':
                def pairs(items):
                    obj = {}
                    for key, value in items:
                        if key in obj:
                            raise ValueError('Duplicate key')
                        obj[key] = value
                    return obj
                try:
                    request = json.loads(body, object_pairs_hook=pairs)
                    key = headers.get(b'idempotency-key', b'').decode('ascii')
                except (ValueError, UnicodeError):
                    raise ServiceError('INVALID_INPUT', 422) from None
                response, status = await self.start(request, key, principal), 202
            elif path.startswith('/agent/v1/runs/'):
                parts = path[len('/agent/v1/runs/'):].split('/')
                identifier(parts[0])
                record = self.runs.get(parts[0])
                if record is None:
                    raise ServiceError('NOT_FOUND', 404)
                if self.mode == 'business' or self.authorize is not None:
                    principal.require(record['request']['project_id'], 'read')
                    if principal.principal_id != record['owner']:
                        raise ServiceError('FORBIDDEN', 403)
                if parts[1:] == ['retry'] and method == 'POST':
                    raise ServiceError('HUMAN_REVIEW_REQUIRED', 409)
                if method != 'GET' or parts[1:] not in ([], ['result']):
                    raise ServiceError('NOT_FOUND', 404)
                data = {'run_id': parts[0], 'state': record['state'], 'workspace': record['workspace'],
                        'blocking_reasons': record['blocking_reasons'], 'durability': 'PROCESS_LOCAL_ONLY'}
                if not parts[1:]:
                    request = record['request']
                    code = 'EXECUTION_INTERRUPTED' if record['state'] == 'OUTCOME_UNKNOWN' else 'WORKFLOW_REVIEW_REQUIRED'
                    data = {'run_id': parts[0], 'project_id': request['project_id'],
                            'workflow': request['workflow'], 'mode': request['mode'],
                            'status': 'failed', 'revision': 1, 'prompt_version': 'integration-sprint02',
                            'stage': 'human_review_boundary', 'output_refs': [],
                            'errors': [{'code': code, 'message': 'Human review is required before further execution.', 'details': {}}],
                            'events': [], 'communication_result': None, 'stage_results': []}
                response, status = self.envelope(data), 200
            else:
                raise ServiceError('NOT_FOUND', 404)
        except ServiceError as exc:
            status, response = exc.http_status, {'error': {'code': exc.code}}
        except Exception:
            status, response = 500, {'error': {'code': 'INTERNAL_ERROR'}}
        encoded = json.dumps(response, ensure_ascii=False, allow_nan=False).encode('utf-8')
        await send({'type': 'http.response.start', 'status': status, 'headers': [(b'content-type', b'application/json'), (b'cache-control', b'no-store')]})
        await send({'type': 'http.response.body', 'body': encoded})


def create_app(**kwargs):
    return IntegrationService(**kwargs)


app = create_app()
