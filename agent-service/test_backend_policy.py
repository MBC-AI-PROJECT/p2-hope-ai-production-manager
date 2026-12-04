"""Capability injected by a trusted LOCAL test host, never deserialized from a request.

The verifier must independently inspect the server process and its actual DB
connection. A health response or user-supplied database label is insufficient.
This is an application guard, not a sandbox against arbitrary Python code.
"""
from copy import deepcopy

BACKEND_HEAD = '6e2a09206e52d644e94633bf7590661cc103851e'
TEST_ORIGIN = 'http://127.0.0.1:8000'


class TestBackendPolicyError(ValueError):
    def __init__(self):
        super().__init__('TEST_BACKEND_NOT_VERIFIED')


class TestBackendPolicy:
    def __init__(self, *, opt_in, verifier, project_ids):
        if opt_in is not True or not callable(verifier) or set(project_ids) != {'PRJ-001'}:
            raise TestBackendPolicyError()
        self._verifier = verifier
        self._identity = self._read()

    def _read(self):
        try:
            value = self._verifier()
            expected = dict(base_url=TEST_ORIGIN, database='p2_production_manager_test',
                database_user='p2_backend', schema='public', app_mode='demo',
                principal_id='DEMO-AGENT', principal_active=True, principal_kind='agent',
                principal_role='agent', backend_head=BACKEND_HEAD,
                database_connection_verified=True, launcher_environment_verified=True)
            if not isinstance(value, dict) or any(type(value.get(k)) is not type(v) or value[k] != v
                                                  for k, v in expected.items()):
                raise TestBackendPolicyError()
            if type(value.get('server_pid')) is not int or value['server_pid'] <= 0:
                raise TestBackendPolicyError()
            for field in ('server_started', 'server_path', 'worktree'):
                if not isinstance(value.get(field), str) or not value[field].strip():
                    raise TestBackendPolicyError()
            return deepcopy(value)
        except Exception:
            raise TestBackendPolicyError() from None

    def check(self, base_url, principal_id, project_ids):
        if (base_url != TEST_ORIGIN or principal_id != 'DEMO-AGENT' or
                frozenset(project_ids) != frozenset({'PRJ-001'}) or self._read() != self._identity):
            raise TestBackendPolicyError()
