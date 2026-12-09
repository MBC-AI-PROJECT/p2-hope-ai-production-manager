"""Read-only context assembled with the existing validated BackendAdapter."""
from copy import deepcopy
from agent_runtime import ServiceError, canonical_hash
from backend_adapter import BackendAdapter
from .backend_reader import CommonProjectReader

class ContextBuilder:
    def __init__(self, backend):
        if type(backend) not in (BackendAdapter, CommonProjectReader) or not backend.is_mock or backend.writes_enabled:
            raise ValueError('OFFLINE_READ_ONLY_REQUIRED')
        self.backend = backend

    async def build(self, project_id, revision):
        project = (await self.backend.get_project(project_id))['data']
        emails = (await self.backend.get_project_emails(project_id))['data']['items']
        current = (await self.backend.get_project(project_id))['data']
        if project['revision'] != revision or current != project:
            raise ServiceError('STALE_VERSION', 409)
        if not emails:
            raise ServiceError('INCOMPLETE_CONTEXT', 409)
        # Email order is Backend order, not a verified chronological/customer-role classification.
        context = {'project_id': project_id, 'revision': revision,
            'source': 'mock_backend', 'persistence': 'synthetic_fixture_snapshot',
            'project_snapshot': deepcopy(project), 'messages': deepcopy(emails), 'requirements': deepcopy(project['requirements']),
            'initial_inquiry': {'state': 'UNVERIFIED', 'reason': 'chronology_and_sender_role_not_verified'},
            'additional_customer_responses': {'state': 'UNVERIFIED', 'reason': 'chronology_and_sender_role_not_verified'},
            'production_plan': {'state': 'NOT_CONNECTED'},
            'latest_estimate': {'state': 'NOT_CONNECTED'},
            'approval_history': {'state': 'NOT_CONNECTED'},
            'backend_execution_history': {'state': 'NOT_CONNECTED'}}
        return context, {'project': deepcopy(project), 'emails': deepcopy(emails)}

    async def verify(self, project_id, revision, original):
        _, fresh = await self.build(project_id, revision)
        if canonical_hash(fresh) != canonical_hash(original):
            raise ServiceError('CONTEXT_CHANGED', 409)
