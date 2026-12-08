"""Display-only Agent Workspace projection; no approval or execution endpoint."""
from copy import deepcopy


def workspace_view(result):
    first = result.get('chain_a', result)
    estimated = result.get('estimator', {}).get('result', {})
    document = (estimated.get('response') or {}).get('data', {})
    return {
        'schema_version': 'integration-workspace-0.1',
        'mode': 'offline_synthetic',
        'state': result['state'],
        'error_code': result.get('error'),
        'preview_state': first['state'],
        'selected_option_id': result.get('selected_option_id'),
        'context_boundary': result.get('context_boundary', 'PREVIEW_ONLY'),
        'document': {k: document.get(k) for k in
                     ('project_id', 'document_version_id', 'target_id', 'target_version', 'content_hash', 'total_krw')},
        'document_origin': 'BACKEND_RESPONSE_FIXTURE_NOT_LIVE_CALCULATION',
        'human_approval': {'approved': False, 'execution_enabled': False,
                           'backend_approval_id': None},
        'counts': deepcopy(result.get('counts', {})),
        'notice': 'Synthetic demonstration only. Producer Preview is not an approved plan. '
                  'Human authentication, Backend review and live business writes are not implemented.',
    }
