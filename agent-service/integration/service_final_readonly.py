"""Separate G01 diagnostic factory; never a post-B20 business executor.

Existing intake wire enum is retained only as the facade's diagnostic trigger.
Clients must explicitly select this scope. Existing 8010 preflight is untouched.
Fresh GETs confirm a host baseline; historical B18/policy/plan are NOT refreshed.
No startup listener, .env loading, writes, LLM, or credentials in diagnostics.
The facade's human_approval.approved=false means this run grants no approval;
it does not deny the separately fetched historical B20 approval record.
Sequential GETs are not an atomic database snapshot or a write authorization.
"""
from copy import deepcopy
import hmac
import json
import os
from pathlib import Path
import re

from agent_runtime import Principal, ServiceError
from .backend import CommonBackendAdapter, HTTPActivationGrant, BackendFailure
from .service import create_app
from .final_readonly_flow import run_final_readonly_flow

APPROVAL_REFERENCE = 'USER_V3.2_FINAL_READONLY_DIAGNOSTIC'
EXECUTION_SCOPE = b'PRJ-001-FINAL-READONLY-DIAGNOSTIC-NO-BUSINESS-EXECUTION'
ORIGIN = 'http://127.0.0.1:8000'
PID = 'PRJ-001'


class _ScopedApp:
    def __init__(self):
        self.app = None
        self.last_result = None

    async def __call__(self, scope, receive, send):
        async def marked(message):
            if message['type'] == 'http.response.start':
                message = {**message, 'headers': [*message.get('headers', []),
                    (b'x-p2-execution-scope', EXECUTION_SCOPE),
                    (b'x-p2-input-mode', b'FRESH-GET-BASELINE-CHECK-THEN-LOCAL-SNAPSHOT-REPLAY')]}
            await send(message)
        await self.app(scope, receive, marked)


