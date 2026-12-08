"""Pure checks of host-fetched actual DTOs; never authentication or approval.

The trusted host must fetch the inputs and retain the HTTP receipt. Metadata is
not proof of authenticity. A reconstructed B18 request is labelled explicitly;
neither this check nor an old B18 receipt proves the latest validation state.
"""
import hashlib
import json
from datetime import date


DOCUMENT_KEYS = ('document_version_id', 'project_id', 'target_type', 'target_id',
                 'target_version', 'currency', 'fee_bps', 'tax_bps', 'subtotal_krw',
                 'fee_krw', 'taxable_krw', 'tax_krw', 'total_krw', 'scope')
ITEM_KEYS = ('item_id', 'rate_id', 'rate_version', 'quantity', 'days',
             'unit_price_krw', 'amount_krw')
REF_KEYS = ('evidence_link_id', 'chunk_id', 'source_id', 'claim')


class _Blocked(Exception):
    pass


def _check(ok, code):
    if not ok:
        raise _Blocked(code)


def _canonical(value):
    def valid(v):
        if v is None or type(v) in (str, int, bool):
            return True
        if type(v) is list:
            return all(valid(x) for x in v)
        return type(v) is dict and all(type(k) is str and valid(x) for k, x in v.items())
    _check(valid(value), 'INVALID_CANONICAL_TYPE')
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()


