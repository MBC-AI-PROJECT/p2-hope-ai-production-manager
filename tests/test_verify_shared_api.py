"""Offline checks of the smoke-test helper itself; no real HTTP requests."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('verify_shared_api', Path(__file__).resolve().parents[1] / 'scripts' / 'verify_shared_api.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


class SmokeHelperTests(unittest.TestCase):
    def test_success(self):
        self.assertTrue(api.valid_response(200, {'data': {'status': 'ok'}, 'meta': {'request_id': 'r'}}, 200, lambda d: d['status'] == 'ok'))

    def test_error_envelope(self):
        self.assertTrue(api.valid_response(403, {'error': {'code': 'FORBIDDEN'}, 'request_id': 'r'}, 403, lambda d: False))

    def test_wrong_status(self):
        self.assertFalse(api.valid_response(500, {}, 200, lambda d: True))

    def test_missing_meta(self):
        self.assertFalse(api.valid_response(200, {'data': {}}, 200, lambda d: True))

    def test_loopback_gate(self):
        with self.assertRaises(ValueError):
            api.fetch(443, '/api/v1/health')
        with self.assertRaises(ValueError):
            api.fetch(8000, 'https://example.com')

    def test_batch(self):
        body = dict(batch_id=api.BATCH, attempted_count=318, success_count=213, failed_count=91, excluded_count=14, metrics=[dict(value=n, denominator=213) for n in (20, 44, 38, 111)])
        self.assertTrue(api.batch_values(body))
        body['metrics'][0]['value'] = 21
        self.assertFalse(api.batch_values(body))


if __name__ == '__main__':
    unittest.main()
