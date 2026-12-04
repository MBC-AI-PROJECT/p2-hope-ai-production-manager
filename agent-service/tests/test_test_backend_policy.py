"""Local host policy tests; synthetic verifier responses, no real DB claims."""
import unittest
from test_backend_policy import TestBackendPolicy, TestBackendPolicyError


def identity():
    return dict(base_url='http://127.0.0.1:8000', database='p2_production_manager_test',
        database_user='p2_backend', schema='public', app_mode='demo', principal_id='DEMO-AGENT',
        principal_active=True, principal_role='agent', principal_kind='agent',
        backend_head='6e2a09206e52d644e94633bf7590661cc103851e',
        server_pid=1234, server_started='fixed-start', server_path='verified/backend/python.exe',
        worktree='verified/backend', database_connection_verified=True,
        launcher_environment_verified=True)


class TestPolicyTests(unittest.TestCase):
    def policy(self, snapshot=None, opt_in=True):
        value = identity() if snapshot is None else snapshot
        return TestBackendPolicy(opt_in=opt_in, verifier=lambda: dict(value), project_ids={'PRJ-001'})

    def test_explicit_opt_in_required(self):
        for value in (False, None, 'demo', 1):
            with self.subTest(value=value), self.assertRaises(TestBackendPolicyError):
                self.policy(opt_in=value)

    def test_wrong_or_unknown_identity_blocked(self):
        for field in identity():
            wrong = identity()
            wrong[field] = None
            with self.subTest(field=field), self.assertRaises(TestBackendPolicyError):
                self.policy(wrong)

    def test_rechecks_server_identity_and_scope(self):
        current = identity()
        policy = self.policy(current)
        policy.check('http://127.0.0.1:8000', 'DEMO-AGENT', {'PRJ-001'})
        current['server_pid'] += 1
        with self.assertRaises(TestBackendPolicyError):
            policy.check('http://127.0.0.1:8000', 'DEMO-AGENT', {'PRJ-001'})

    def test_wrong_origin_principal_or_project_blocked(self):
        policy = self.policy()
        for url, actor, projects in [('http://localhost:8000','DEMO-AGENT',{'PRJ-001'}),
                ('http://127.0.0.1:8000','operator',{'PRJ-001'}),
                ('http://127.0.0.1:8000','DEMO-AGENT',{'PRJ-002'})]:
            with self.subTest(url=url, actor=actor, projects=projects), self.assertRaises(TestBackendPolicyError):
                policy.check(url, actor, projects)

    def test_verifier_failure_is_sanitized(self):
        def unavailable():
            raise RuntimeError('PRIVATE_TOKEN_MARKER')
        with self.assertRaises(TestBackendPolicyError) as caught:
            TestBackendPolicy(opt_in=True, verifier=unavailable, project_ids={'PRJ-001'})
        self.assertNotIn('PRIVATE', str(caught.exception))
