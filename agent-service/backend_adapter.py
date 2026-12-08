"""B04/B06/B07/B08/B09 client. Writes require MockTransport or a verified TEST host.

Wire shapes follow Backend 9d59533 and the existing v0.2 handover subset.
Neither credentials nor environment files are loaded by this module.
"""
from copy import deepcopy
from datetime import date
import hashlib
import json
import math
import re
from urllib.parse import urlsplit

import httpx2
from jsonschema.exceptions import ValidationError

from communication_agent import AgentError, load_package, unique_object, validate


IDENTIFIER = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}$')
KEY = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$')
REQUEST_ID = re.compile(r'^req_[A-Za-z0-9_-]{1,96}$|^mock_req_[A-Za-z0-9_-]{1,96}$')
ADDRESS = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._+-]*@example\.invalid$')
HASH = re.compile(r'^[0-9a-f]{64}$')
FIELDS = ('video_type', 'budget_krw', 'shoot_date', 'location_label', 'delivery_date', 'deliverable_spec')
ERROR_CODES = frozenset({'UNAUTHENTICATED', 'FORBIDDEN', 'NOT_FOUND', 'IDEMPOTENCY_CONFLICT',
    'DUPLICATE_RESOURCE', 'STALE_VERSION', 'INVALID_TRANSITION', 'REVIEW_REQUIRED', 'VALIDATION_ERROR',
    'INVALID_INPUT', 'VALIDATION_FAILED', 'INTERNAL_ERROR', 'SERVICE_UNAVAILABLE'})


class BackendError(AgentError):
    def __init__(self, code, *, http_status=None, request_id=None, uncertain_write=False):
        super().__init__(code, 'Backend adapter stopped: ' + code)
        self.http_status = http_status
        self.request_id = request_id
        self.uncertain_write = uncertain_write


def _identifier(value):
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise BackendError('INVALID_INPUT')
    return value


def _text(value, maximum, *, trim=False):
    if not isinstance(value, str) or not 1 <= len(value) <= maximum or '\0' in value:
        raise BackendError('INVALID_INPUT')
    if trim and not value.strip():
        raise BackendError('INVALID_INPUT')


def _reject_number(value):
    raise ValueError('Invalid JSON number')


