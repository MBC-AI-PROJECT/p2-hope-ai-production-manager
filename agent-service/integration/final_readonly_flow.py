"""Local post-approval bridge using bundled PM dispatch/state machinery.

PM has no public post-B20 event or live mode. Its private dispatch interface is
deliberately reused here under integration_fixture; this is not seven live
agents completing business work. No customer facts or write authority created.
"""
from copy import deepcopy
from agent_runtime import canonical_hash
from pm_orchestrator.orchestrator import PMOrchestrator, GateError
from .verification_actual import verify_actual_estimate
from .negotiator_handoff import prepare_negotiator_handoff
from .finance_handoff import prepare_finance_handoff


class _SnapshotReader:
    def __init__(self, approved):
        self.approved = approved

    def read(self, project_id):
        if project_id != self.approved['project']['project_id']:
            raise ValueError('PROJECT_MISMATCH')
        return deepcopy(self.approved)


class _LocalDispatcher:
    def __init__(self, approved, verification, expected, principal, stage_hook):
        self.approved, self.verification, self.expected = approved, verification, expected
        self.principal, self.stage_hook = principal, stage_hook
        self.outputs = {}
        self.function_calls = []

    def dispatch(self, agent, payload):
        if self.stage_hook:
            self.stage_hook(agent)
        if agent == 'verification':
            self.function_calls.append('integration.verification_actual.verify_actual_estimate')
            output = verify_actual_estimate(**self.verification)
            passed = output['diagnostic_status'] == 'PASS'
        elif agent == 'negotiator':
            self.function_calls.append('integration.negotiator_handoff.prepare_negotiator_handoff')
            output = prepare_negotiator_handoff(**{k: self.approved[k] for k in ('project', 'estimate', 'approval')},
                                                expected_target=self.expected)
            passed = output['state'] == 'PREPARED_READ_ONLY'
        elif agent == 'finance':
            self.function_calls.append('integration.finance_handoff.prepare_finance_handoff')
            output = prepare_finance_handoff(self.approved, self.principal)
            passed = output['status'] == 'CANDIDATE_ONLY'
        else:
            raise ValueError('UNSUPPORTED_STAGE')
        self.outputs[agent] = output
        return {'status': 'REVIEW_REQUIRED' if passed else 'BLOCKED',
                'scope': 'LOCAL_READ_ONLY_DIAGNOSTIC', 'output': output}


def run_final_readonly_flow(*, approved, verification_bundle, expected_target,
                            principal, historical_receipts, offline_records,
                            stage_hook=None):
    """Inputs are trusted host snapshots; stage_hook supports local fault tests.

    historical_receipts and offline_records are retained references, never
    counted as execution or used as approval. No API, DB or file writes.
    """
    result = dict(state='BLOCKED', execution_enabled=False, customer_acceptance=False,
                  writes_authorized=False, business_api_calls=0,
                  pm_mode='integration_fixture', live_pm_workflow_supported=False,
                  input_mode='HOST_FETCHED_SNAPSHOT_REPLAY_NO_FRESH_HTTP', function_calls=[],
                  historical_stages=deepcopy(historical_receipts),
                  offline_prior_results=deepcopy(offline_records), stages={}, pm_record=None)
    try:
        approved, verification_bundle = deepcopy(approved), deepcopy(verification_bundle)
        pid = approved['project']['project_id']
        principal.require(pid, 'read')
        principal.require(pid, 'run')
        if approved['estimate'] != verification_bundle['estimate']:
            raise ValueError('VERIFICATION_SNAPSHOT_MISMATCH')
        for key in ('project_id', 'document_version_id', 'target_id', 'target_version', 'content_hash', 'validation_id'):
            if expected_target[key] != verification_bundle['expected_target'][key]:
                raise ValueError('EXPECTED_TARGET_MISMATCH')
        for stage in ('communication', 'producer', 'estimator'):
            if historical_receipts[stage].get('scope') != 'PRIOR_ACTUAL_RECEIPT_REUSED' or historical_receipts[stage].get('new_execution') is not False:
                raise ValueError('HISTORICAL_SCOPE_REQUIRED')
        dispatcher = _LocalDispatcher(approved, verification_bundle, expected_target, principal, stage_hook)
        pm = PMOrchestrator(_SnapshotReader(approved), dispatcher, principal, mode='integration_fixture')
        record = pm._record(pid)
        event = dict(event_id='readonly-' + canonical_hash(approved)[:24], kind='readonly_post_approval_bridge',
                     snapshot_id='snapshot-' + canonical_hash(approved)[:24],
                     project_id=pid, project_revision=approved['project']['revision'])
        try:
            for agent in ('verification', 'negotiator', 'finance'):
                pm._dispatch(record, event, agent, canonical_hash([agent, expected_target]),
                             {'scope': 'LOCAL_READ_ONLY_DIAGNOSTIC'})
            result['state'] = 'REVIEW_REQUIRED'
        except GateError as exc:
            result['blocking_reason'] = str(exc)
            pm._wait(record, event, 'outcome_unknown' if str(exc) == 'DISPATCH_OUTCOME_UNKNOWN' else 'blocked',
                     str(exc), 'inspect evidence; no automatic retry')
        result.update(stages=dispatcher.outputs, pm_record=pm.snapshot(pid), function_calls=dispatcher.function_calls)
    except Exception as exc:
        result['blocking_reason'] = str(exc) if isinstance(exc, ValueError) else 'INPUT_OR_AUTHORIZATION_INVALID'
    return result
