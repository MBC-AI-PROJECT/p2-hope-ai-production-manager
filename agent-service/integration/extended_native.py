"""STEP04 synthetic Native handoff. No actual review, Backend calculation or approval.

The Producer P01 result is not promoted. A separate static raw-plan context has
explicit synthetic review/B29 evidence. Verification binds the ACTUAL Estimator
receipt to an independently loaded pinned Backend response before invoking its
unchanged Native checks with a clearly labelled derived synthetic case.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from .contracts import IntegrationError, require

FIXTURE = Path(__file__).parent / 'fixtures/approved_estimator_contexts.json'
FIXTURE_SHA256 = '94646081b444f82ee1d49eb460367c4698a95ee0478908b43ba5f85642387538'


def build_synthetic_context(option):
    """Load authored synthetic reviews; never mint reviews at runtime."""
    require(option in ('A', 'B'), 'HUMAN_OPTION_REQUIRED')
    raw = FIXTURE.read_bytes()
    require(sha256(raw).hexdigest() == FIXTURE_SHA256, 'INTEGRATION_FIXTURE_INTEGRITY')
    return deepcopy(json.loads(raw)['contexts'][option])


def validate_gate(context, gate):
    from estimator.contracts import validate_context, ContractError
    from estimator.workflow import check_review
    try:
        validate_context(context)
        check_review(context)
        expected = build_synthetic_context(context['selected_option_id'])
        require(gate == expected['gate'], 'SYNTHETIC_REVIEW_B29_BINDING_INVALID')
        require(context['plan']['project_revision'] == gate['project_revision'], 'STALE_REVISION')
        require(context['plan_id'] == gate['plan_id'] and context['plan_version'] == gate['plan_version'], 'PLAN_VERSION_MISMATCH')
        require(context['plan']['snapshot_id'] == gate['snapshot_id'], 'SNAPSHOT_MISMATCH')
        require(context['review']['content_hash'] == gate['estimator_review_hash'], 'REVIEW_HASH_MISMATCH')
        require(context['review']['option_id'] == gate['selected_option_id'], 'OPTION_BINDING_INVALID')
        require(context['plan']['project_id'] == gate['project_id'], 'PROJECT_MISMATCH')
        # Only independently authored synthetic input is approved in this sprint.
        require(context == expected['context'], 'SYNTHETIC_CONTEXT_NOT_APPROVED')
    except IntegrationError:
        raise
    except (ContractError, TypeError, KeyError, ValueError):
        raise IntegrationError('ESTIMATOR_REVIEW_OR_SCHEMA_INVALID') from None


def map_estimate_receipt(response, evidence_ids):
    """Native Verification input from actual receipt fields, with no computed totals."""
    data = response['data']
    return {'target': 'ESTIMATE', 'project_id': data['project_id'],
            'document_id': data['document_version_id'], 'version': data['target_version'],
            'content_hash': data['content_hash'],
            'content': {'text': json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(',', ':')), 'recipients': []},
            'evidence_ids': deepcopy(evidence_ids)}


def run_estimator(payload):
    from estimator.workflow import Estimator
    from estimator.mock_backend import MockBackend
    from estimator.contracts import validate_result
    context, gate = deepcopy(payload['context']), deepcopy(payload['gate'])
    validate_gate(context, gate)
    backend = MockBackend()
    result = Estimator(backend).run(context, idempotency_key=payload['key'])
    validate_result(result)
    require(result['status'] == 'MOCK_DRAFT_READY', 'ESTIMATOR_' + (result.get('reason_code') or 'BLOCKED'))
    require(result['can_submit_estimate'] is False, 'ESTIMATOR_APPROVAL_BYPASS')
    expected = backend.examples['B14']
    require(result['request'] == expected['request'] and result['response'] == expected['response'], 'ESTIMATOR_FIXTURE_BINDING')
    return {'result': result, 'mock_calls': deepcopy(backend.calls),
            'selected_option_id': context['selected_option_id'],
            'verification_input': map_estimate_receipt(result['response'], context['evidence_ids']),
            'gate': gate, 'provenance': {'runtime': 'estimator.workflow.Estimator.run',
                'source_commit': 'ae3cf3e90de38224a558e9d3e740580c0632c84f',
                'context_source': 'separate static STEP04 synthetic_raw_fixture',
                'context_sha256': FIXTURE_SHA256, 'backend_response': 'pinned B14 response fixture; NOT actual calculation',
                'option_limitation': 'A/B are cost-equivalent synthetic options; different-price alternatives NOT_TESTED',
                'actual_external_calls': 0, 'actual_backend_mutations': 0}}


def run_verification(payload):
    from estimator.mock_backend import MockBackend
    from estimator.contracts import ROOT as EST_ROOT, validate_result
    from verification.runtime import Runtime
    from verification.contracts import check

    estimate = deepcopy(payload['estimator'])
    option = estimate['selected_option_id']
    approved = build_synthetic_context(option)
    validate_gate(approved['context'], estimate['gate'])
    validate_result(estimate['result'])
    expected = MockBackend().examples['B14']
    require(estimate['result']['status'] == 'MOCK_DRAFT_READY' and
            estimate['result']['request'] == expected['request'] and
            estimate['result']['response'] == expected['response'], 'ESTIMATOR_RECEIPT_BINDING_INVALID')
    actual = map_estimate_receipt(estimate['result']['response'], approved['context']['evidence_ids'])
    require(estimate['verification_input'] == actual, 'VERIFICATION_HANDOFF_TAMPERED')
    expected_input = map_estimate_receipt(expected['response'], approved['context']['evidence_ids'])
    require(actual == expected_input, 'VERIFICATION_RECEIPT_BINDING_INVALID')

    runtime = Runtime()
    require(not runtime._reference_error, 'VERIFICATION_NATIVE_REFERENCE_INTEGRITY')
    # Preserve original pinned files/assets. Inject a separate trusted synthetic
    # case in this fresh process-local instance; never claim it was a pinned case.
    case = deepcopy(runtime._assets['fixtures/cases.json']['cases']['estimate'])
    case['input'] = expected_input
    case['binding'] = {k: expected_input[k] for k in ('project_id', 'document_id', 'version', 'content_hash')}
    case['binding']['validation_id'] = case['response']['data']['validation_id']
    case['approval'] = None
    case['validation_binding_mode'] = 'INTEGRATION_DERIVED_SYNTHETIC'
    runtime._assets['fixtures/cases.json']['cases']['integration_estimate'] = case
    policy_text = (EST_ROOT / 'references/POL-01.md').read_text(encoding='utf-8-sig')
    digest = sha256(policy_text.encode('utf-8')).hexdigest()
    for ref in approved['context']['evidence_ids']:
        runtime._assets['references/registry.json'][ref] = {
            'project_id': expected_input['project_id'], 'review_scope': 'mock_only',
            'chunk_source_id': ref, 'chunk_id': ref, 'text': policy_text,
            'source_text': policy_text, 'chunk_hash': digest, 'source_hash': digest}
    check(actual, runtime._assets['schemas/input.json'])
    result = runtime.verify(actual, scenario='integration_estimate', key=payload['key'])
    result['provenance']['response_binding_source'] = 'independently_loaded_estimator_B14_fixture_and_derived_synthetic_case'
    result['provenance']['integration_case_not_in_original_manifest'] = True
    result['limitations'].append('Original manifest verifies Native assets only; this derived integration case is not an original pinned case. Backend integrity is a saved synthetic fixture attestation, not recalculation.')
    check(result, runtime._assets['schemas/output.json'])
    require(result['execution_enabled'] is False and result['call_ledger']['actual_external_calls'] == 0, 'VERIFICATION_EXECUTION_BYPASS')
    return {'result': result, 'input': actual, 'state': 'HUMAN_APPROVAL_REQUIRED' if result['diagnostic_status'] == 'PASS' else 'BLOCKED',
            'provenance': {'runtime': 'verification.runtime.Runtime.verify',
                'source_commit': 'ba48acac88bf853d78a09bce9a9007869e083e73',
                'case_origin': 'derived integration synthetic case; independent expected B14 fixture binding',
                'actual_backend_validation': 'NOT_TESTED', 'human_approval': 'ABSENT',
                'format_limitation': 'Native bounded schema checker does not implement format; unchanged'}}
