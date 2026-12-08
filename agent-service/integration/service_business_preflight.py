"""Authorized live Reader preflight, NOT a mutating business workflow.

Factory startup (existing common Python, agent-service cwd):
  python -B -m uvicorn integration.service_business_preflight:from_env \
      --factory --host 127.0.0.1 --port 8010 --no-access-log

The trusted launcher injects P2_READ_TOKEN, a separately generated
P2_AGENT_SERVICE_CLIENT_TOKEN, and the exact P2_PREFLIGHT_APPROVAL_REFERENCE.
No .env loading, credentials output, paid model calls or Agent-role credential.
Each NEW G01 key reads PRJ-001 through B04; replays retain service idempotency.
"""
import hmac
import os
import re

from agent_runtime import Principal, ServiceError
from .backend import BackendFailure, CommonBackendAdapter, HTTPActivationGrant
from .service import create_app


APPROVAL_REFERENCE = 'USER_MASTER_V2.8_READONLY_PREFLIGHT'
PROJECT_ID = 'PRJ-001'
BACKEND_ORIGIN = 'http://127.0.0.1:8000'
EXECUTION_SCOPE = b'PRJ-001-B04-READONLY-PREFLIGHT'


class _ScopeHeader:
    """Mark all responses without changing the established G01/G02 schemas."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        async def marked_send(message):
            if message['type'] == 'http.response.start':
                message = {**message, 'headers': [
                    *message.get('headers', []),
                    (b'x-p2-execution-scope', EXECUTION_SCOPE),
                ]}
            await send(message)
        await self.app(scope, receive, marked_send)


def create_preflight_app(*, read_token, client_token, approval_reference,
                         transport=None):
    """Trusted host factory. ``transport`` is an explicit focused-test seam."""
    if approval_reference != APPROVAL_REFERENCE:
        raise ValueError('Explicit V2.8 read-only preflight authorization required')
    if not isinstance(client_token, str) or not re.fullmatch(r'[A-Za-z0-9_-]{32,256}', client_token):
        raise ValueError('Separate generated client credential required')
    if not isinstance(read_token, str) or not re.fullmatch(r'[!-~]+', read_token):
        raise ValueError('Reader credential must be injected by the launcher')
    if hmac.compare_digest(client_token, read_token):
        raise ValueError('Client and Backend credentials must be separate')
    if read_token == 'DISABLED-NO-AGENT-CREDENTIAL':
        raise ValueError('Reader credential is not valid')
    expected_authorization = ('Bearer ' + client_token).encode('ascii')
    grant = HTTPActivationGrant(
        BACKEND_ORIGIN, frozenset({PROJECT_ID}), frozenset({'B04'}),
        frozenset(), APPROVAL_REFERENCE,
    )

    async def authorize(scope):
        values = [value for name, value in scope.get('headers', [])
                  if name.lower() == b'authorization']
        if len(values) != 1 or not hmac.compare_digest(values[0], expected_authorization):
            raise ServiceError('UNAUTHENTICATED', 401)
        return Principal('local-preflight-client', {PROJECT_ID}, {'read', 'run'})

    async def execute(request, *, key):
        # Service authorization/validation occurs before this callback. Keep a
        # second project boundary so direct internal misuse also fails closed.
        if request.get('project_id') != PROJECT_ID:
            return {'state': 'BLOCKED', 'error': 'PROJECT_FORBIDDEN'}
        try:
            # A new adapter avoids caching a prior project's revision snapshot.
            # Agent placeholder is not a credential; its operation grant is empty.
            async with CommonBackendAdapter(
                base_url=BACKEND_ORIGIN, read_token=read_token,
                agent_token='DISABLED-NO-AGENT-CREDENTIAL',
                project_ids=grant.project_ids, mode='http', activation=grant,
                timeout=10, transport=transport,
            ) as backend:
                response = await backend.call('B04', project_id=PROJECT_ID,
                                              resource_id=PROJECT_ID)
                project = response['data']
                if project.get('project_id') != PROJECT_ID or project.get('synthetic') is not True:
                    return {'state': 'BLOCKED', 'error': 'SYNTHETIC_PROJECT_REQUIRED'}
                result = {'state': 'BLOCKED', 'mode': backend.transport_label,
                          'project_revision': project['revision']}
                if project['revision'] != request['expected_project_revision']:
                    return {**result, 'error': 'STALE_REVISION'}
                if project['status'] == 'inquiry':
                    return {**result, 'error': 'BACKEND_PLANNING_REQUIRED'}
                # Even a human-updated project never authorizes this read-only
                # service to generate/save candidates, estimate, review or approve.
                return {**result, 'state': 'REVIEW_REQUIRED'}
        except BackendFailure as exc:
            return {'state': 'BLOCKED', 'error': exc.code}

    return _ScopeHeader(create_app(mode='business', executor=execute,
                                  authorize=authorize, authorized=True))


def from_env():
    """Uvicorn factory; missing explicit process configuration fails closed."""
    return create_preflight_app(
        read_token=os.environ.get('P2_READ_TOKEN'),
        client_token=os.environ.get('P2_AGENT_SERVICE_CLIENT_TOKEN'),
        approval_reference=os.environ.get('P2_PREFLIGHT_APPROVAL_REFERENCE'),
    )
