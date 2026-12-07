"""프로세스 내부 원자 claim. 영속 복구나 exactly-once를 보장하지 않는다."""
from copy import deepcopy
from threading import RLock
from .schema_guard import canonical_hash, require


def request_identity(request, namespace, snapshot_ref):
    operation = {'draft_invoice': 'B30', 'revise_invoice': 'B33'}.get(request['workflow'])
    ref = request['invoice_reference']
    logical = 'final' if operation == 'B30' else ([ref['target_id'], ref['target_version'], snapshot_ref] if operation else request['workflow'])
    key = 'fin.' + canonical_hash([namespace, request['contract_id'], operation or 'READ', logical])
    body = {'contract_id': request['contract_id'], 'kind': 'final'} if operation == 'B30' else ({'expected_target_version': ref['target_version'], 'reason': request['revision_reason']} if operation else {})
    path = '/api/v1/invoices' if operation == 'B30' else ('/api/v1/invoices/' + ref['document_version_id'] + '/versions' if operation else '')
    payload = {'operation': operation, 'path': path, 'body': body, 'contract_id': request['contract_id'],
               'snapshot_ref': snapshot_ref, 'request_document_reference': deepcopy(ref)}
    return key, canonical_hash(payload), payload


class Journal:
    def __init__(self):
        self._lock = RLock()
        self._receipts = {}
        self._events = []

    @property
    def events(self):
        with self._lock:
            return tuple(deepcopy(self._events))

    def lookup(self, key, request_hash):
        with self._lock:
            record = self._receipts.get(key)
            if record:
                require(record['receipt']['request_hash'] == request_hash, 'IDEMPOTENCY_CONFLICT', 'BLOCKED')
            return deepcopy(record)

    def claim(self, key, request_hash, operation, ref, run_id, fresh_session):
        with self._lock:
            previous = self.lookup(key, request_hash)
            if previous:
                return False, previous
            require(fresh_session, 'RESTART_HISTORY_UNPROVEN', 'UNKNOWN')
            receipt = dict(receipt_id='receipt.' + request_hash, business_key=key, request_hash=request_hash,
                           original_idempotency_key=key, operation_id=operation, state='IN_FLIGHT', response_ref=None,
                           request_document_reference=deepcopy(ref))
            record = {'receipt': receipt, 'output': None, 'response': None}
            self._receipts[key] = record
            self._event(run_id, receipt)
            return True, deepcopy(record)

    def _event(self, run_id, receipt):
        self._events.append({'sequence': len(self._events) + 1, 'run_id': run_id, **deepcopy(receipt)})

    def finish(self, key, state, run_id, response=None, output=None):
        with self._lock:
            record = self._receipts[key]
            require(record['receipt']['state'] == 'IN_FLIGHT', 'JOURNAL_TERMINAL')
            require(state in ('SUCCEEDED', 'FAILED_KNOWN', 'OUTCOME_UNKNOWN'), 'JOURNAL_STATE')
            record['receipt']['state'] = state
            record['receipt']['response_ref'] = 'response.' + canonical_hash(response) if response is not None else None
            record['response'], record['output'] = deepcopy(response), deepcopy(output)
            self._event(run_id, record['receipt'])
            return deepcopy(record)

    def attach_output(self, key, output):
        with self._lock:
            require(self._receipts[key]['output'] is None, 'OUTPUT_ALREADY_SEALED')
            self._receipts[key]['output'] = deepcopy(output)
