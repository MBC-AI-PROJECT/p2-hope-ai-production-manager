from copy import deepcopy
import unittest
from integration.extended_native import (build_synthetic_context, run_estimator,
    run_verification, validate_gate)
from integration.contracts import IntegrationError


class ExtendedNativeTests(unittest.TestCase):
    def test_estimator_native_a_b_and_verification_handoff(self):
        for option in ('A', 'B'):
            payload = build_synthetic_context(option)
            estimate = run_estimator({**payload, 'key': 'native-' + option})
            self.assertEqual(estimate['result']['status'], 'MOCK_DRAFT_READY')
            self.assertEqual(estimate['selected_option_id'], option)
            self.assertEqual([c['operation'] for c in estimate['mock_calls']], ['B13', 'B14'])
            verification = run_verification({'estimator': estimate, 'key': 'verify-' + option})
            self.assertEqual(verification['result']['diagnostic_status'], 'PASS')
            self.assertFalse(verification['result']['execution_enabled'])
            self.assertEqual(verification['result']['human_approval']['status'], 'ABSENT')
            self.assertEqual(verification['result']['call_ledger']['actual_external_calls'], 0)
            self.assertEqual(verification['input']['content_hash'], estimate['result']['response']['data']['content_hash'])

    def test_review_absent_and_wrong_hash_blocked(self):
        for fault in ('absent', 'hash'):
            payload = build_synthetic_context('A')
            if fault == 'absent':
                payload['context']['review'] = None
            else:
                payload['context']['review']['content_hash'] = '0' * 64
            with self.assertRaises(IntegrationError):
                run_estimator({**payload, 'key': fault})

    def test_revision_gate_and_option_binding(self):
        for field, value in [('project_revision', 1), ('selected_option_id', 'B')]:
            payload = build_synthetic_context('A')
            payload['gate'][field] = value
            with self.assertRaises(IntegrationError):
                validate_gate(payload['context'], payload['gate'])

    def test_evidence_and_rate_version_blocked(self):
        for fault in ('evidence', 'rate'):
            payload = build_synthetic_context('A')
            if fault == 'evidence':
                payload['context']['evidence_ids'] = ['UNTRUSTED']
            else:
                payload['context']['plan']['options'][0]['crew'][0]['rate_ref']['rate_version'] = 999
            with self.assertRaises(IntegrationError):
                run_estimator({**payload, 'key': fault})

    def test_schema_and_backend_hash_not_review_hash(self):
        payload = build_synthetic_context('A')
        self.assertNotEqual(payload['gate']['backend_content_hash'], payload['context']['review']['content_hash'])
        payload['context']['plan_version'] = '1'
        with self.assertRaises(IntegrationError):
            run_estimator({**payload, 'key': 'schema'})

    def test_verification_cannot_accept_changed_estimator_receipt(self):
        result = run_estimator({**build_synthetic_context('A'), 'key': 'receipt'})
        result['result']['response']['data']['total_krw'] += 1
        with self.assertRaises(IntegrationError):
            run_verification({'estimator': result, 'key': 'tampered'})

    def test_b29_gate_missing_blocks(self):
        payload = build_synthetic_context('A')
        payload['gate']['b29'] = None
        with self.assertRaises(IntegrationError):
            run_estimator({**payload, 'key': 'b29'})
