"""Regressions for defects reproduced during the pre-commit offline review."""
from copy import deepcopy
import socket
import unittest
from unittest.mock import patch

from test_estimator import fixture
from estimator.demo import run_demo
from estimator.mock_backend import MockBackend, MOCK_TOKEN
from estimator.workflow import Estimator


class PreCommitQATests(unittest.TestCase):
    def setUp(self):
        guard = patch.object(socket.socket, 'connect', side_effect=AssertionError('NETWORK FORBIDDEN'))
        guard.start()
        self.addCleanup(guard.stop)

    def test_changed_reason_cannot_reuse_fixture_content_hash(self):
        backend = MockBackend()
        context = fixture('revised')
        context['change_reason'] = 'Different synthetic revision reason'
        result = Estimator(backend).run(context, idempotency_key='qa-reason')
        self.assertEqual('REVIEW_REQUIRED', result['status'])
        self.assertEqual('VALIDATION_FAILED', result['reason_code'])
        self.assertEqual(1, backend.count('B15'))
        self.assertEqual([], backend.created)

    def test_positive_amount_corruption_is_rejected_without_calculation(self):
        for field in ['subtotal_krw', 'fee_krw', 'taxable_krw', 'tax_krw', 'total_krw']:
            with self.subTest(field=field):
                backend = MockBackend()
                backend.response_override = deepcopy(backend.examples['B14']['response'])
                backend.response_override['data'][field] = 1
                result = Estimator(backend).run(fixture(), idempotency_key='qa-amount')
                self.assertEqual('REVIEW_REQUIRED', result['status'])
                self.assertEqual('BACKEND_RESPONSE_INVALID', result['reason_code'])
                self.assertIsNone(result['response'])
                self.assertEqual(1, backend.count('B14'))

    def test_demo_does_not_pass_unrelated_stop_reasons(self):
        original = Estimator.run

        def wrong_reason(agent, context, **kwargs):
            result = original(agent, context, **kwargs)
            if result['status'] == 'REVIEW_REQUIRED':
                result['reason_code'] = 'UNRELATED_ERROR'
            return result

        with patch.object(Estimator, 'run', wrong_reason):
            report = run_demo()
        self.assertEqual('FAIL', report['verdict'])
        self.assertEqual(['FAIL'] * 3, [row['verdict'] for row in report['scenarios'][3:]])

    def test_demo_does_not_pass_wrong_success_amount(self):
        original = Estimator.run

        def wrong_amount(agent, context, **kwargs):
            result = original(agent, context, **kwargs)
            if result['response'] is not None:
                result['response']['data']['total_krw'] = 1
            return result

        with patch.object(Estimator, 'run', wrong_amount):
            report = run_demo()
        self.assertEqual('FAIL', report['verdict'])
        self.assertEqual('FAIL', report['scenarios'][0]['verdict'])
        self.assertEqual('FAIL', report['scenarios'][2]['verdict'])

    def test_unpaired_unicode_is_structured_invalid_input(self):
        context = fixture()
        context['email_snapshot'][0]['body'] = '\ud800'
        backend = MockBackend()
        result = Estimator(backend).run(context, idempotency_key='qa-unicode')
        self.assertEqual('REVIEW_REQUIRED', result['status'])
        self.assertEqual('INVALID_INPUT', result['reason_code'])
        self.assertEqual([], backend.calls)
        self.assertEqual([], backend.created)

    def test_unmatched_valid_request_is_not_fixed_success(self):
        backend = MockBackend()
        body = deepcopy(backend.examples['B14']['request'])
        body['items'][0]['quantity'] = 3
        status, response = backend.write('B14', 'PRJ-003', body,
                                         token=MOCK_TOKEN, idempotency_key='qa-unmatched')
        self.assertEqual(422, status)
        self.assertEqual('VALIDATION_FAILED', response['error']['code'])
        self.assertEqual([], backend.created)


if __name__ == '__main__':
    unittest.main()
