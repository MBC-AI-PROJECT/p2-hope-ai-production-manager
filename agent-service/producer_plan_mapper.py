"""Pure Producer mapping and conservative PM/Harness handoff checks.

No credentials, HTTP, database, approvals or state transitions. Candidate checks
are not Backend authorization or financial/evidence validation.
"""
from copy import deepcopy
from pathlib import Path

from communication_agent import AgentError, read_json, validate
from jsonschema.exceptions import ValidationError

REFERENCES = Path(__file__).resolve().parent / 'producer_references'


class PlanValidationError(ValueError):
    """Local validation failure; not a new shared API error code."""


def require(condition, reason):
    if not condition:
        raise PlanValidationError(reason)


def revision(value, *, zero=False):
    require(type(value) is int and (0 if zero else 1) <= value <= 2147483647,
            'A strict integer revision/version is required')


class PlanMapper:
    def __init__(self):
        self.api = read_json(REFERENCES / 'openapi-v0.8-candidate.json')
        self.producer_schema = read_json(REFERENCES / 'producer-original.json')['schemas']

    @staticmethod
    def _validate(value, schema, ref):
        try:
            validate(value, schema, ref)
        except (ValidationError, AgentError, TypeError, ValueError) as exc:
            raise PlanValidationError('Schema validation failed: ' + ref) from exc

    def validate_api(self, value, name):
        self._validate(value, self.api, '#/components/schemas/' + name)

    def map_native(self, *, producer_input, producer_output, project_id,
                   project_revision, expected_plan_version, source_registry, snapshot_id):
        """Map validated native V0.1 data without deriving request state from a model.

        The caller supplies independently verified project/revision/version data.
        Only the explicitly marked demo/mock pathway is implemented in Phase B.
        """
        revision(project_revision)
        revision(expected_plan_version, zero=True)
        self._validate(producer_input, self.producer_schema, '#/$defs/ProducerInput')
        self._validate(producer_output, self.producer_schema, '#/$defs/ProducerOutput')
        context, project = producer_input['context'], producer_input['project']
        require(context['mode'] == 'demo' and context['transport'] == 'mock',
                'Only explicit offline demo/mock input is supported')
        for value in (context['expected_project_revision'], project['revision'], producer_output['project_revision']):
            revision(value)
            require(value == project_revision, 'Project revision mismatch')
        require(project_id == context['project_id'] == project['project_id'] == producer_output['project_id'],
                'Project identity mismatch')
        require(snapshot_id == context['snapshot_id'] == producer_output['snapshot_id'], 'Snapshot mismatch')
        require(source_registry == producer_input['source_registry'], 'Source registry substitution')
        require(producer_output['handoff']['can_submit_estimate'] is False, 'Native preview cannot authorize estimates')
        require(all(ref['origin'] in ('recorded_mock', 'constructed_mock', 'mock_kb') and
                    ref['review_status'] == 'mock_only' for ref in source_registry),
                'Mock evidence cannot be promoted to verified Backend evidence')
        registry = {ref['ref_id']: ref for ref in source_registry}
        require(len(registry) == len(source_registry), 'Duplicate source registry IDs')
        require(all(ref['project_id'] in (None, project_id) for ref in source_registry), 'Source project mismatch')

        def check_refs(node):
            if isinstance(node, dict):
                for key, value in node.items():
                    if key == 'source_refs':
                        require(set(value) <= registry.keys(), 'Unregistered source reference')
                    else:
                        check_refs(value)
            elif isinstance(node, list):
                for value in node:
                    check_refs(value)

        check_refs(producer_output)
        require(set(producer_output['evidence_ids']) <= {ref['chunk_id'] for ref in source_registry},
                'Unregistered evidence ID')
        request = dict(expected_project_revision=project_revision,
                       expected_plan_version=expected_plan_version,
                       producer_result=deepcopy(producer_output), source_refs=[],
                       source_registry=deepcopy(source_registry), source_email_ids=[], snapshot_id=snapshot_id)
        self.validate_api(request, 'SavePlan')
        return request

    def verify_saved(self, *, project_id, project_revision, save_request, save_response, detail_response):
        """Validate receipt/detail linkage without asserting a Backend hash algorithm."""
        revision(project_revision)
        self.validate_api(save_request, 'SavePlan')
        self.validate_api(save_response, 'Success_PlanReceipt_')
        self.validate_api(detail_response, 'Success_PlanDetail_')
        saved, detail = save_response['data'], detail_response['data']
        revision(saved['version'])
        revision(detail['version'])
        revision(detail['input_project_revision'])
        revision(save_request['expected_project_revision'])
        revision(save_request['expected_plan_version'], zero=True)
        for key in ('plan_id', 'plan_version_id', 'version', 'content_hash'):
            require(saved[key] == detail[key], 'Saved plan linkage mismatch: ' + key)
        require(detail['project_id'] == project_id, 'Saved plan belongs to another project')
        require(detail['input_project_revision'] == project_revision == save_request['expected_project_revision'],
                'Project revision changed')
        require(detail['input_current'] is True, 'Plan input is not current')
        require(saved['version'] == save_request['expected_plan_version'] + 1, 'Unexpected saved version')
        require(detail['snapshot_id'] == save_request['snapshot_id'], 'Saved snapshot mismatch')
        require(detail['producer_result'] == save_request['producer_result'], 'Stored Producer output changed')
        if 'result_version' in save_request['producer_result']:
            require(detail['source_registry'] == save_request['source_registry'], 'Stored registry changed')
        return deepcopy(detail)

    def transition_candidate(self, *, project_id, project_revision, latest_plan_version_id,
                             save_request, save_response, detail_response, review_response, reason):
        """Return a B29 request candidate, never send it or approve the plan.

        latest_plan_version_id must be supplied by a trusted host read. The offline
        fixture test supplies a synthetic host observation, not a new wire field.
        ReviewReceipt has no project/hash: linkage is verified through PlanDetail.
        """
        detail = self.verify_saved(project_id=project_id, project_revision=project_revision,
                                   save_request=save_request, save_response=save_response,
                                   detail_response=detail_response)
        require(latest_plan_version_id is not None and latest_plan_version_id == detail['plan_version_id'],
                'Latest plan version is unknown or changed')
        result = detail['producer_result']
        require(result.get('schema_version') == 'p0-synthetic-candidate', 'Native previews remain REVIEW_REQUIRED')
        require(result.get('decision') == 'GO' and not result.get('blockers'), 'Producer plan requires review')
        require(result.get('can_submit_estimate') is False, 'Producer cannot self-authorize estimates')
        require(review_response is not None and detail['review'] is not None, 'External human review is required')
        self.validate_api(review_response, 'Success_ReviewReceipt_')
        review, stored = review_response['data'], detail['review']
        for key in ('review_id', 'plan_version_id', 'selected_option_id', 'decision'):
            require(review[key] == stored[key], 'Human review linkage mismatch: ' + key)
        require(review['plan_version_id'] == detail['plan_version_id'], 'Review is for another plan version')
        require(review['decision'] == 'accepted', 'Human review was not accepted')
        require(bool(stored['reason'].strip()) and bool(stored['reviewed_by']), 'Human review metadata is missing')
        options = [option for option in result['options'] if option['option_id'] == review['selected_option_id']]
        require(len(options) == 1, 'Selected option missing or ambiguous')
        require(all(options[0][key] == 'not_required' for key in ('contingency', 'producer_fee')),
                'Cost policy requires review')
        # Binding to stored evidence only. Live evidence validity remains Backend-owned.
        stored_refs = [{key: ref[key] for key in ('ref_id', 'claim_path', 'kind', 'target_id')}
                       for ref in detail['source_refs']]
        require(stored_refs == save_request['source_refs'], 'Stored evidence linkage changed')
        require(not detail.get('source_registry'), 'Synthetic candidate cannot adopt native mock registry')
        candidate = dict(expected_revision=project_revision, to_status='estimating', reason=reason,
                         plan_version_id=detail['plan_version_id'], plan_review_id=review['review_id'])
        self.validate_api(candidate, 'ProjectTransition')
        return candidate