def verify_actual_estimate(*, estimate, plan_detail, rates, policy_evidence,
                           validation_receipt, expected_target):
    """Return local diagnostic only. Inputs are DTOs (not response envelopes).

    Receipt keys: request {method,path,body}, http_status, response (envelope),
    event {operation,method,http_status,transport}, request_provenance. Allowed
    provenance: recorded_request or reconstructed_from_execution_code_and_receipt.
    """
    result = {'diagnostic_status': 'FAIL', 'state': 'BLOCKED',
              'human_approval_required': True, 'human_approved': False,
              'execution_enabled': False, 'latest_validation_proven': False,
              'actual_external_calls': 0, 'mock_calls': 0,
              'source': 'trusted_host_actual_inputs_local_diagnostic',
              'blocking_reasons': []}
    try:
        e, p, receipt = estimate, plan_detail, validation_receipt
        for key in ('project_id', 'document_version_id', 'target_id', 'target_version', 'content_hash'):
            _check(type(e[key]) is type(expected_target[key]) and e[key] == expected_target[key], 'TARGET_BINDING_MISMATCH')
        _check(e['target_type'] == 'ESTIMATE' and e['currency'] == 'KRW' and
               e['status'] in ('draft', 'validated') and e['materialization_status'] == 'ready', 'DOCUMENT_NOT_READY')
        pricing_date = date.fromisoformat(e['pricing_date'])
        scope, binding, review = e['scope'], e['scope']['production_plan'], p['review']
        _check(p['project_id'] == e['project_id'] and p['plan_version_id'] == binding['plan_version_id']
               and p['content_hash'] == binding['plan_hash'], 'PLAN_BINDING_MISMATCH')
        _check(review['decision'] == 'accepted' and review['review_id'] == binding['review_id']
               and review['plan_version_id'] == binding['plan_version_id']
               and review['selected_option_id'] == binding['option_id'], 'REVIEW_BINDING_MISMATCH')
        options = [x for x in p['producer_result']['options'] if x['option_id'] == binding['option_id']]
        _check(len(options) == 1, 'OPTION_BINDING_MISMATCH')
        producer = p['producer_result']
        _check(producer['schema_version'] == 'p0-synthetic-candidate' and
               producer['decision'] == 'GO' and producer['blockers'] == [] and
               producer['can_submit_estimate'] is False and
               options[0]['producer_fee'] == 'not_required' and
               options[0]['contingency'] == 'not_required', 'PLAN_SAFETY_GATE')
        item_shape = lambda x: tuple(x[k] for k in ('rate_id', 'rate_version', 'quantity', 'days'))
        _check(sorted(map(item_shape, e['items'])) == sorted(map(item_shape, options[0]['items'])), 'PLAN_ITEMS_MISMATCH')
        rate_map = {(x['rate_id'], x['rate_version']): x for x in rates}
        _check(len(rate_map) == len(rates), 'DUPLICATE_RATE')
        _check(e['items'] and len({x['item_id'] for x in e['items']}) == len(e['items']), 'INVALID_ITEMS')
        subtotal = 0
        for item in e['items']:
            _check(all(type(item[k]) is int and item[k] >= 0 for k in ITEM_KEYS if k not in ('item_id', 'rate_id')), 'INVALID_ITEM_NUMBER')
            _check(item['quantity'] > 0 and item['days'] > 0, 'INVALID_ITEM_NUMBER')
            rate = rate_map[(item['rate_id'], item['rate_version'])]
            _check(rate['currency'] == 'KRW' and rate['unit_price_krw'] == item['unit_price_krw']
                   and scope['rate_units'][item['item_id']] == rate['unit']
                   and date.fromisoformat(rate['valid_from']) <= pricing_date <= date.fromisoformat(rate['valid_until']), 'RATE_MISMATCH')
            amount = item['quantity'] * item['days'] * item['unit_price_krw']
            _check(amount == item['amount_krw'], 'ITEM_AMOUNT_MISMATCH')
            subtotal += amount
        _check(type(e['fee_bps']) is int and type(e['tax_bps']) is int and e['fee_bps'] == e['tax_bps'] == 1000, 'UNSUPPORTED_POLICY')
        fee = (subtotal * e['fee_bps'] + 5000) // 10000
        taxable = subtotal + fee
        tax = (taxable * e['tax_bps'] + 5000) // 10000
        amounts = dict(subtotal_krw=subtotal, fee_krw=fee, taxable_krw=taxable, tax_krw=tax, total_krw=taxable + tax)
        _check(all(type(e[k]) is int and e[k] == v for k, v in amounts.items()), 'TOTAL_MISMATCH')
        evidence = {x['chunk_id']: x for x in policy_evidence}
        _check(len(evidence) == len(policy_evidence) and e['evidence_refs'], 'MISSING_EVIDENCE')
        refs = []
        for ref in e['evidence_refs']:
            source = evidence[ref['chunk_id']]
            _check(source['source_id'] == ref['source_id'] and
                   source['source_hash'] == scope['evidence_source_hashes'][ref['chunk_id']] and
                   source['text_hash'] == scope['evidence_text_hashes'][ref['chunk_id']] and
                   hashlib.sha256(source['text'].encode('utf-8')).hexdigest() == source['text_hash'], 'EVIDENCE_HASH_MISMATCH')
            refs.append({**{k: ref[k] for k in REF_KEYS}, 'source_hash': source['source_hash']})
        _check(len({r['evidence_link_id'] for r in refs}) == len(refs), 'DUPLICATE_EVIDENCE')
        _check(any(x['source_id'] == scope['pricing_policy_source_id'] == 'POL-01' and
                   x['source_hash'] == scope['pricing_policy_source_hash'] for x in policy_evidence), 'POLICY_EVIDENCE_MISSING')
        payload = {k: e[k] for k in DOCUMENT_KEYS}
        payload.update(status='draft', pricing_date=pricing_date.isoformat(),
                       items=[{k: x[k] for k in ITEM_KEYS} for x in sorted(e['items'], key=lambda x: x['item_id'])],
                       evidence_refs=sorted(refs, key=lambda x: x['evidence_link_id']))
        _check(_canonical(payload) == e['content_hash'], 'CANONICAL_HASH_MISMATCH')
        request, event = receipt['request'], receipt['event']
        _check(request['method'] == 'POST' and request['path'] == '/api/v1/documents/' + e['document_version_id'] + '/validations'
               and request['body'] == {'expected_target_version': e['target_version'], 'content_hash': e['content_hash']}, 'VALIDATION_REQUEST_MISMATCH')
        _check(receipt['http_status'] == 200 and event['operation'] == 'B18' and event['method'] == 'POST'
               and event['http_status'] == 200 and event['transport'] == 'http', 'VALIDATION_HTTP_MISSING')
        _check(receipt['request_provenance'] in ('recorded_request', 'reconstructed_from_execution_code_and_receipt'), 'VALIDATION_PROVENANCE_MISSING')
        validation = receipt['response']['data']
        _check(isinstance(validation['validation_id'], str) and bool(validation['validation_id'])
               and validation['validation_id'] == expected_target['validation_id']
               and validation['result'] == 'passed' and validation['errors'] == [], 'VALIDATION_NOT_PASSED')
        result.update(diagnostic_status='PASS', state='HUMAN_APPROVAL_REQUIRED',
                      target=dict(expected_target), total_krw=e['total_krw'],
                      validation_id=validation['validation_id'], canonical_hash_matches=True,
                      request_provenance=receipt['request_provenance'])
    except _Blocked as exc:
        result['blocking_reasons'] = [str(exc)]
    except (KeyError, TypeError, ValueError, AttributeError):
        result['blocking_reasons'] = ['MISSING_OR_INVALID_INPUT']
    return result
