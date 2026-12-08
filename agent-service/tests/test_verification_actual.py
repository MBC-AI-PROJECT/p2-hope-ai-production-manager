"""Focused local replay of recorded actual inputs; no backend/network calls."""
import copy
import json
from pathlib import Path
import unittest

from integration.verification_actual import verify_actual_estimate


class ActualVerificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[2] / 'docs/multi-agent-integration/evidence/v30-verification/actual-verification-input.json'
        cls.actual = json.loads(path.read_text(encoding='utf-8-sig'))

    def test_actual_recorded_estimate_requires_human_approval(self):
        result = verify_actual_estimate(**self.actual)
        self.assertEqual(result['diagnostic_status'], 'PASS', result)
        self.assertEqual(result['total_krw'], 4912600)
        self.assertEqual(result['state'], 'HUMAN_APPROVAL_REQUIRED')
        self.assertFalse(result['execution_enabled'])
        self.assertFalse(result['human_approved'])
        self.assertFalse(result['latest_validation_proven'])

    def test_mismatches_fail_closed(self):
        changes = [
            (('estimate', 'target_id'), 'WRONG'),
            (('estimate', 'target_version'), 2),
            (('estimate', 'content_hash'), '0' * 64),
            (('plan_detail', 'content_hash'), '0' * 64),
            (('plan_detail', 'review', 'review_id'), 'WRONG'),
            (('plan_detail', 'producer_result', 'can_submit_estimate'), True),
            (('plan_detail', 'producer_result', 'options', 0, 'contingency'), 'required'),
            (('estimate', 'total_krw'), 4912601),
            (('estimate', 'items', 0, 'amount_krw'), 1),
            (('rates', 0, 'unit_price_krw'), 1),
            (('validation_receipt', 'response', 'data', 'result'), 'failed'),
            (('validation_receipt', 'response', 'data', 'errors'), [{'code': 'BAD'}]),
            (('validation_receipt', 'response', 'data', 'validation_id'), 'WRONG'),
            (('validation_receipt', 'request', 'body', 'content_hash'), '0' * 64),
            (('validation_receipt', 'http_status'), 503),
            (('policy_evidence',), []),
            (('policy_evidence', 0, 'text'), 'altered'),
        ]
        for path, value in changes:
            with self.subTest(path=path):
                args = copy.deepcopy(self.actual)
                dest = args
                for key in path[:-1]:
                    dest = dest[key]
                dest[path[-1]] = value
                result = verify_actual_estimate(**args)
                self.assertEqual(result['diagnostic_status'], 'FAIL', result)
                self.assertFalse(result['execution_enabled'])

    def test_missing_validation_fields_fail_closed(self):
        for field in ('validation_id', 'errors'):
            with self.subTest(field=field):
                args = copy.deepcopy(self.actual)
                del args['validation_receipt']['response']['data'][field]
                self.assertEqual(verify_actual_estimate(**args)['diagnostic_status'], 'FAIL')


if __name__ == '__main__':
    unittest.main()
