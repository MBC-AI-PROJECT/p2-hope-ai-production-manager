"""Fake B13/B14/B15 transport. Saved responses, never a finance engine or HTTP client."""
from copy import deepcopy
import csv
import re

from .contracts import ROOT, ContractError, load_json, validate, validate_wire

MOCK_TOKEN = 'MOCK-ONLY-NOT-A-CREDENTIAL'


class MockBackend:
    def __init__(self):
        package = load_json(ROOT / 'references' / 'estimate-source.json')
        self.examples = package['examples']
        self.errors = package['errors']
        # Additional synthetic error envelopes, matching backend/api/core.py at 9d59533.
        for status, code, message in [
            (401, 'UNAUTHENTICATED', 'A valid DEMO Bearer token is required.'),
            (403, 'FORBIDDEN', 'Access denied.'),
            (500, 'INTERNAL_ERROR', 'An unexpected error occurred.'),
            (503, 'SERVICE_UNAVAILABLE', 'The read API is temporarily unavailable.'),
        ]:
            self.errors[code] = {'status': status, 'response': {
                'error': {'code': code, 'message': message, 'details': {}}, 'request_id': 'mock_error'}}
        self.derived = load_json(ROOT / 'fixtures' / 'derived-responses.json')['examples']
        self.calls = []
        self.created = []
        self._receipts = {}
        self.failure = None
        self.response_override = None
        self.rates = []
        with (ROOT / 'references' / 'rates-source.csv').open(encoding='utf-8-sig', newline='') as stream:
            for row in csv.DictReader(stream):
                # Exact mapping from Backend db/seed.py at 9d59533; no model-supplied values.
                self.rates.append(dict(rate_id=row['rate_id'], rate_version={'v0.1': 1}[row['version']],
                    kind={'personnel': 'crew', 'equipment': 'equipment'}[row['kind']],
                    name=row['name'], unit=row['unit'], unit_price_krw=int(row['unit_price_krw']),
                    valid_from=row['valid_from'], valid_until=row['valid_until'],
                    currency=row['currency'], synthetic=row['synthetic'] == 'true'))

    def count(self, operation):
        return sum(call['operation'] == operation for call in self.calls)

    def get_rates(self, as_of):
        validate(as_of, {'type': 'string', 'format': 'date', 'pattern': r'^\d{4}-\d{2}-\d{2}$'})
        response = {'data': {'items': deepcopy(self.rates)},
                    'meta': {'schema_version': '1.1', 'request_id': 'mock_B13'}}
        # Deliberately return the injected snapshot as-is; the caller must reject invalid rates.
        self.calls.append(dict(operation='B13', method='GET', path='/api/v1/rates',
            query={'as_of': as_of}, status=200, response=deepcopy(response), transport='MOCK'))
        return response

    def write(self, operation, target, body, *, token, idempotency_key):
        validate_wire(operation, body)
        if token != MOCK_TOKEN:
            raise ContractError('MOCK_AUTH_REQUIRED')
        if not isinstance(target, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}', target):
            raise ContractError('INVALID_INPUT')
        if not isinstance(idempotency_key, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}', idempotency_key):
            raise ContractError('INVALID_INPUT', 'Invalid Idempotency-Key')
        path = (f'/api/v1/projects/{target}/estimates' if operation == 'B14'
                else f'/api/v1/estimates/{target}/versions')
        call = dict(operation=operation, method='POST', path=path, request=deepcopy(body),
                    idempotency_key=idempotency_key, mock_auth_checked=True, transport='MOCK')
        self.calls.append(call)
        scope = (operation, target, idempotency_key)
        previous = self._receipts.get(scope)
        if previous:
            status, response = (deepcopy(previous[1]) if previous[0] == body
                                else self._error('IDEMPOTENCY_CONFLICT'))
            call['replay'] = previous[0] == body
        elif self.failure:
            status, response = self._error(self.failure)
        elif any(c['operation'] == operation for c in self.created):
            status, response = self._error('STALE_VERSION' if operation == 'B15' else 'INVALID_TRANSITION')
        else:
            matched = self._matching_fixture(operation, path, body)
            if matched is None:
                status, response = self._error('VALIDATION_FAILED')
            else:
                status = matched['status']
                response = deepcopy(self.response_override if self.response_override is not None else matched['response'])
                self.created.append(dict(operation=operation, response=deepcopy(response)))
                self._receipts[scope] = (deepcopy(body), (status, deepcopy(response)))
        call.update(status=status, response=deepcopy(response))
        return status, deepcopy(response)

    def _matching_fixture(self, operation, path, body):
        candidates = [self.examples[operation]]
        if operation == 'B15':
            candidates.extend(self.derived.values())
        # change_reason is part of the Backend content hash, even when totals are unchanged.
        return next((c for c in candidates if c['path'] == path and c['request'] == body), None)

    def validate_saved_response(self, operation, target, body, response):
        """Check fixture correspondence, without computing money or document hashes."""
        path = (f'/api/v1/projects/{target}/estimates' if operation == 'B14'
                else f'/api/v1/estimates/{target}/versions')
        expected = self._matching_fixture(operation, path, body)
        if expected is None or response != expected['response']:
            raise ContractError('BACKEND_RESPONSE_INVALID', 'Mock 응답이 해당 요청의 저장된 Fixture와 일치하지 않습니다.')

    def _error(self, code):
        if code not in self.errors:
            raise ContractError('MOCK_CONFIGURATION_INVALID')
        error = self.errors[code]
        return error['status'], deepcopy(error['response'])
