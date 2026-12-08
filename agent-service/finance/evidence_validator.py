"""합성 Trust Manifest의 연결 검증. 실세계 증거 진위 검증은 아니다."""
from .schema_guard import document, require, scope


def evidence(bundle, evidence_id, request, *, actor=None, document_ref=None):
    item = bundle['evidence'].get(evidence_id)
    require(item is not None, 'EVIDENCE_UNREGISTERED', 'UNKNOWN')
    require(item.get('project_id') == request['project_id'] and item.get('contract_id') == request['contract_id'], 'EVIDENCE_SCOPE_MISSING_OR_MISMATCH', 'BLOCKED')
    scope(item, request['project_id'], request['contract_id'])
    require(item['epoch'] == bundle['epoch'], 'EVIDENCE_EPOCH', 'UNKNOWN')
    if actor is not None:
        require(actor in bundle['human_actors'] and item.get('actor') == actor, 'HUMAN_ACTOR_UNTRUSTED')
    if document_ref is not None:
        require(item.get('document_reference') == document_ref, 'EVIDENCE_DOCUMENT_MISMATCH', 'BLOCKED')
    return item


def snapshot(bundle, invoice, request):
    ref = document(invoice)
    proof = evidence(bundle, 'snapshot.' + ref['document_version_id'], request, document_ref=ref)
    require(proof['current_snapshot_ref'] == bundle['snapshot_ref'], 'SNAPSHOT_PROVENANCE', 'UNKNOWN')
    require(type(proof.get('changed')) is bool, 'SNAPSHOT_UNKNOWN', 'UNKNOWN')
    require(type(proof.get('current_confirmed_paid_krw')) is int and type(proof.get('credited_paid_snapshot_krw')) is int, 'SNAPSHOT_AMOUNT_TYPE')
    require(proof.get('current_confirmed_paid_krw') == bundle['contract']['confirmed_paid_krw'], 'SNAPSHOT_CURRENT_AMOUNT_MISMATCH')
    require(proof.get('credited_paid_snapshot_krw') == invoice['credited_paid_snapshot_krw'], 'SNAPSHOT_HISTORICAL_AMOUNT_MISMATCH')
    require(proof['changed'] == (proof['current_confirmed_paid_krw'] != proof['credited_paid_snapshot_krw']), 'SNAPSHOT_CHANGE_CONFLICT')
    require(invoice['contract_total_krw'] == bundle['contract']['total_krw'] and invoice['amount_due_krw'] == invoice['contract_total_krw'] - invoice['credited_paid_snapshot_krw'], 'INVOICE_AMOUNT_INCONSISTENT')
    return proof['changed']
