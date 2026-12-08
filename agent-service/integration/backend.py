"""Main V0.14 contract adapter. Explicit HTTP activation; no live fallback.

Project revision preflight is not atomic: Backend must still enforce its business
gates. Document bindings and idempotency are process-local, never restart safety.
"""
import asyncio
from dataclasses import dataclass
from copy import deepcopy
import json
import math
from pathlib import Path
import re
from urllib.parse import urlsplit
from typing import Protocol
import httpx2
from jsonschema import Draft202012Validator, FormatChecker
from agent_runtime import canonical_hash, identifier

CONTRACT_PATH = Path(__file__).resolve().parents[2] / 'docs/openapi-v0.14-candidate.json'
READ = frozenset({'B04', 'B06', 'B09', 'B13', 'B17', 'B21',
                  'candidateProductionPlanList', 'candidateProductionPlanDetail'})
WRITE = frozenset({'B07', 'B08', 'B12', 'B14', 'B15', 'B18',
                   'candidateProductionPlanSave', 'B35'})
HTTP_READ = READ | frozenset({'B16', 'B41'})


class BackendFailure(Exception):
    def __init__(self, code, *, http_status=None, state='BLOCKED'):
        self.code, self.http_status, self.state = code, http_status, state
        super().__init__(code)


def check(condition, code):
    if not condition:
        raise BackendFailure(code)


class BackendHTTPInterface(Protocol):
    async def call(self, operation, *, project_id, resource_id=None, body=None, key=None,
                   expected_revision=None, document_version=None, content_hash=None,
                   expected_target_version=None, plan_version=None, params=None) -> dict: ...


@dataclass(frozen=True)
class HTTPActivationGrant:
    """Caller-supplied approval record, never inferred from configuration or tokens."""
    base_url: str
    project_ids: frozenset[str]
    read_operations: frozenset[str]
    write_operations: frozenset[str]
    approval_reference: str


class RecoveryLedger(Protocol):
    """Durably and atomically reserve before dispatch; false means never replay.

    Production implementations MUST survive restart and coordinate all writers.
    Entries are never cleared by this adapter, even on a known failure. Recovery
    requires independent reconciliation and approval outside this adapter.
    """
    def reserve(self, key: tuple, digest: str) -> bool: ...


