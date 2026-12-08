"""Read-only V0.14 candidate handoff; never upgrades a Native Producer preview.

Inputs must be independently fetched by a trusted host. Equality checks bind
receipts, not authenticate them. Backend remains responsible for authorization,
evidence freshness, canonical hashes, policy exclusions and estimate arithmetic.
The original Estimator producer_output path remains UNRESOLVED_POLICY. This
adapter supports only Backend's reviewed p0-synthetic-candidate basket, reusing
Native policy/rate/wire validators without fabricating schedule or human_fixture.
"""
from copy import deepcopy
from hashlib import sha256
import json

from producer_plan_mapper import PlanMapper, PlanValidationError
from estimator.contracts import ContractError, validate_wire
from estimator.workflow import check_policy, check_rates
from .contracts import IntegrationError, require


def _data(value):
    return value['data'] if 'data' in value else value


def map_business_handoff(*, save_request, save_response, detail_response,
                         review_request, review_response, transition,
                         current_project, selected_option_id, estimator_inputs,
                         rates_response, latest_plan_version_id):
    """Return a validated B14 request, or raise IntegrationError fail-closed.

    transition={request,before,response}; current_project is a fresh B03 data
    object or response. estimator_inputs contains pricing_date, fee_bps, tax_bps,
    evidence_ids only. review_request is the independently recorded human request
    (needed because fetched ReviewReceipt omits hash/revision/exclusion reasons).
    No calls, prices, financial totals, synthetic review identities or IDs minted.
    """
    try:
        require(selected_option_id in ('A', 'B'), 'HUMAN_OPTION_REQUIRED')
        detail = detail_response['data']
        result = detail['producer_result']
        require(result.get('schema_version') == 'p0-synthetic-candidate',
                'PRODUCER_PREVIEW_MUST_REMAIN_UNAPPROVED')
        before, after = _data(transition['before']), _data(transition['response'])
        current = _data(current_project)
        pid, revision = detail['project_id'], detail['input_project_revision']
        mapper = PlanMapper()
        candidate = mapper.transition_candidate(project_id=pid, project_revision=revision,
            latest_plan_version_id=latest_plan_version_id, save_request=save_request,
            save_response=save_response, detail_response=detail_response,
            review_response=review_response, reason=transition['request']['reason'])
        require(candidate == transition['request'], 'B29_REQUEST_BINDING_INVALID')
        mapper.validate_api(review_request, 'ReviewPlan')
        review = review_response['data']
        require(review_request['expected_project_revision'] == revision and
                review_request['content_hash'] == detail['content_hash'] and
                review_request['selected_option_id'] == selected_option_id == review['selected_option_id'] and
                review_request['decision'] == 'accepted' and
                review_request['reason'] == detail['review']['reason'], 'HUMAN_REVIEW_BINDING_INVALID')
        exclusions = review_request.get('cost_exclusions')
        require(isinstance(exclusions, dict) and all(isinstance(exclusions.get(k), str) and
                exclusions[k].strip() for k in ('contingency', 'producer_fee')), 'COST_EXCLUSIONS_REQUIRED')
        for project in (before, after, current):
            require(project['project_id'] == pid and project.get('synthetic') is True,
                    'PROJECT_BINDING_INVALID')
            require(type(project['revision']) is int, 'REVISION_INVALID')
        require(before['status'] == 'planning' and before['revision'] == revision and
                after['status'] == current['status'] == 'estimating' and
                after['revision'] == current['revision'] == revision + 1,
                'B29_CURRENT_STATE_INVALID')
        require(before['requirements'] == after['requirements'] == current['requirements'],
                'PROJECT_REQUIREMENTS_CHANGED')
        require(after == current, 'CURRENT_PROJECT_CHANGED')
        refs = detail['source_refs']
        require(refs and len({r['ref_id'] for r in refs}) == len(refs), 'EVIDENCE_BINDING_INVALID')
        require(set(result['source_refs']) == {r['ref_id'] for r in refs}, 'EVIDENCE_BINDING_INVALID')
        options = result['options']
        require(len({o['option_id'] for o in options}) == len(options), 'OPTION_BINDING_INVALID')
        for index, option in enumerate(options):
            for item_index, _ in enumerate(option['items']):
                require(any(r['claim_path'] == f'/options/{index}/items/{item_index}' for r in refs),
                        'EVIDENCE_COVERAGE_MISSING')
        require(all(r['kind'] != 'project' or r['target_id'] == pid for r in refs),
                'EVIDENCE_PROJECT_MISMATCH')
        require(set(estimator_inputs) == {'pricing_date', 'fee_bps', 'tax_bps', 'evidence_ids'},
                'ESTIMATOR_POLICY_INPUT_INVALID')
        policy = deepcopy(estimator_inputs)
        check_policy(policy)
        option = next(o for o in options if o['option_id'] == selected_option_id)
        records = rates_response['data']['items']
        native_items = []
        for index, item in enumerate(option['items']):
            rate = next((r for r in records if (r['rate_id'], r['rate_version']) ==
                         (item['rate_id'], item['rate_version'])), None)
            require(rate is not None, 'RATE_INVALID')
            native_items.append((rate['kind'], {'item_ref': str(index), 'rate_ref': {
                'rate_id': item['rate_id'], 'rate_version': item['rate_version'],
                'as_of': policy['pricing_date'], 'unit': rate['unit']}}))
        check_rates(policy, native_items, rates_response)
        body = {k: deepcopy(policy[k]) for k in ('fee_bps', 'tax_bps', 'evidence_ids')}
        body['items'] = deepcopy(option['items'])
        validate_wire('B14', body)
        context = {'plan_id': detail['plan_id'], 'plan_version_id': detail['plan_version_id'],
            'plan_version': detail['version'], 'project_id': pid,
            'project_revision': current['revision'], 'snapshot_id': detail['snapshot_id'],
            'selected_option_id': selected_option_id, 'saved_plan': deepcopy(result),
            'review': deepcopy(detail['review']), 'policy': policy}
        # Separate local audit digest, never mislabeled Native review_hash or Backend hash.
        digest = sha256(json.dumps(context, ensure_ascii=False, sort_keys=True,
                                  separators=(',', ':'), allow_nan=False).encode()).hexdigest()
        return {'validated': True, 'operation': 'B14', 'project_id': pid,
            'request': body, 'context': context, 'gate': {
                'backend_content_hash': detail['content_hash'], 'adapter_context_hash': digest,
                'estimator_review_hash': None, 'review_id': review['review_id'],
                'plan_version_id': detail['plan_version_id'], 'selected_option_id': selected_option_id,
                'snapshot_id': detail['snapshot_id'], 'before_revision': revision,
                'after_revision': current['revision']}, 'can_submit_estimate': False,
            'limitations': [
                'Native ProducerOutput remains UNRESOLVED_POLICY and Backend preview_review_required.',
                'Candidate omits crew/equipment/post_production task structure, schedule, work_dates, '
                'deliverable_spec, risks, and equipment confirmations; no full Native Estimator context is fabricated.',
                'Native check_review requires human_fixture; external Backend review binding is used instead.',
                'Policy supports pinned synthetic December 2026 POL-01 only; no general pricing-policy resolution.',
                'Host must fetch authentic latest receipts; Backend revalidates evidence, exclusions and B29 at B14.']}
    except IntegrationError:
        raise
    except ContractError as exc:
        raise IntegrationError(exc.code) from None
    except (PlanValidationError, KeyError, TypeError, ValueError, StopIteration):
        raise IntegrationError('BUSINESS_HANDOFF_INVALID') from None
