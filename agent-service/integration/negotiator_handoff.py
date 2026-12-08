"""Read-only internal approval handoff. Not a customer response or permission.

The host supplies authenticated, fresh DTOs. Metadata cannot authenticate them.
Existing Negotiator remains synthetic/offline; this module never feeds actual
customer records into its fixture trust anchor.
"""


def prepare_negotiator_handoff(*, project, estimate, approval, expected_target):
    result = dict(state='BLOCKED', blocking_reasons=[], customer_acceptance=False,
                  execution_enabled=False, writes_authorized=False,
                  actual_customer_response=None, handoff=None)
    try:
        for key in ('project_id', 'document_version_id', 'target_id', 'target_version', 'content_hash'):
            if (type(estimate[key]) is not type(expected_target[key]) or
                    estimate[key] != expected_target[key] or approval[key] != estimate[key]):
                raise ValueError('APPROVED_ESTIMATE_BINDING_MISMATCH')
        if (approval['approval_id'] != expected_target['approval_id'] or
                approval['validation_id'] != expected_target['validation_id'] or
                approval['approval_status'] != 'approved' or not approval['approved_by'] or
                not approval['approved_at'] or approval['target_type'] != 'ESTIMATE'):
            raise ValueError('HUMAN_APPROVAL_REQUIRED')
        if (project['project_id'] != estimate['project_id'] or
                project['revision'] != expected_target['project_revision'] or
                project['status'] != 'estimating'):
            raise ValueError('STALE_PROJECT_OR_STATUS')
        if estimate['target_type'] != 'ESTIMATE' or estimate['materialization_status'] != 'ready':
            raise ValueError('ESTIMATE_NOT_READY')
        result.update(state='PREPARED_READ_ONLY', handoff={
            'project_id': project['project_id'], 'project_revision': project['revision'],
            'estimate_reference': {k: estimate[k] for k in ('document_version_id', 'target_id', 'target_version', 'content_hash')},
            'internal_approval_id': approval['approval_id'],
            'validation_id': approval['validation_id'], 'total_krw': estimate['total_krw'],
            'next_step': 'WAIT_FOR_AUTHENTIC_CUSTOMER_RESPONSE_AND_HUMAN_REVIEW',
            'negotiator_mode': 'offline_synthetic_tests_only'})
    except (KeyError, TypeError):
        result['blocking_reasons'] = ['MISSING_OR_INVALID_INPUT']
    except ValueError as exc:
        result['blocking_reasons'] = [str(exc)]
    return result