class CommonBackendAdapter:
    def __init__(self, *, base_url, read_token, agent_token, project_ids, transport=None, timeout=5,
                 mode='mock', activation=None, recovery_ledger=None):
        check(mode in ('mock', 'http'), 'TRANSPORT_MODE_INVALID')
        if mode == 'mock':
            check(type(transport) is httpx2.MockTransport, 'MOCK_TRANSPORT_REQUIRED')
        else:
            check(type(activation) is HTTPActivationGrant, 'HTTP_ACTIVATION_REQUIRED')
            check(isinstance(activation.approval_reference, str) and bool(activation.approval_reference.strip()),
                  'HTTP_ACTIVATION_REQUIRED')
            check(base_url == activation.base_url, 'HTTP_URL_NOT_APPROVED')
            check(type(activation.read_operations) is frozenset and activation.read_operations <= HTTP_READ and
                  type(activation.write_operations) is frozenset and activation.write_operations <= WRITE,
                  'HTTP_OPERATION_SCOPE_INVALID')
            check(type(activation.project_ids) is frozenset, 'HTTP_PROJECT_SCOPE_INVALID')
        parsed = urlsplit(base_url)
        check(parsed.scheme in ('http', 'https') and bool(parsed.hostname) and
              not (parsed.username or parsed.password or parsed.query or parsed.fragment) and
              parsed.path in ('', '/'), 'BASE_URL_INVALID')
        try:
            wire_url = httpx2.URL(base_url)
            # Use the client's normalized IDNA host and explicit effective port.
            # A spelling change must not evade durable unknown-write reservations.
            self.recovery_origin = (wire_url.scheme.lower(), wire_url.host.lower(),
                                    wire_url.port or (443 if wire_url.scheme == 'https' else 80))
        except Exception:
            raise BackendFailure('BASE_URL_INVALID') from None
        check(isinstance(read_token, str) and isinstance(agent_token, str) and
              re.fullmatch(r'[!-~]+', read_token) and re.fullmatch(r'[!-~]+', agent_token) and
              read_token != agent_token, 'ROLE_TOKENS_INVALID')
        check(type(timeout) in (int, float) and math.isfinite(timeout) and 0 < timeout <= 60, 'TIMEOUT_INVALID')
        self.projects = frozenset(project_ids)
        check(bool(self.projects), 'PROJECT_SCOPE_REQUIRED')
        if mode == 'http':
            check(self.projects <= activation.project_ids, 'HTTP_PROJECT_NOT_APPROVED')
        for pid in self.projects:
            identifier(pid)
        self.api = json.loads(CONTRACT_PATH.read_text(encoding='utf-8'))
        self.operations = {op['operationId']: (method.upper(), path, op)
            for path, methods in self.api['paths'].items() for method, op in methods.items()
            if isinstance(op, dict) and op.get('operationId') in HTTP_READ | WRITE}
        self._tokens = {'reader': read_token, 'agent': agent_token}
        self.mode, self.activation, self.recovery_ledger = mode, activation, recovery_ledger
        self.transport_label = 'mock_http' if mode == 'mock' else (
            'in_process_http' if isinstance(transport, (httpx2.MockTransport, httpx2.ASGITransport)) else 'http')
        if mode == 'http' and transport is None:
            transport = httpx2.AsyncHTTPTransport(retries=0, trust_env=False)
        self.client = httpx2.AsyncClient(base_url=base_url, transport=transport, timeout=timeout,
                                       trust_env=False, follow_redirects=False)
        self.timeout = timeout
        self.cache, self.events = {}, []
        self.documents, self.targets = {}, {}
        self.lock = asyncio.Lock()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.client.aclose()

    def validate(self, value, schema, code):
        try:
            Draft202012Validator({**self.api, **schema}, format_checker=FormatChecker()).validate(value)
        except Exception:
            raise BackendFailure(code) from None

    async def call(self, operation, *, project_id, resource_id=None, body=None, key=None,
                   expected_revision=None, document_version=None, content_hash=None,
                   expected_target_version=None, plan_version=None, params=None):
        check(operation in (HTTP_READ if self.mode == 'http' else READ) | WRITE, 'TOOL_NOT_ALLOWED')
        self._check_scope(operation)
        check(project_id in self.projects, 'PROJECT_FORBIDDEN')
        method, path, spec = self.operations[operation]
        write = operation in WRITE
        params = deepcopy(params) if params is not None else {}
        check(type(params) is dict, 'QUERY_CONTRACT_INVALID')
        if operation == 'B21':
            check(params.get('project_id', project_id) == project_id, 'PROJECT_MISMATCH')
            params['project_id'] = project_id  # Never read all projects by default.
        query = {p['name']: p for p in spec.get('parameters', []) if p['in'] == 'query'}
        self.validate(params, {'type': 'object', 'properties': {k:v['schema'] for k,v in query.items()},
            'required': [k for k,v in query.items() if v.get('required')], 'additionalProperties': False}, 'QUERY_CONTRACT_INVALID')
        if '{id}' in path:
            try:
                identifier(resource_id)
            except Exception:
                raise BackendFailure('RESOURCE_ID_INVALID') from None
            if '/projects/{id}' in path:
                check(resource_id == project_id, 'PROJECT_MISMATCH')
            path = path.replace('{id}', resource_id)
        if write:
            try:
                identifier(key, maximum=128)
            except Exception:
                raise BackendFailure('IDEMPOTENCY_KEY_REQUIRED') from None
            self.validate(body, spec['requestBody']['content']['application/json']['schema'], 'REQUEST_CONTRACT_INVALID')
            if 'project_id' in body:
                check(body['project_id'] == project_id, 'PROJECT_MISMATCH')
        else:
            check(body is None, 'READ_BODY_FORBIDDEN')
        if expected_revision is not None:
            check(type(expected_revision) is int and expected_revision > 0, 'REVISION_INVALID')
            if body is not None and ('expected_revision' in body or 'expected_project_revision' in body):
                revision = body.get('expected_revision', body.get('expected_project_revision'))
                check(revision == expected_revision, 'STALE_REVISION')
        if expected_target_version is not None:
            check(type(expected_target_version) is int and expected_target_version > 0, 'TARGET_VERSION_INVALID')
            if body is not None:
                check(body.get('expected_target_version') == expected_target_version, 'TARGET_VERSION_MISMATCH')
        if document_version is not None:
            try:
                identifier(document_version)
            except Exception:
                raise BackendFailure('DOCUMENT_VERSION_INVALID') from None
            if operation in ('B09', 'B15', 'B17', 'B18'):
                check(document_version == resource_id, 'DOCUMENT_VERSION_MISMATCH')
        if plan_version is not None:
            check(operation == 'candidateProductionPlanDetail' and plan_version == resource_id, 'PLAN_VERSION_MISMATCH')
        if content_hash is not None:
            check(isinstance(content_hash, str) and re.fullmatch('[0-9a-f]{64}', content_hash), 'HASH_INVALID')
            if body is not None and 'content_hash' in body:
                check(body['content_hash'] == content_hash, 'CONTENT_HASH_MISMATCH')
        digest = canonical_hash({'body': body, 'params': params, 'revision': expected_revision,
                                 'document': document_version, 'hash': content_hash,
                                 'target_version': expected_target_version, 'plan_version': plan_version})
        cache_key = (operation, project_id, resource_id, key)
        async with self.lock:
            if write and cache_key in self.cache:
                saved_digest, saved = self.cache[cache_key]
                check(saved_digest == digest, 'IDEMPOTENCY_CONFLICT')
                if isinstance(saved, BackendFailure):
                    raise saved
                return deepcopy(saved)
            # A new process has no bindings: re-read B17/B09 (or use a newly
            # validated creation receipt) before operating on a stored document.
            if operation in ('B15', 'B18'):
                binding = self.documents.get(resource_id)
                check(binding is not None, 'DOCUMENT_BINDING_REQUIRED')
                check(binding['project_id'] == project_id, 'PROJECT_MISMATCH')
                if operation == 'B15':
                    check(binding['target_type'] == 'ESTIMATE', 'DOCUMENT_TYPE_MISMATCH')
                    target_key = (project_id, binding['target_type'], binding['target_id'])
                    check(self.targets[target_key]['document_version_id'] == resource_id, 'STALE_DOCUMENT_VERSION')
                if document_version is not None:
                    check(binding['document_version_id'] == document_version, 'DOCUMENT_VERSION_MISMATCH')
                check(binding['target_version'] == body['expected_target_version'], 'TARGET_VERSION_MISMATCH')
                if content_hash is not None:
                    check(binding['content_hash'] == content_hash, 'CONTENT_HASH_MISMATCH')
                if operation == 'B18':
                    check(binding['content_hash'] == body['content_hash'], 'CONTENT_HASH_MISMATCH')
            # B14/B15 have no revision field in the approved HTTP request.
            # Verify the current read snapshot instead of inventing a wire field.
            if expected_revision is not None and operation != 'B04' and not any(k in (body or {}) for k in ('expected_revision', 'expected_project_revision')):
                read_method, read_path, read_spec = self.operations['B04']
                self._check_scope('B04')
                current = await self._send('B04', read_method, read_path.replace('{id}', project_id), read_spec, None, None, False, {})
                check(current['data']['project_id'] == project_id, 'RESPONSE_PROJECT_MISMATCH')
                check(current['data']['revision'] == expected_revision, 'STALE_REVISION')
            if write:
                if self.mode == 'http':
                    check(self.recovery_ledger is not None, 'RECOVERY_LEDGER_REQUIRED')
                    try:
                        reserved = self.recovery_ledger.reserve(
                            (self.recovery_origin, *cache_key), digest)
                    except Exception:
                        raise BackendFailure('RECOVERY_LEDGER_ERROR') from None
                    if reserved is not True:
                        raise BackendFailure('RECOVERY_RECONCILIATION_REQUIRED', state='OUTCOME_UNKNOWN')
                self.cache[cache_key] = (digest, BackendFailure('OUTCOME_UNKNOWN', state='OUTCOME_UNKNOWN'))
            try:
                result = await self._send(operation, method, path, spec, body, key, write, params)
                data = result['data']
                if isinstance(data, dict):
                    if 'project_id' in data:
                        check(data['project_id'] == project_id, 'RESPONSE_PROJECT_MISMATCH')
                    for item in data.get('items', []):
                        if isinstance(item, dict) and 'project_id' in item:
                            check(item['project_id'] == project_id, 'RESPONSE_PROJECT_MISMATCH')
                    if not write and expected_revision is not None and 'revision' in data:
                        check(data.get('revision') == expected_revision, 'STALE_REVISION')
                    if document_version is not None and operation not in ('B15', 'B18'):
                        check(data.get('document_version_id') == document_version, 'DOCUMENT_VERSION_MISMATCH')
                    if operation in ('B09', 'B17'):
                        check(data.get('document_version_id') == resource_id, 'RESPONSE_DOCUMENT_MISMATCH')
                    if plan_version is not None:
                        check(data.get('plan_version_id') == plan_version, 'PLAN_VERSION_MISMATCH')
                    if operation == 'candidateProductionPlanDetail':
                        check(data.get('plan_version_id') == resource_id, 'RESPONSE_PLAN_VERSION_MISMATCH')
                    if content_hash is not None and operation not in ('B15', 'B18'):
                        check(data.get('content_hash') == content_hash, 'CONTENT_HASH_MISMATCH')
                    if operation == 'B15':
                        check(data.get('target_id') == binding['target_id'] and
                              data.get('target_version') == body['expected_target_version'] + 1,
                              'RESPONSE_TARGET_VERSION_MISMATCH')
                    if not write and expected_target_version is not None:
                        check(data.get('target_version') == expected_target_version, 'TARGET_VERSION_MISMATCH')
                    if all(k in data for k in ('document_version_id', 'target_type', 'target_id', 'target_version', 'content_hash')):
                        binding = {k: data[k] for k in ('document_version_id', 'target_type', 'target_id', 'target_version', 'content_hash')}
                        binding['project_id'] = project_id
                        previous = self.documents.get(binding['document_version_id'])
                        check(previous is None or previous == binding, 'RESPONSE_DOCUMENT_BINDING_CHANGED')
                        self.documents[binding['document_version_id']] = binding
                        target_key = (project_id, binding['target_type'], binding['target_id'])
                        latest = self.targets.get(target_key)
                        if latest is None or binding['target_version'] >= latest['target_version']:
                            self.targets[target_key] = binding
                if write:
                    self.cache[cache_key] = (digest, deepcopy(result))
                return result
            except asyncio.CancelledError:
                # The pending cache entry remains uncertain, never automatically retried.
                raise
            except BackendFailure as exc:
                if write:
                    if exc.code.startswith('RESPONSE_') or exc.code in ('CONTENT_HASH_MISMATCH', 'DOCUMENT_VERSION_MISMATCH'):
                        exc.state = 'OUTCOME_UNKNOWN'
                    self.cache[cache_key] = (digest, exc)
                raise
            except Exception:
                exc = BackendFailure('TRANSPORT_INTERNAL_ERROR', state='OUTCOME_UNKNOWN' if write else 'BLOCKED')
                if write:
                    self.cache[cache_key] = (digest, exc)
                raise exc from None

    def _check_scope(self, operation):
        if self.mode == 'http':
            scope = self.activation.write_operations if operation in WRITE else self.activation.read_operations
            check(operation in scope, 'HTTP_OPERATION_NOT_APPROVED')

    async def _send(self, operation, method, path, spec, body, key, write, params):
        headers = {'Authorization': 'Bearer ' + self._tokens['agent' if write else 'reader']}
        if write:
            headers['Idempotency-Key'] = key
        for attempt in range(1 if write else 2):
            self.events.append({'operation': operation, 'method': method, 'transport': self.transport_label, 'attempt': attempt + 1})
            try:
                async with asyncio.timeout(self.timeout):
                    response = await self.client.request(method, path, json=body, params={k:v for k,v in params.items() if v is not None}, headers=headers)
            except (httpx2.TransportError, TimeoutError):
                if not write and attempt == 0:
                    continue
                raise BackendFailure('TRANSPORT_TIMEOUT_OR_ERROR', state='OUTCOME_UNKNOWN' if write else 'BLOCKED') from None
            status = response.status_code
            self.events[-1]['http_status'] = status
            if not write and status in (502, 503, 504) and attempt == 0:
                continue
            try:
                check(len(response.content) <= 1024 * 1024, 'RESPONSE_TOO_LARGE')
                value = response.json()
                schema = spec['responses'][str(status)]['content']['application/json']['schema']
            except Exception:
                raise BackendFailure('RESPONSE_CONTRACT_INVALID', http_status=status,
                    state='OUTCOME_UNKNOWN' if write else 'BLOCKED') from None
            self.validate(value, schema, 'RESPONSE_CONTRACT_INVALID')
            if status >= 400:
                code = value['error']['code']
                safe_code = code if re.fullmatch('[A-Z][A-Z0-9_]{0,63}', code) else 'BACKEND_BUSINESS_ERROR'
                raise BackendFailure(safe_code, http_status=status,
                    state='OUTCOME_UNKNOWN' if write and status >= 500 and status != 501 else 'BLOCKED')
            check(200 <= status < 300 and 'data' in value, 'RESPONSE_CONTRACT_INVALID')
            return value
