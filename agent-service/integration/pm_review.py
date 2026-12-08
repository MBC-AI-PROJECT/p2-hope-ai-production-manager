"""Translate an independently pinned synthetic review into Native PM gate inputs.

This is a test-fixture boundary, not a Backend state machine or approval issuer.
The P01 Preview is never promoted or modified.
"""
from copy import deepcopy
from agent_runtime import Principal, canonical_hash
from pm_orchestrator.adapters import MockBackendAdapter
from pm_orchestrator.contracts import fixture, fingerprint
from pm_orchestrator.orchestrator import PMOrchestrator
from .contracts import require


class ReviewedDispatcher:
    def __init__(self):
        self.calls = []

    def dispatch(self, agent, payload):
        require(agent == 'estimator', 'REVIEWED_DISPATCH_NOT_ALLOWED')
        self.calls.append({'agent': agent, 'payload': deepcopy(payload)})
        return {'status': 'ACCEPTED'}


def reviewed_handoff(payload):
    from .extended_native import validate_gate
    context, gate = deepcopy(payload['context']), deepcopy(payload['gate'])
    validate_gate(context, gate)
    require(payload.get('preview_state') == 'REVIEW_REQUIRED' and payload.get('preview_can_submit') is False,
            'PRODUCER_PREVIEW_MUST_REMAIN_UNAPPROVED')
    plan = deepcopy(fixture('plan_expected.json')['detail']['data'])
    pid = context['plan']['project_id']
    version_id = 'SYNTH-PLANV-' + context['plan_id'] + '-' + str(context['plan_version'])
    plan.update(plan_id=context['plan_id'], plan_version_id=version_id, version=context['plan_version'],
        project_id=pid, input_project_revision=gate['b29']['before_revision'],
        snapshot_id=gate['snapshot_id'], content_hash=gate['backend_content_hash'], input_current=True)
    # Lossless rate/quantity projection into PM's legacy summary schema. No pricing.
    options = []
    for option in context['plan']['options']:
        items = [item for field in ('crew', 'equipment', 'post_production') for item in option[field]]
        options.append({'option_id': option['option_id'], 'items': [
            {'rate_id': item['rate_ref']['rate_id'], 'rate_version': item['rate_ref']['rate_version'],
             'quantity': item['quantity'], 'days': item['days']} for item in items],
            'producer_fee': 'unresolved', 'contingency': 'unresolved'})
    plan['producer_result'] = {'schema_version': 'p0-synthetic-candidate', 'decision': 'GO',
        'can_submit_estimate': False, 'blockers': [], 'source_refs': context['evidence_ids'], 'options': options}
    # PM's legacy summary cannot represent the Estimator's policy binding.
    # Preserve unresolved flags rather than declaring these costs unnecessary.
    plan['review'].update(plan_version_id=version_id, review_id=context['review']['review_id'],
        selected_option_id=context['selected_option_id'], decision='accepted',
        reviewed_by=context['review']['reviewed_by'])
    before = deepcopy(fixture('b29_success_synthetic.json')['response']['data'])
    before.update(project_id=pid, revision=gate['b29']['before_revision'], status='planning')
    before['requirements']['deliverable_spec'] = context['requirements']['deliverable_spec']
    snapshot = {'project': before, 'snapshot_id': gate['snapshot_id'],
        'source_refs': context['evidence_ids'], 'current_plan_version_id': version_id}
    backend = MockBackendAdapter(snapshot)
    backend.plan = plan
    backend.review_binding = {'project_id': pid, 'project_revision': before['revision'],
        'plan_version_id': version_id, 'review_id': plan['review']['review_id'],
        'selected_option_id': context['selected_option_id'], 'decision': 'accepted',
        'content_hash': gate['backend_content_hash'], 'input_fingerprint': fingerprint(snapshot)}
    after = deepcopy(before)
    after.update(revision=gate['b29']['after_revision'], status='estimating')
    response = deepcopy(fixture('b29_success_synthetic.json')['response'])
    response['data'] = after
    request = deepcopy(fixture('plan_expected.json')['transition_request'])
    request.update(expected_revision=before['revision'], plan_version_id=version_id,
                   plan_review_id=plan['review']['review_id'])
    backend.transition = {'operation': 'B29', 'method': 'POST', 'path': '/api/v1/projects/' + pid + '/transitions',
        'project_id': pid, 'request_id': response['meta']['request_id'], 'request': request,
        'before': before, 'response': response, 'result_ref': gate['b29']['result_ref']}
    backend.current['project'] = after
    dispatcher = ReviewedDispatcher()
    pm = PMOrchestrator(backend, dispatcher, Principal('synthetic-reviewed-pm', {pid}, {'read', 'run'}), mode='integration_fixture')
    result = pm.handle({'kind': 'b29_result', 'event_id': payload['key'], 'project_id': pid,
        'project_revision': after['revision'], 'snapshot_id': gate['snapshot_id'], 'result_ref': gate['b29']['result_ref']})
    require(result['status'] == 'waiting_estimator' and len(dispatcher.calls) == 1, 'PM_REVIEWED_GATE_BLOCKED')
    require(dispatcher.calls[0]['payload']['selected_option_id'] == context['selected_option_id'], 'OPTION_MISMATCH')
    return {'snapshot': result, 'assignment': dispatcher.calls[0],
        'context_digest': canonical_hash(context), 'gate_digest': canonical_hash(gate),
        'provenance': 'EXPLICIT_SEPARATE_SYNTHETIC_REVIEW_B29; NO_REAL_APPROVAL_OR_TRANSITION',
        'estimator_review_hash': gate['estimator_review_hash'], 'backend_content_hash': gate['backend_content_hash']}
