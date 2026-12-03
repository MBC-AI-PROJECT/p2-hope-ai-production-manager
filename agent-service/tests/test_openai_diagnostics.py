"""Safe error diagnostics with real SDK exceptions and in-memory transports only."""
import asyncio
import json
from pathlib import Path
import socket
import ssl
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import httpcore2
import httpx2
from openai import APIConnectionError, APIResponseValidationError, APIStatusError, APITimeoutError

from gemini_experiment import build_case
import openai_adapter
from openai_adapter import OpenAIAdapter, OpenAIError, create_client
from openai_experiment import run_experiment


CANARY = 'SENSITIVE_TEST_CANARY_DO_NOT_LOG'
VALID_REQUEST_ID = 'req_0123456789abcdef0123456789abcdef'


class RaisingResponses:
    def __init__(self, error):
        self.error, self.calls = error, 0

    async def create(self, **kwargs):
        self.calls += 1
        raise self.error


class OpenAIDiagnosticsTests(unittest.IsolatedAsyncioTestCase):
    def diagnostic(self, error):
        helper = getattr(openai_adapter, 'safe_error_diagnostics', None)
        self.assertTrue(callable(helper), 'safe_error_diagnostics must be implemented')
        return helper(error)

    def assert_private(self, value):
        serialized = json.dumps(value, ensure_ascii=False)
        self.assertNotIn(CANARY, serialized)
        def inspect(node):
            if isinstance(node, dict):
                if 'exception_type' in node:
                    self.assertFalse(set(node) & {'message', 'body', 'headers', 'url', 'stack', 'traceback', 'environment'})
                for item in node.values():
                    inspect(item)
            elif isinstance(node, list):
                for item in node:
                    inspect(item)
        inspect(value)

    def request(self):
        return httpx2.Request('POST', 'https://example.invalid/' + CANARY,
                             headers={'authorization': 'Bearer ' + CANARY})

    async def invoke(self, adapter):
        context, registry = build_case('A-normal')
        return await adapter.complete(context, registry.declarations, max_output_tokens=2048)

    async def sdk_error(self, status, *, code='invalid_request_error', request_id=VALID_REQUEST_ID):
        calls = []
        def handle(request):
            calls.append(request)
            return httpx2.Response(status, json={'error': {'message': CANARY, 'type': 'api_error',
                                                         'code': code, 'param': CANARY}},
                                   headers={'x-request-id': request_id, 'x-private-header': CANARY,
                                            'retry-after': '0'})
        transport = httpx2.AsyncClient(transport=httpx2.MockTransport(handle), trust_env=False)
        with patch('openai_adapter.DefaultAsyncHttpx2Client', return_value=transport):
            client = create_client('offline-placeholder-not-a-key', approved=True)
        adapter = OpenAIAdapter(client=SimpleNamespace(responses=client.responses), offline=True)
        try:
            with self.assertRaises(OpenAIError) as error:
                await self.invoke(adapter)
            self.assertEqual(error.exception.code, 'MODEL_TRANSPORT_ERROR')
            self.assertNotIn(CANARY, str(error.exception))
            self.assertEqual(len(calls), 1)
            self.assertTrue(adapter.budget.halted)
            self.assertTrue(adapter.finished)
            self.assertGreater(adapter.budget.reserved_usd, 0)
            self.assertEqual(adapter.request_metadata[0]['response_status'], 'transport_error')
            return adapter.request_metadata[0]
        finally:
            await client.close()

    async def test_http_status_errors_keep_safe_sdk_type_and_one_attempt(self):
        cases = [(400, 'BadRequestError', 'invalid_request_error'),
                 (401, 'AuthenticationError', 'invalid_api_key'),
                 (403, 'PermissionDeniedError', None),
                 (404, 'NotFoundError', 'model_not_found'),
                 (429, 'RateLimitError', 'rate_limit_exceeded'),
                 (500, 'InternalServerError', 'server_error')]
        for status, name, code in cases:
            with self.subTest(status=status):
                metadata = await self.sdk_error(status, code=code)
                diagnostic = metadata['error_diagnostics']
                self.assertEqual(diagnostic['exception_type'], name)
                self.assertEqual(diagnostic['category'], 'http_status_error')
                self.assertEqual(diagnostic['http_status'], status)
                self.assertEqual(diagnostic['error_code'], code)
                self.assertEqual(diagnostic['request_id'], VALID_REQUEST_ID)
                self.assertEqual(metadata['request_id'], VALID_REQUEST_ID)
                self.assert_private(metadata)

    async def test_malicious_body_code_and_request_id_are_redacted(self):
        metadata = await self.sdk_error(400, code=CANARY, request_id='req_' + CANARY)
        diagnostic = metadata['error_diagnostics']
        self.assertEqual(diagnostic['error_code'], '[redacted]')
        self.assertEqual(diagnostic['request_id'], '[redacted]')
        self.assertEqual(metadata['request_id'], '[redacted]')
        self.assert_private(metadata)

    def test_only_documented_request_id_shapes_are_retained(self):
        uuid = 'd0cb51f1-d4be-42ca-a193-169b0cb088f6'
        for request_id, expected in [(VALID_REQUEST_ID, VALID_REQUEST_ID), (uuid, uuid),
                                     ('req_synthetic', '[redacted]'), ('req_' + 'a' * 33, '[redacted]'),
                                     (CANARY, '[redacted]')]:
            with self.subTest(request_id=request_id):
                response = httpx2.Response(400, request=self.request(), headers={'x-request-id': request_id})
                error = APIStatusError(CANARY, response=response, body={'code': 'invalid_value', 'message': CANARY})
                diagnostic = self.diagnostic(error)
                self.assertEqual(diagnostic['request_id'], expected)
                self.assert_private(diagnostic)

    def test_connection_chain_retains_safe_types_and_certificate_code(self):
        certificate = ssl.SSLCertVerificationError(1, CANARY)
        certificate.verify_code = 20
        inner = httpcore2.ConnectError(CANARY)
        inner.__cause__ = certificate
        transport = httpx2.ConnectError(CANARY, request=self.request())
        transport.__cause__ = inner
        error = APIConnectionError(message=CANARY, request=self.request())
        error.__cause__ = transport
        diagnostic = self.diagnostic(error)
        self.assertEqual(diagnostic['exception_type'], 'APIConnectionError')
        self.assertEqual(diagnostic['category'], 'connection_error')
        self.assertIn('ConnectError', diagnostic['cause_types'])
        self.assertIn('SSLCertVerificationError', diagnostic['cause_types'])
        self.assertEqual(diagnostic.get('ssl_verify_code'), 20)
        self.assertIsNone(diagnostic['http_status'])
        self.assertIsNone(diagnostic['request_id'])
        self.assert_private(diagnostic)

    def test_sdk_and_http_timeouts_are_classified_without_messages(self):
        request = self.request()
        timeout = APITimeoutError(request)
        timeout.__cause__ = httpx2.ReadTimeout(CANARY, request=request)
        for error, expected_type in [(timeout, 'APITimeoutError'),
                                     (httpx2.ConnectTimeout(CANARY, request=request), 'ConnectTimeout'),
                                     (TimeoutError(CANARY), 'TimeoutError')]:
            with self.subTest(exception_type=expected_type):
                diagnostic = self.diagnostic(error)
                self.assertEqual(diagnostic['exception_type'], expected_type)
                self.assertEqual(diagnostic['category'], 'timeout')
                self.assert_private(diagnostic)

    def test_validation_and_local_errors_are_distinct(self):
        response = httpx2.Response(200, request=self.request(), json={'private': CANARY})
        error = APIResponseValidationError(response, {'private': CANARY}, message=CANARY)
        diagnostic = self.diagnostic(error)
        self.assertEqual(diagnostic['exception_type'], 'APIResponseValidationError')
        self.assertEqual(diagnostic['category'], 'response_validation_error')
        self.assertEqual(diagnostic['http_status'], 200)
        local = self.diagnostic(TypeError(CANARY))
        self.assertEqual(local['exception_type'], 'TypeError')
        self.assertEqual(local['category'], 'local_error')
        self.assert_private([diagnostic, local])

    def test_unknown_and_spoofed_exception_names_are_not_exported(self):
        unknown = type(CANARY, (Exception,), {})(CANARY)
        spoofed = type('TypeError', (Exception,), {})(CANARY)
        for error in (unknown, spoofed):
            diagnostic = self.diagnostic(error)
            self.assertEqual(diagnostic['exception_type'], 'OtherException')
            self.assertEqual(diagnostic['category'], 'local_error')
            self.assert_private(diagnostic)

    def test_cause_chain_and_cycle_are_bounded(self):
        outer = TypeError(CANARY)
        current = outer
        for _ in range(20):
            cause = ValueError(CANARY)
            current.__cause__ = cause
            current = cause
        current.__cause__ = outer
        diagnostic = self.diagnostic(outer)
        self.assertLessEqual(len(diagnostic['cause_types']), 5)
        self.assertTrue(all(name in ('TypeError', 'ValueError') for name in diagnostic['cause_types']))
        self.assert_private(diagnostic)

    def test_errno_fields_are_safe_integers_only(self):
        error = OSError(10061, CANARY)
        error.winerror = 10061
        diagnostic = self.diagnostic(error)
        self.assertEqual(diagnostic.get('errno'), 10061)
        self.assertEqual(diagnostic.get('winerror'), 10061)
        dns = self.diagnostic(socket.gaierror(11001, CANARY))
        self.assertEqual(dns['exception_type'], 'gaierror')
        self.assertEqual(dns.get('errno'), 11001)
        error.errno, error.winerror = True, CANARY
        unsafe = self.diagnostic(error)
        self.assertIsNone(unsafe.get('errno'))
        self.assertIsNone(unsafe.get('winerror'))
        self.assert_private([diagnostic, dns, unsafe])

    async def test_adapter_connection_error_keeps_safe_diagnostics_without_retry(self):
        error = APIConnectionError(message=CANARY, request=self.request())
        error.__cause__ = httpx2.ConnectError(CANARY, request=self.request())
        stub = RaisingResponses(error)
        adapter = OpenAIAdapter(client=SimpleNamespace(responses=stub), offline=True)
        with self.assertRaises(OpenAIError) as raised:
            await self.invoke(adapter)
        self.assertEqual(raised.exception.code, 'MODEL_TRANSPORT_ERROR')
        self.assertEqual(stub.calls, 1)
        diagnostic = adapter.request_metadata[0]['error_diagnostics']
        self.assertEqual(diagnostic['category'], 'connection_error')
        self.assertTrue(adapter.budget.halted)
        self.assert_private(adapter.request_metadata)

    async def test_cancellation_is_recorded_and_reraised(self):
        stub = RaisingResponses(asyncio.CancelledError(CANARY))
        adapter = OpenAIAdapter(client=SimpleNamespace(responses=stub), offline=True)
        with self.assertRaises(asyncio.CancelledError):
            await self.invoke(adapter)
        self.assertEqual(stub.calls, 1)
        metadata = adapter.request_metadata[0]
        self.assertEqual(metadata['response_status'], 'cancelled')
        self.assertEqual(metadata['error_diagnostics']['exception_type'], 'CancelledError')
        self.assertEqual(metadata['error_diagnostics']['category'], 'cancelled')
        self.assertTrue(adapter.budget.halted)
        self.assertGreater(adapter.budget.reserved_usd, 0)
        self.assert_private(metadata)

    async def test_runner_persists_safe_diagnostic_in_case_and_report(self):
        attempts = []
        def handle(request):
            attempts.append(request)
            return httpx2.Response(401, json={'error': {'message': CANARY, 'code': 'invalid_api_key'}},
                                   headers={'x-request-id': VALID_REQUEST_ID})
        transport = httpx2.AsyncClient(transport=httpx2.MockTransport(handle), trust_env=False)
        with patch('openai_adapter.DefaultAsyncHttpx2Client', return_value=transport):
            client = create_client('offline-placeholder-not-a-key', approved=True)
        with TemporaryDirectory() as directory, patch('openai_experiment.ROOT', Path(directory)), patch.dict(
                'os.environ', {'OPENAI_API_KEY': 'offline-placeholder-not-a-key'}, clear=True):
            summary = await run_experiment(approved=True, case='A-normal', client_factory=lambda *args, **kwargs: client)
            self.assertEqual(len(attempts), 1)
            self.assertEqual(summary['records'][0]['status'], 'FAIL')
            self.assertTrue(summary['unknown_charge'])
            report = json.loads(next(Path(directory).glob('evidence/*/report.json')).read_text(encoding='utf-8'))
            case = json.loads(next(Path(directory).glob('evidence/*/A-normal.json')).read_text(encoding='utf-8'))
            for metadata in (report['records'][0]['request_metadata'][0], case['execution']['request_metadata'][0]):
                self.assertEqual(metadata['error_diagnostics']['exception_type'], 'AuthenticationError')
                self.assertEqual(metadata['error_diagnostics']['error_code'], 'invalid_api_key')
                self.assertEqual(metadata['request_id'], VALID_REQUEST_ID)
            self.assert_private([report, case])


if __name__ == '__main__':
    unittest.main()