class BackendAdapter:
    def __init__(self, *, base_url, read_token, write_token=None, project_ids, transport=None,
                 allow_network=False, allow_writes=False, principal_id='local-agent', timeout=10,
                 max_pages=10, max_emails=200, test_write_policy=None):
        # Explicit configuration is injected by the host; no .env or os.environ access.
        if type(allow_network) is not bool or type(allow_writes) is not bool:
            raise BackendError('INVALID_CONFIGURATION')
        try:
            parsed = urlsplit(base_url)
            valid = parsed.scheme in ('http', 'https') and parsed.hostname and not (
                parsed.username or parsed.password or parsed.query or parsed.fragment)
            valid = valid and parsed.path.rstrip('/') in ('', '/api/v1')
            if parsed.scheme == 'http' and parsed.hostname not in ('localhost', '127.0.0.1', '::1'):
                valid = False
            if not valid:
                raise ValueError()
            parsed.port  # Validate malformed ports without attempting a connection.
        except (TypeError, ValueError):
            raise BackendError('INVALID_CONFIGURATION') from None
        if (not isinstance(read_token, str) or not re.fullmatch(r'[!-~]+', read_token) or
            (write_token is not None and (not isinstance(write_token, str) or
             not re.fullmatch(r'[!-~]+', write_token) or write_token == read_token))):
            raise BackendError('INVALID_CONFIGURATION')
        if isinstance(project_ids, (str, bytes)):
            raise BackendError('INVALID_CONFIGURATION')
        try:
            self.project_ids = frozenset(_identifier(value) for value in project_ids)
        except (TypeError, BackendError):
            raise BackendError('INVALID_CONFIGURATION') from None
        if not self.project_ids:
            raise BackendError('INVALID_CONFIGURATION')
        if any(type(value) is not int or value < 1 for value in (max_pages, max_emails)):
            raise BackendError('INVALID_CONFIGURATION')
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
            raise BackendError('INVALID_CONFIGURATION')
        self.principal_id = _identifier(principal_id)
        self.is_mock = isinstance(transport, httpx2.MockTransport)
        if not self.is_mock and not allow_network:
            raise BackendError('NETWORK_NOT_APPROVED')
        self.transport_kind = 'mock_http' if self.is_mock else 'http'
        self.test_write_policy = test_write_policy
        self._origin = parsed.scheme + '://' + parsed.netloc
        if test_write_policy is not None:
            from test_backend_policy import TestBackendPolicy, TestBackendPolicyError
            if (type(test_write_policy) is not TestBackendPolicy or self.is_mock or transport is not None or
                    not allow_network or not allow_writes or write_token is None or
                    min(len(read_token), len(write_token)) < 32):
                raise BackendError('INVALID_CONFIGURATION')
            try:
                test_write_policy.check(self._origin, self.principal_id, self.project_ids)
            except TestBackendPolicyError:
                raise BackendError('TEST_BACKEND_NOT_VERIFIED') from None
        self.writes_enabled = self.is_mock and allow_writes and write_token is not None
        self.test_writes_enabled = test_write_policy is not None
        self.writes_enabled = self.writes_enabled or self.test_writes_enabled
        self._read_token, self._write_token = read_token, write_token
        self._schemas = load_package()['schemas']['backend_openapi_subset']
        self._operations = {}
        self.events = []
        self.max_pages, self.max_emails = max_pages, max_emails
        origin = parsed.scheme + '://' + parsed.netloc
        self._client = httpx2.AsyncClient(base_url=origin, transport=transport, timeout=timeout,
                                         trust_env=False, follow_redirects=False, verify=True)

    async def close(self):
        await self._client.aclose()

    def _scope(self, project_id):
        _identifier(project_id)
        if project_id not in self.project_ids:
            raise BackendError('PROJECT_FORBIDDEN')

    def _validate(self, value, schema):
        try:
            validate(value, self._schemas, '#/components/schemas/' + schema)
        except (ValidationError, AgentError, TypeError, ValueError, RecursionError):
            raise BackendError('BACKEND_RESPONSE_INVALID') from None

    def _project(self, result, project_id):
        data = result['data']
        if data['project_id'] != project_id or data['synthetic'] is not True:
            raise BackendError('PROJECT_FORBIDDEN')
        if type(data['revision']) is not int or data['revision'] < 1:
            raise BackendError('BACKEND_RESPONSE_INVALID')
        req = data['requirements']
        if set(req['missing_fields']) != {field for field in FIELDS if req[field] is None}:
            raise BackendError('BACKEND_RESPONSE_INVALID')

    def _write(self, operation, path, payload, key):
        if not self.writes_enabled:
            raise BackendError('WRITE_NOT_APPROVED')
        if not isinstance(key, str) or not KEY.fullmatch(key):
            raise BackendError('INVALID_INPUT')
        body = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
        digest = hashlib.sha256(body.encode('utf-8')).hexdigest()
        identity = (self.principal_id, operation, path, key)
        previous = self._operations.get(identity)
        if previous is not None and previous != digest:
            raise BackendError('IDEMPOTENCY_CONFLICT')
        if previous is None and len(self._operations) >= 1000:
            raise BackendError('OPERATION_LIMIT')
        self._operations[identity] = digest

    async def _request(self, operation, method, path, *, schema, expected_status=200, params=None,
                       payload=None, idempotency_key=None):
        writing = method != 'GET'
        if self.test_write_policy is not None:
            from test_backend_policy import TestBackendPolicyError
            try:
                self.test_write_policy.check(self._origin, self.principal_id, self.project_ids)
            except TestBackendPolicyError:
                raise BackendError('TEST_BACKEND_NOT_VERIFIED') from None
        if writing:
            allowed = ((operation, method, path) == ('B07', 'PATCH', '/api/v1/projects/PRJ-001/requirements') or
                       (operation, method, path) == ('B08', 'POST', '/api/v1/email-drafts'))
            if not self.writes_enabled or (self.test_writes_enabled and not allowed):
                raise BackendError('WRITE_NOT_APPROVED')
        headers = {'Accept': 'application/json', 'Authorization': 'Bearer ' + (
            self._write_token if writing else self._read_token)}
        if writing:
            headers['Idempotency-Key'] = idempotency_key
        event = {'operation': operation, 'method': method, 'path': path, 'transport': self.transport_kind,
                 'http_status': None, 'request_id': None, 'result': 'request_started'}
        self.events.append(event)
        try:
            response = await self._client.request(method, path, headers=headers, params=params, json=payload)
        except httpx2.HTTPError:
            event['result'] = 'BACKEND_TRANSPORT_ERROR'
            raise BackendError('BACKEND_TRANSPORT_ERROR', uncertain_write=writing) from None
        event['http_status'] = response.status_code
        try:
            if len(response.content) > 1024 * 1024:
                raise ValueError()
            result = json.loads(response.content.decode('utf-8'), object_pairs_hook=unique_object,
                                parse_constant=_reject_number)
        except (ValueError, UnicodeError, RecursionError):
            event['result'] = 'BACKEND_RESPONSE_INVALID'
            raise BackendError('BACKEND_RESPONSE_INVALID', http_status=response.status_code,
                               uncertain_write=writing) from None
        if response.status_code != expected_status:
            source_code = result.get('error', {}).get('code') if isinstance(result, dict) and isinstance(result.get('error'), dict) else None
            code = source_code if isinstance(source_code, str) and source_code in ERROR_CODES else 'BACKEND_HTTP_ERROR'
            req = result.get('request_id') if isinstance(result, dict) else None
            req = req if isinstance(req, str) and REQUEST_ID.fullmatch(req) else None
            event.update(result=code, request_id=req)
            raise BackendError(code, http_status=response.status_code, request_id=req,
                               uncertain_write=writing and (response.status_code >= 500 or response.status_code < 400))
        try:
            self._validate(result, schema)
        except BackendError:
            event['result'] = 'BACKEND_RESPONSE_INVALID'
            raise BackendError('BACKEND_RESPONSE_INVALID', http_status=response.status_code,
                               uncertain_write=writing) from None
        req = result['meta']['request_id']
        event.update(result='response_validated' if writing else 'success', request_id=req if isinstance(req, str) and REQUEST_ID.fullmatch(req) else None)
        return result

    async def get_project(self, project_id):
        self._scope(project_id)
        result = await self._request('B04', 'GET', '/api/v1/projects/' + project_id, schema='Success_ProjectDetail_')
        self._project(result, project_id)
        return result

    async def get_project_emails(self, project_id):
        self._scope(project_id)
        cursor, seen_cursors, seen_emails, all_items = None, set(), set(), []
        last = None
        for _ in range(self.max_pages):
            params = {'limit': 100}
            if cursor is not None:
                params['cursor'] = cursor
            last = await self._request('B06', 'GET', '/api/v1/projects/' + project_id + '/emails',
                                       schema='Success_Page_Email__', params=params)
            for item in last['data']['items']:
                if item['project_id'] != project_id or item['synthetic'] is not True:
                    raise BackendError('PROJECT_FORBIDDEN')
                _identifier(item['email_id'])
                if item['email_id'] in seen_emails:
                    raise BackendError('BACKEND_RESPONSE_INVALID')
                seen_emails.add(item['email_id'])
                all_items.append(item)
                if len(all_items) > self.max_emails:
                    raise BackendError('CONTEXT_INCOMPLETE')
            cursor = last['data']['next_cursor']
            if cursor is None:
                result = deepcopy(last)
                result['data'] = {'items': all_items, 'next_cursor': None}
                return result
            if not isinstance(cursor, str) or not 1 <= len(cursor) <= 1024 or cursor in seen_cursors:
                raise BackendError('CONTEXT_INCOMPLETE')
            seen_cursors.add(cursor)
        raise BackendError('CONTEXT_INCOMPLETE')

    async def update_requirements(self, project_id, *, expected_revision, requirements, source_email_id, idempotency_key):
        self._scope(project_id)
        if type(expected_revision) is not int or not 1 <= expected_revision <= 2147483647:
            raise BackendError('INVALID_INPUT')
        _identifier(source_email_id)
        if not isinstance(requirements, dict) or not requirements or set(requirements) - set(FIELDS):
            raise BackendError('INVALID_INPUT')
        for field, value in requirements.items():
            # None is unknown in analysis but delete in B07: no delete path is exposed here.
            if value is None:
                raise BackendError('INVALID_INPUT')
            if field == 'budget_krw':
                if type(value) is not int or not 0 <= value <= 9007199254740991:
                    raise BackendError('INVALID_INPUT')
            elif field in ('shoot_date', 'delivery_date'):
                try:
                    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
                        raise ValueError()
                    date.fromisoformat(value)
                except ValueError:
                    raise BackendError('INVALID_INPUT') from None
            else:
                _text(value, 2000)
        payload = {'expected_revision': expected_revision, 'requirements': deepcopy(requirements),
                   'source_email_id': source_email_id}
        path = '/api/v1/projects/' + project_id + '/requirements'
        self._write('PATCH', path, payload, idempotency_key)
        result = await self._request('B07', 'PATCH', path, schema='Success_Project_', payload=payload,
                                     idempotency_key=idempotency_key)
        try:
            self._project(result, project_id)
            if result['data']['revision'] != expected_revision + 1 or any(
                    result['data']['requirements'][key] != value for key, value in requirements.items()):
                raise BackendError('BACKEND_RESPONSE_INVALID')
        except BackendError as exc:
            raise BackendError(exc.code, uncertain_write=True) from None
        self.events[-1]['result'] = 'success'
        return result

    async def create_draft(self, payload, *, idempotency_key):
        required = {'project_id', 'recipients', 'subject', 'body'}
        if not isinstance(payload, dict) or not required <= set(payload) or set(payload) - required - {'related_estimate_document_id'}:
            raise BackendError('INVALID_INPUT')
        self._scope(payload['project_id'])
        recipients = payload['recipients']
        if not isinstance(recipients, list) or not 1 <= len(recipients) <= 50 or any(
            not isinstance(address, str) or len(address) > 254 or not ADDRESS.fullmatch(address) for address in recipients):
            raise BackendError('INVALID_INPUT')
        _text(payload['subject'], 200, trim=True)
        _text(payload['body'], 50000)
        if payload.get('related_estimate_document_id') is not None:
            _identifier(payload['related_estimate_document_id'])
        path = '/api/v1/email-drafts'
        self._write('POST', path, payload, idempotency_key)
        result = await self._request('B08', 'POST', path, schema='Success_DraftCreated_', expected_status=201,
                                     payload=payload, idempotency_key=idempotency_key)
        data = result['data']
        try:
            _identifier(data['document_version_id']); _identifier(data['target_id'])
            if type(data['target_version']) is not int or not HASH.fullmatch(data['content_hash']):
                raise BackendError('BACKEND_RESPONSE_INVALID')
        except BackendError:
            raise BackendError('BACKEND_RESPONSE_INVALID', uncertain_write=True) from None
        self.events[-1]['result'] = 'success'
        return result

    async def get_draft(self, document_version_id, *, project_id):
        self._scope(project_id)
        _identifier(document_version_id)
        result = await self._request('B09', 'GET', '/api/v1/email-drafts/' + document_version_id,
                                     schema='Success_EmailDraft_')
        data = result['data']
        if data['document_version_id'] != document_version_id or data['project_id'] != project_id:
            raise BackendError('PROJECT_FORBIDDEN')
        for approval in data['approval_history']:
            if any(approval[key] != data[key] for key in ('project_id', 'document_version_id', 'target_type',
                                                         'target_id', 'target_version', 'content_hash')):
                raise BackendError('BACKEND_RESPONSE_INVALID')
        states = {approval['approval_status'] for approval in data['approval_history']}
        expected_summary = next((state for state in ('approved', 'pending', 'rejected') if state in states), None)
        if data['approval_status'] != expected_summary:
            raise BackendError('BACKEND_RESPONSE_INVALID')
        return result
