"""Small in-memory runtime primitives. No database, credentials, or model calls."""
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import re

from communication_agent import AgentError


class ServiceError(AgentError):
    def __init__(self, code, http_status=400):
        super().__init__(code, 'Agent service stopped: ' + code)
        self.http_status = http_status


def identifier(value, *, maximum=200):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,' + str(maximum - 1) + '}', value):
        raise ServiceError('INVALID_INPUT', 422)
    return value


def canonical_hash(payload):
    try:
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, allow_nan=False,
                             separators=(',', ':')).encode('utf-8')
    except (TypeError, ValueError, UnicodeError):
        raise ServiceError('INVALID_INPUT', 422) from None
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class Principal:
    principal_id: str
    project_ids: frozenset
    permissions: frozenset

    def __post_init__(self):
        identifier(self.principal_id)
        object.__setattr__(self, 'project_ids', frozenset(self.project_ids))
        object.__setattr__(self, 'permissions', frozenset(self.permissions))
        for project in self.project_ids:
            identifier(project)

    def require(self, project_id, permission):
        if project_id not in self.project_ids or permission not in self.permissions:
            raise ServiceError('FORBIDDEN', 403)


class MemoryRunStore:
    """Process-local checkpoints; not durable Backend run persistence.

    The owning service serializes mutations with an asyncio lock. Deep copies
    prevent FE/API callers from mutating stored execution state.
    """
    def __init__(self, max_runs=100):
        if type(max_runs) is not int or not 1 <= max_runs <= 10000:
            raise ValueError('Invalid run capacity')
        self.max_runs = max_runs
        self._runs = {}
        self._operations = {}

    def create(self, record):
        run_id = identifier(record['run_id'])
        if run_id in self._runs:
            raise ServiceError('RUN_ALREADY_EXISTS', 409)
        if len(self._runs) >= self.max_runs:
            raise ServiceError('RUN_CAPACITY_EXCEEDED', 503)
        self._runs[run_id] = deepcopy(record)

    def get(self, run_id):
        identifier(run_id)
        if run_id not in self._runs:
            raise ServiceError('NOT_FOUND', 404)
        return deepcopy(self._runs[run_id])

    def put(self, record):
        run_id = identifier(record['run_id'])
        if run_id not in self._runs:
            raise ServiceError('NOT_FOUND', 404)
        self._runs[run_id] = deepcopy(record)

    def lookup(self, principal_id, operation, key, payload):
        identifier(key, maximum=128)
        saved = self._operations.get((principal_id, operation, key))
        if saved is None:
            return None
        if saved[0] != canonical_hash(payload):
            raise ServiceError('IDEMPOTENCY_CONFLICT', 409)
        return deepcopy(saved[1])

    def remember(self, principal_id, operation, key, payload, response):
        self.lookup(principal_id, operation, key, payload)
        self._operations[(principal_id, operation, key)] = (canonical_hash(payload), deepcopy(response))
