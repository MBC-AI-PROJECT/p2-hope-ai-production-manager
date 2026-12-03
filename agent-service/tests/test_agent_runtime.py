"""Local runtime policies reused by communication and future producer workflows."""
import unittest

from agent_runtime import MemoryRunStore, Principal, ServiceError, canonical_hash


class RuntimeTests(unittest.TestCase):
    def test_project_and_permission_are_both_required(self):
        principal = Principal('operator-1', frozenset({'PRJ-001'}), frozenset({'read'}))
        principal.require('PRJ-001', 'read')
        for project, permission in [('PRJ-OTHER', 'read'), ('PRJ-001', 'write')]:
            with self.assertRaises(ServiceError) as error:
                principal.require(project, permission)
            self.assertEqual((error.exception.code, error.exception.http_status), ('FORBIDDEN', 403))

    def test_run_snapshots_do_not_alias_mutable_callers(self):
        store = MemoryRunStore()
        original = {'run_id': 'run-1', 'snapshot': {'status': 'queued'}}
        store.create(original)
        original['snapshot']['status'] = 'succeeded'
        received = store.get('run-1')
        received['snapshot']['status'] = 'failed'
        self.assertEqual(store.get('run-1')['snapshot']['status'], 'queued')

    def test_store_capacity_and_unknown_run_are_explicit(self):
        store = MemoryRunStore(max_runs=1)
        store.create({'run_id': 'run-1'})
        with self.assertRaises(ServiceError) as error:
            store.create({'run_id': 'run-2'})
        self.assertEqual(error.exception.code, 'RUN_CAPACITY_EXCEEDED')
        with self.assertRaises(ServiceError) as error:
            store.get('missing')
        self.assertEqual(error.exception.http_status, 404)

    def test_idempotency_reuses_response_but_rejects_different_body(self):
        store = MemoryRunStore()
        store.remember('owner', 'G01', 'key-1', {'a': 1, 'b': 2}, {'run_id': 'run-1'})
        self.assertEqual(store.lookup('owner', 'G01', 'key-1', {'b': 2, 'a': 1}), {'run_id': 'run-1'})
        with self.assertRaises(ServiceError) as error:
            store.lookup('owner', 'G01', 'key-1', {'a': 2, 'b': 2})
        self.assertEqual(error.exception.code, 'IDEMPOTENCY_CONFLICT')
        self.assertIsNone(store.lookup('other', 'G01', 'key-1', {'a': 2}))
        self.assertIsNone(store.lookup('owner', 'G03', 'key-1', {'a': 2}))

    def test_canonical_hash_rejects_nonfinite_payload(self):
        with self.assertRaises(ServiceError):
            canonical_hash({'budget': float('nan')})


if __name__ == '__main__':
    unittest.main()
