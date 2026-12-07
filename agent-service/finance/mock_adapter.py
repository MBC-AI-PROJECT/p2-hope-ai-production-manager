"""승인된 합성 bundle만 읽는다. 네트워크/DB 구현은 없다."""
from copy import deepcopy
from threading import RLock
from .permission_gate import READ
from .schema_guard import canonical_hash, document, require, scope, validate, official_schema
from .journal import request_identity

SCHEMAS = {'B04': 'ProjectDetail', 'B24': 'ContractDetail', 'B27': 'Page_PaymentDetail_',
           'B31': 'Page_Invoice_', 'B32': 'InvoiceDetail', 'B21': 'Page_Approval_',
           'B30': 'InvoiceCreated', 'B33': 'InvoiceCreated'}


class MockFailure(Exception):
    def __init__(self, operation, status, response):
        self.operation, self.status, self.response = operation, status, deepcopy(response)
        super().__init__('MOCK_RESPONSE_FAILURE')


class MockAdapter:
    def __init__(self, bundle, expected_hash, principal, *, fresh_synthetic_session=False):
        require(canonical_hash(bundle) == expected_hash, 'FIXTURE_INTEGRITY')
        require(bundle['synthetic'] is True, 'SYNTHETIC_REQUIRED')
        self._bundle = deepcopy(bundle)
        self.principal = principal
        self.fresh_session = fresh_synthetic_session
        self._lock = RLock()
        self._ledger = []
        self._created = None

    @property
    def bundle(self):
        return deepcopy(self._bundle)

    @property
    def ledger(self):
        with self._lock:
            return deepcopy(self._ledger)

    def invoke(self, request, operation, *, path_id=None, cursor=None, body=None, key=None, reference=None):
        with self._lock:
            try:
                self.principal.authorize(request, operation)
            except ValueError:
                self._ledger.append({'operation': str(operation)[:100], 'decision': 'DENIED'})
                raise
            scope(self._bundle, request['project_id'], request['contract_id'])
            require(request['request_context']['fixture_bundle_id'] == self._bundle['id'], 'BUNDLE_MISMATCH')
            require(request['request_context']['read_epoch'] == self._bundle['epoch'], 'EPOCH_MISMATCH', 'UNKNOWN')
            if operation in ('B32', 'B33'):
                require(reference is not None and path_id == reference['document_version_id'], 'DOCUMENT_PATH_MISMATCH', 'BLOCKED')
                values = list(self._bundle['documents'].values()) + ([self._created] if self._created else [])
                require(any(document(v) == reference for v in values), 'DOCUMENT_PROVENANCE', 'BLOCKED')
            if operation == 'B30':
                require(body == {'contract_id': request['contract_id'], 'kind': 'final'}, 'MUTATION_BODY_DENIED', 'REJECTED')
            if operation == 'B33':
                require(body == {'expected_target_version': reference['target_version'], 'reason': request['revision_reason']}, 'MUTATION_BODY_DENIED', 'REJECTED')
                latest = max((v for v in self._bundle['documents'].values() if v['target_id'] == reference['target_id']), key=lambda v: v['target_version'])
                require(document(latest) == reference and latest['status'] in ('draft', 'validated', 'rejected'), 'STALE_DOCUMENT', 'BLOCKED')
            if operation not in READ:
                require(self.fresh_session and key is not None, 'MUTATION_SESSION_REQUIRED', 'UNKNOWN')
                require(key == request_identity(request, self._bundle['namespace'], self._bundle['snapshot_ref'])[0], 'IDEMPOTENCY_KEY_MISMATCH', 'REJECTED')
                require(self._created is None, 'MOCK_MUTATION_ALREADY_APPLIED', 'BLOCKED')
            entry = {'operation': operation, 'decision': 'MOCK_READ' if operation in READ else 'MOCK_MUTATION',
                     'path_id': path_id, 'body': deepcopy(body), 'key': key, 'external_call': False}
            self._ledger.append(entry)
            fault = self._bundle.get('faults', {}).get(operation)
            if fault:
                if fault == 'timeout_after_apply' and operation in ('B30', 'B33'):
                    self._created = deepcopy(self._bundle['mutations'][operation])
                    entry['applied_before_timeout'] = True
                    raise TimeoutError('MOCK_RESPONSE_LOST')
                if fault == 'timeout':
                    raise TimeoutError('MOCK_TIMEOUT')
                raise MockFailure(operation, fault['status'], fault['response'])
            if operation == 'B04':
                require(path_id == request['project_id'], 'PROJECT_PATH')
                value = self._bundle['project']
            elif operation == 'B24':
                require(path_id == request['contract_id'], 'CONTRACT_PATH')
                value = self._bundle['contract']
            elif operation in ('B27', 'B31', 'B21'):
                pages = self._bundle['pages'][operation]
                page = pages.get(cursor or 'FIRST')
                require(page is not None and page['epoch'] == self._bundle['epoch'], 'PAGE_INCOMPLETE', 'UNKNOWN')
                value = deepcopy(page['data'])
                if operation == 'B31' and self._created:
                    value['items'] = [v for v in value['items'] if v['document_version_id'] != self._created['document_version_id']]
                    value['items'].append(deepcopy(self._created))
            elif operation == 'B32':
                value = self._created if self._created and path_id == self._created['document_version_id'] else self._bundle['documents'].get(path_id)
                require(value is not None, 'DOCUMENT_NOT_FOUND', 'BLOCKED')
                value = dict(value, current_contract=self._bundle['project']['contract'])
            else:
                value = self._bundle['mutations'][operation]
                self._created = deepcopy(value)
            validate(official_schema(SCHEMAS[operation]), value, 'BACKEND_DTO_INVALID')
            return deepcopy(value)
