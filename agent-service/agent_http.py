"""Local G01/G02/G03 ASGI boundary for the REVIEW_REQUIRED FE proposal.

No environment loading, network construction or background worker starts here.
The application owner injects authentication and explicitly executes queued runs.
"""
import asyncio
from hashlib import sha256
import hmac
import json
import re
from urllib.parse import urlsplit
from uuid import uuid4

from communication_agent import AgentError, unique_object


_IDENTIFIER = r'[A-Za-z0-9][A-Za-z0-9_.:-]*'
_TOKEN = re.compile(r'[A-Za-z0-9._~+/-]+=*', re.ASCII)
_RUN = re.compile(r'/agent/v1/runs/(' + _IDENTIFIER + r')(/retry)?', re.ASCII)
_PUBLIC_CODES = frozenset({
    'UNAUTHENTICATED', 'FORBIDDEN', 'PROJECT_FORBIDDEN', 'INVALID_INPUT', 'NOT_FOUND',
    'INVALID_TRANSITION', 'STALE_VERSION', 'IDEMPOTENCY_CONFLICT', 'DUPLICATE_RESOURCE',
    'RETRY_NOT_ALLOWED', 'RETRY_CONFLICT', 'RETRY_NOT_SUPPORTED', 'RUN_NOT_FOUND',
    'RUN_ALREADY_EXISTS', 'RUN_CAPACITY_EXCEEDED',
    'MODE_NOT_SUPPORTED', 'PRINCIPAL_CHANGED', 'RETRY_STAGE_MISMATCH',
    'RETRY_ALREADY_CREATED', 'RUN_NOT_QUEUED', 'BACKEND_TRANSPORT_ERROR',
    'BACKEND_RESPONSE_INVALID', 'BACKEND_HTTP_ERROR',
    'CAPACITY_EXCEEDED', 'SERVICE_UNAVAILABLE', 'REVIEW_REQUIRED', 'WORKFLOW_REVIEW_REQUIRED',
    'VALIDATION_ERROR', 'VALIDATION_FAILED', 'LIVE_NOT_APPROVED', 'INTERNAL_ERROR',
    'METHOD_NOT_ALLOWED', 'UNSUPPORTED_MEDIA_TYPE', 'PAYLOAD_TOO_LARGE', 'REQUEST_TIMEOUT',
})
_REQUEST_HEADERS = frozenset({'authorization', 'content-type', 'idempotency-key'})


class _BoundaryError(AgentError):
    def __init__(self, code, http_status):
        super().__init__(code, 'Agent request rejected.')
        self.http_status = http_status


class _Disconnected(Exception):
    pass


class TokenAuthenticator:
    """Bootstrap-injected token digests; no role or principal claims from HTTP headers."""

    def __init__(self, mapping):
        self._principals = {}
        for token, principal in mapping.items():
            if not isinstance(token, str) or not 1 <= len(token) <= 4096 or not _TOKEN.fullmatch(token):
                raise ValueError('Invalid authentication configuration')
            if principal is None:
                raise ValueError('Invalid authentication configuration')
            self._principals[sha256(token.encode('ascii')).digest()] = principal

    def __repr__(self):
        return f'TokenAuthenticator(entries={len(self._principals)})'

    def authenticate(self, authorization):
        if not isinstance(authorization, str):
            raise _BoundaryError('UNAUTHENTICATED', 401)
        parts = authorization.split(' ')
        if len(parts) != 2 or parts[0].lower() != 'bearer' or not 1 <= len(parts[1]) <= 4096 or not _TOKEN.fullmatch(parts[1]):
            raise _BoundaryError('UNAUTHENTICATED', 401)
        digest = sha256(parts[1].encode('ascii')).digest()
        principal = None
        for expected, candidate in self._principals.items():
            if hmac.compare_digest(digest, expected):
                principal = candidate
        if principal is None:
            raise _BoundaryError('UNAUTHENTICATED', 401)
        return principal


