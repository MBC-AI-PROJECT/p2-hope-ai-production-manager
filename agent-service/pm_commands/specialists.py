"""Closed dispatch to existing native agents with host-supplied, project-bound inputs.
No automatic fixture selection, approval manufacture, DB journal or business write.
"""
from copy import deepcopy
from pathlib import Path
import json
from agent_runtime import ServiceError

TASKS = {'prepare_production_plan', 'prepare_preliminary_estimate', 'analyze_client_response',
         'verify_estimate', 'check_finance_conditions'}

class SpecialistDispatcher:
    def __init__(self, bundles=None):
        self.bundles = deepcopy(bundles or {})

    async def execute(self, task, context, principal, key):
        principal.require(context['project_id'], 'run')
        bundle = self.bundles.get((context['project_id'], task))
        if bundle is None:
            raise ServiceError('SPECIALIST_CONTEXT_NOT_CONNECTED', 409)
        if bundle['project_id'] != context['project_id'] or bundle['revision'] != context['revision']:
            raise ServiceError('SPECIALIST_CONTEXT_STALE', 409)
        payload = deepcopy(bundle['payload'])
        # The outer binding never licenses mixing a second project's embedded DTOs.
        def check(value):
            if isinstance(value, dict):
                for name, item in value.items():
                    if name == 'project_id' and item != context['project_id'] and not (item is None and value.get('scope') == 'shared'):
                        raise ServiceError('SPECIALIST_PROJECT_MISMATCH', 403)
                    if name == 'project_revision' and item != context['revision']:
                        raise ServiceError('SPECIALIST_CONTEXT_STALE', 409)
                    check(item)
            elif isinstance(value, list):
                for item in value: check(item)
        check(payload)
        for field in ('request_json', 'context_json'):
            if field in payload:
                check(json.loads(payload[field]))
        if task == 'prepare_production_plan':
            from integration.native import NativeAdapter
            if payload['input']['project'] != context['project_snapshot']:
                raise ServiceError('PRODUCER_SNAPSHOT_MISMATCH', 409)
            result = await NativeAdapter('producer').producer(payload)
            passed = result.get('status') == 'PASS' and result.get('output', {}).get('decision') == 'GO'
            entry = 'ProducerRuntime.run'
        elif task == 'prepare_preliminary_estimate':
            from integration.extended_native import run_estimator
            result = run_estimator({**payload, 'key': key})
            passed = result['result']['status'] == 'MOCK_DRAFT_READY'
            entry = 'Estimator.run'
        elif task == 'analyze_client_response':
            from negotiator.negotiation_engine import analyze_offline
            # source_root comes from trusted application code, never JSON.
            payload.pop('source_root', None)
            result = analyze_offline(**payload, source_root=Path(__file__).resolve().parents[1] / 'negotiator' / 'references', diagnostic_id=key)
            passed = result['outcome'] != 'BLOCKED'
            entry = 'negotiator.negotiation_engine.analyze_offline'
        elif task == 'verify_estimate':
            from integration.verification_actual import verify_actual_estimate
            result = verify_actual_estimate(**payload)
            passed = result['diagnostic_status'] == 'PASS'
            entry = 'integration.verification_actual.verify_actual_estimate'
        elif task == 'check_finance_conditions':
            from integration.finance_handoff import prepare_finance_handoff
            result = prepare_finance_handoff(payload, principal)
            passed = result.get('status') == 'CANDIDATE_ONLY'
            entry = 'integration.finance_handoff.prepare_finance_handoff'
        else:
            raise ServiceError('TASK_NOT_CONNECTED', 409)
        return {'status': 'REVIEW_REQUIRED' if passed else 'BLOCKED',
            'source': 'offline_specialist', 'native_entry': entry, 'native_result': result,
            'human_review_required': True, 'business_execution': False,
            'document_refs': [], 'stop_reason': 'HUMAN_REVIEW_REQUIRED' if passed else 'SPECIALIST_GATE_BLOCKED'}
