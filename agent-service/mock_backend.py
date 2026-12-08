"""Explicit synthetic in-memory HTTP demo, never a Backend/DB implementation.

Only original Backend inputs are loaded. Saved FE analysis answers are not used.
Mutations and document hashes here are simulated and carry no business authority.
"""
from copy import deepcopy
from datetime import datetime, timezone
import json
from uuid import uuid4

import httpx2

from agent_runtime import canonical_hash
from communication_agent import load_package


class MockBackend:
    def __init__(self, scenario='normal_inquiry'):
        package = load_package()
        if scenario not in ('normal_inquiry', 'missing_shoot_date'):
            raise ValueError('Only named synthetic inquiry inputs are supported')
        backend = package['scenarios'][scenario]['backend']
        self.project = deepcopy(backend['project_response']['data'])
        self.emails = deepcopy(backend['emails_response']['data']['items'])
        self.project_id = self.project['project_id']
        self.documents, self.calls, self._saved = {}, [], {}
        self.transport = httpx2.MockTransport(self.handle)

    def _success(self, data, status=200):
        return httpx2.Response(status, json={'data': deepcopy(data), 'meta': {
            'request_id': 'mock_req_' + uuid4().hex, 'schema_version': '1.1'}})

    def _failure(self, status, code):
        return httpx2.Response(status, json={'error': {'code': code, 'message': 'Synthetic mock failure', 'details': {}},
                                            'request_id': 'mock_req_' + uuid4().hex})

    def handle(self, request):
        method, path = request.method, request.url.path
        body = json.loads(request.content) if request.content else None
        key = request.headers.get('Idempotency-Key')
        # No authorization, credentials, or request object enters evidence.
        self.calls.append({'method': method, 'path': path, 'body': deepcopy(body), 'key': key})
        base = '/api/v1/projects/' + self.project_id
        if method == 'GET' and path == base:
            return self._success(self.project)
        if method == 'GET' and path == base + '/emails':
            return self._success({'items': self.emails, 'next_cursor': None})
        if method == 'GET' and path.startswith('/api/v1/email-drafts/'):
            document = self.documents.get(path.rsplit('/', 1)[-1])
            return self._success(document) if document else self._failure(404, 'NOT_FOUND')
        if method not in ('PATCH', 'POST'):
            return self._failure(404, 'NOT_FOUND')
        identity = (method, path, key)
        digest = canonical_hash(body)
        if identity in self._saved:
            old_digest, status, payload = self._saved[identity]
            return httpx2.Response(status, json=deepcopy(payload)) if digest == old_digest else self._failure(409, 'IDEMPOTENCY_CONFLICT')
        if not key:
            return self._failure(422, 'INVALID_INPUT')
        if method == 'PATCH' and path == base + '/requirements':
            if body['expected_revision'] != self.project['revision']:
                return self._failure(409, 'STALE_VERSION')
            if body['source_email_id'] not in {email['email_id'] for email in self.emails}:
                return self._failure(404, 'NOT_FOUND')
            self.project['requirements'].update(deepcopy(body['requirements']))
            self.project['requirements']['missing_fields'] = [name for name, value in self.project['requirements'].items()
                                                             if name != 'missing_fields' and value is None]
            self.project['revision'] += 1
            data = {k: v for k, v in self.project.items() if k not in ('contract_id', 'contract')}
            response = self._success(data)
        elif method == 'POST' and path == '/api/v1/email-drafts' and body['project_id'] == self.project_id:
            document_id = 'MOCK-DOC-' + uuid4().hex
            receipt = {'document_version_id': document_id, 'target_type': 'EMAIL', 'target_id': 'MOCK-DRAFT-' + uuid4().hex,
                       'target_version': 1, 'content_hash': digest, 'status': 'draft'}
            self.documents[document_id] = {**receipt, **deepcopy(body), 'related_estimate_document_id': body.get('related_estimate_document_id'),
                'materialization_status': 'ready', 'created_at': datetime.now(timezone.utc).isoformat(),
                'approval_status': None, 'approval_history': []}
            response = self._success(receipt, 201)
        else:
            return self._failure(404, 'NOT_FOUND')
        self._saved[identity] = (digest, response.status_code, response.json())
        return response