class AgentASGIApp:
    def __init__(self, service, authenticator, allowed_origins=(), max_body_bytes=65536):
        if type(max_body_bytes) is not int or not 0 < max_body_bytes <= 1048576:
            raise ValueError('Invalid body limit')
        origins = set()
        for origin in allowed_origins:
            if not isinstance(origin, str) or not origin.isascii() or any(c.isspace() for c in origin):
                raise ValueError('Invalid allowed origin')
            try:
                parsed = urlsplit(origin)
                port = parsed.port
            except ValueError:
                raise ValueError('Invalid allowed origin') from None
            if (parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username is not None
                    or parsed.password is not None or parsed.path or parsed.query or parsed.fragment
                    or '*' in origin or (port is not None and not 0 < port <= 65535)):
                raise ValueError('Invalid allowed origin')
            origins.add(origin)
        self.service = service
        self.authenticator = authenticator
        self.allowed_origins = frozenset(origins)
        self.max_body_bytes = max_body_bytes

    @staticmethod
    def _headers(scope):
        headers = {}
        raw = scope.get('headers', [])
        if len(raw) > 100:
            raise _BoundaryError('INVALID_INPUT', 400)
        for name, value in raw:
            try:
                key, text = name.decode('ascii').lower(), value.decode('ascii')
            except (AttributeError, UnicodeError):
                raise _BoundaryError('INVALID_INPUT', 400) from None
            if not key or len(text) > 8192 or any(ord(c) < 32 or ord(c) == 127 for c in text):
                raise _BoundaryError('INVALID_INPUT', 400)
            headers.setdefault(key, []).append(text)
        for name in ('authorization', 'idempotency-key', 'origin', 'content-type', 'content-length',
                     'access-control-request-method', 'access-control-request-headers'):
            if len(headers.get(name, [])) > 1:
                raise _BoundaryError('INVALID_INPUT', 400)
        return {key: values[0] for key, values in headers.items()}

    @staticmethod
    def _route(path):
        if path == '/agent/v1/runs':
            return 'start', 'POST', None
        match = _RUN.fullmatch(path)
        if not match or len(match[1]) > 200:
            raise _BoundaryError('NOT_FOUND', 404)
        return ('retry', 'POST', match[1]) if match[2] else ('get', 'GET', match[1])

    async def _body(self, receive, headers):
        content_type = headers.get('content-type', '')
        parts = [part.strip().lower() for part in content_type.split(';')]
        if parts[0] != 'application/json' or any(part not in ('charset=utf-8', 'charset="utf-8"') for part in parts[1:]):
            raise _BoundaryError('UNSUPPORTED_MEDIA_TYPE', 415)
        declared = headers.get('content-length')
        if declared is not None:
            if not re.fullmatch(r'[0-9]{1,12}', declared):
                raise _BoundaryError('INVALID_INPUT', 400)
            if int(declared) > self.max_body_bytes:
                raise _BoundaryError('PAYLOAD_TOO_LARGE', 413)
        body = bytearray()
        while True:
            event = await receive()
            if event.get('type') == 'http.disconnect':
                raise _Disconnected()
            if event.get('type') != 'http.request' or not isinstance(event.get('body', b''), bytes):
                raise _BoundaryError('INVALID_INPUT', 400)
            chunk = event.get('body', b'')
            if len(body) + len(chunk) > self.max_body_bytes:
                raise _BoundaryError('PAYLOAD_TOO_LARGE', 413)
            body.extend(chunk)
            if not event.get('more_body', False):
                break
        if declared is not None and int(declared) != len(body):
            raise _BoundaryError('INVALID_INPUT', 400)
        def invalid_constant(value):
            raise ValueError('Non-standard JSON number')
        try:
            payload = json.loads(body.decode('utf-8'), object_pairs_hook=unique_object, parse_constant=invalid_constant)
        except (UnicodeError, ValueError, RecursionError):
            raise _BoundaryError('INVALID_INPUT', 400) from None
        if not isinstance(payload, dict):
            raise _BoundaryError('INVALID_INPUT', 400)
        return payload

    @staticmethod
    async def _send(send, status, result, origin=None, extra=()):
        body = b'' if status == 204 else json.dumps(result, ensure_ascii=False, allow_nan=False).encode('utf-8')
        headers = [(b'content-type', b'application/json; charset=utf-8'), (b'cache-control', b'no-store'),
                   (b'x-contract-status', b'REVIEW_REQUIRED'), (b'content-length', str(len(body)).encode('ascii'))]
        if origin:
            headers.extend([(b'access-control-allow-origin', origin.encode('ascii')), (b'vary', b'Origin'),
                            (b'access-control-expose-headers', b'X-Contract-Status')])
        headers.extend(extra)
        await send({'type': 'http.response.start', 'status': status, 'headers': headers})
        await send({'type': 'http.response.body', 'body': body})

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
        origin, method_allowed = None, None
        try:
            headers = self._headers(scope)
            supplied_origin = headers.get('origin')
            if supplied_origin is not None:
                if supplied_origin not in self.allowed_origins:
                    raise _BoundaryError('FORBIDDEN', 403)
                origin = supplied_origin
            action, method_allowed, run_id = self._route(scope.get('path', ''))
            if scope.get('query_string', b''):
                raise _BoundaryError('INVALID_INPUT', 400)
            if scope['method'] == 'OPTIONS':
                requested = {header.strip().lower() for header in headers.get('access-control-request-headers', '').split(',') if header.strip()}
                if not origin or headers.get('access-control-request-method') != method_allowed or not requested <= _REQUEST_HEADERS:
                    raise _BoundaryError('FORBIDDEN', 403)
                await self._send(send, 204, None, origin, [
                    (b'access-control-allow-methods', method_allowed.encode('ascii')),
                    (b'access-control-allow-headers', b'Authorization, Content-Type, Idempotency-Key')])
                return
            principal = self.authenticator.authenticate(headers.get('authorization'))
            if scope['method'] != method_allowed:
                raise _BoundaryError('METHOD_NOT_ALLOWED', 405)
            if action == 'get':
                result, status = await self.service.get(run_id, principal), 200
            else:
                key = headers.get('idempotency-key', '')
                if len(key) > 128 or not re.fullmatch(_IDENTIFIER, key, re.ASCII):
                    raise _BoundaryError('INVALID_INPUT', 400)
                payload = await asyncio.wait_for(self._body(receive, headers), timeout=5)
                if action == 'start':
                    result = await self.service.start(payload, principal, key)
                else:
                    result = await self.service.retry(run_id, payload, principal, key)
                status = 202
            # Serialize before sending headers; a malformed service result must fail atomically.
            json.dumps(result, ensure_ascii=False, allow_nan=False)
        except _Disconnected:
            return
        except Exception as error:
            code = getattr(error, 'code', '') if isinstance(error, AgentError) else ''
            code = code if code in _PUBLIC_CODES else 'INTERNAL_ERROR'
            status = getattr(error, 'http_status', 500) if isinstance(error, AgentError) else 500
            if isinstance(error, asyncio.TimeoutError):
                code, status = 'REQUEST_TIMEOUT', 408
            if type(status) is not int or status not in (400, 401, 403, 404, 405, 408, 409, 413, 415, 422, 429, 500, 503):
                status = 500
            if code == 'INTERNAL_ERROR':
                status = 500
            result = {'error': {'code': code, 'message': 'Agent request rejected.', 'details': {}},
                      'request_id': 'req_' + uuid4().hex}
        extra = [(b'allow', method_allowed.encode('ascii'))] if status == 405 and method_allowed else []
        if status == 401:
            extra.append((b'www-authenticate', b'Bearer'))
        await self._send(send, status, result, origin, extra)