def create_final_readonly_app(*, read_token, client_token, approval_reference,
                              flow_inputs, transport=None):
    """Host inputs omit principal. transport is the in-process test seam only."""
    if approval_reference != APPROVAL_REFERENCE:
        raise ValueError('READONLY_DIAGNOSTIC_AUTHORIZATION_REQUIRED')
    if not isinstance(client_token, str) or not re.fullmatch(r'[A-Za-z0-9_-]{32,256}', client_token):
        raise ValueError('SEPARATE_CLIENT_CREDENTIAL_REQUIRED')
    if not isinstance(read_token, str) or not re.fullmatch(r'[!-~]+', read_token) or hmac.compare_digest(read_token, client_token):
        raise ValueError('SEPARATE_READER_CREDENTIAL_REQUIRED')
    baseline = deepcopy(flow_inputs)
    if set(baseline) != {'approved', 'verification_bundle', 'expected_target', 'historical_receipts', 'offline_records'}:
        raise ValueError('INVALID_HOST_INPUTS')
    if baseline['approved']['project']['project_id'] != PID:
        raise ValueError('PROJECT_FORBIDDEN')
    principal = Principal('final-readonly-diagnostic', {PID}, {'read', 'run', 'finance_handoff'})
    grant = HTTPActivationGrant(ORIGIN, frozenset({PID}), frozenset({'B04', 'B17', 'B21', 'B16'}),
                                frozenset(), APPROVAL_REFERENCE)
    expected_auth = ('Bearer ' + client_token).encode('ascii')
    wrapped = _ScopedApp()

    async def authorize(scope):
        auth = [v for k, v in scope.get('headers', []) if k.lower() == b'authorization']
        if len(auth) != 1 or not hmac.compare_digest(auth[0], expected_auth):
            raise ServiceError('UNAUTHENTICATED', 401)
        return principal

    async def execute(request, *, key):
        wrapped.last_result = {'state': 'BLOCKED', 'scope': EXECUTION_SCOPE.decode(),
                               'business_write_calls': 0, 'fresh_gets': []}
        observation = wrapped.last_result
        if request.get('project_id') != PID:
            return {'state': 'BLOCKED'}
        try:
            async with CommonBackendAdapter(base_url=ORIGIN, read_token=read_token,
                    agent_token='DISABLED-NO-AGENT-CREDENTIAL', project_ids=grant.project_ids,
                    mode='http', activation=grant, transport=transport, timeout=10) as backend:
                async def get(op, **kwargs):
                    response = await backend.call(op, project_id=PID, **kwargs)
                    observation['fresh_gets'].append(op)
                    return response['data']
                project = await get('B04', resource_id=PID)
                if project['revision'] != request['expected_project_revision']:
                    observation['error'] = 'STALE_REVISION'
                    return {'state': 'BLOCKED', 'error': 'STALE_REVISION'}
                saved = baseline['approved']
                estimate = await get('B17', resource_id=saved['estimate']['document_version_id'])
                approvals = await get('B21')
                estimates = await get('B16', resource_id=PID)
                if approvals.get('next_cursor') or estimates.get('next_cursor'):
                    raise ValueError('INCOMPLETE_LIST_REVIEW_REQUIRED')
                matches = [a for a in approvals['items'] if a['approval_id'] == saved['approval']['approval_id']]
                if project != saved['project'] or estimate != saved['estimate'] or matches != [saved['approval']]:
                    raise ValueError('FRESH_BASELINE_MISMATCH')
                family = [e for e in estimates['items'] if e['target_id'] == estimate['target_id']]
                if not family or max(e['target_version'] for e in family) != estimate['target_version']:
                    raise ValueError('LATEST_ESTIMATE_NOT_PROVEN')
                latest = [e for e in family if e['target_version'] == estimate['target_version']]
                if len(latest) != 1 or any(latest[0][k] != estimate[k] for k in
                        ('project_id', 'document_version_id', 'target_id', 'target_version', 'content_hash')):
                    raise ValueError('LATEST_ESTIMATE_BINDING_MISMATCH')
                args = deepcopy(baseline)
                args['approved'].update(project=project, estimate=estimate, approval=matches[0])
                args['verification_bundle']['estimate'] = estimate
                result = run_final_readonly_flow(**args, principal=principal)
                observation.update(state=result['state'], flow=result,
                    freshness='PROJECT_ESTIMATE_APPROVAL_LIST_FRESH_GET; PLAN_POLICY_B18_HISTORICAL',
                    transport=backend.transport_label)
                stages = result.get('stages', {})
                diagnostic = {
                    'scope': 'LOCAL_READ_ONLY_DIAGNOSTIC',
                    'pm_mode': result.get('pm_mode'),
                    'input_mode': 'FRESH_GET_BASELINE_THEN_LOCAL_SNAPSHOT_REPLAY',
                    'execution_enabled': result.get('execution_enabled'),
                    'customer_acceptance': result.get('customer_acceptance'),
                    'business_api_calls': result.get('business_api_calls'),
                    'verification': stages.get('verification', {}).get('diagnostic_status', 'NOT_AVAILABLE'),
                    'negotiator': stages.get('negotiator', {}).get('state', 'NOT_AVAILABLE'),
                    'finance': stages.get('finance', {}).get('status', 'NOT_AVAILABLE'),
                }
                return {'state': result['state'], 'document': estimate,
                        'diagnostic_handoff': diagnostic,
                        'project_revision': project['revision'], 'mode': backend.transport_label}
        except BackendFailure as exc:
            observation['error'] = exc.code
        except Exception:
            observation['error'] = 'BASELINE_OR_READ_FAILURE_REVIEW_REQUIRED'
        return {'state': 'BLOCKED'}

    wrapped.app = create_app(mode='business', executor=execute, authorize=authorize, authorized=True)
    return wrapped


def from_env():
    """Explicit launcher path only; no search, fallback or server startup."""
    path = os.environ.get('P2_FINAL_READONLY_INPUT_PATH')
    if not path:
        raise ValueError('HOST_INPUT_PATH_REQUIRED')
    return create_final_readonly_app(read_token=os.environ.get('P2_READ_TOKEN'),
        client_token=os.environ.get('P2_AGENT_SERVICE_CLIENT_TOKEN'),
        approval_reference=os.environ.get('P2_FINAL_READONLY_APPROVAL_REFERENCE'),
        flow_inputs=json.loads(Path(path).read_text(encoding='utf-8-sig')))
