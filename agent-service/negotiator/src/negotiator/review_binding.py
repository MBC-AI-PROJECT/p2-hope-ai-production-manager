"""검증된 분석과 Context에서 검토 대상을 투영한다. Review를 발급하지 않는다."""
from copy import deepcopy
from .canonical_hash import canonical_hash
from .schema_validation import validate


def subject_hash(output):
    subject = {k: output[k] for k in
               ('classification','change_assessments','impacts','strategies','questions','issues')}
    subject['handoff_steps'] = output['handoff']['steps'] if output['handoff'] else []
    return canonical_hash('proposal', subject)


def build_binding(request, bundle, output):
    def refs(kind):
        return [dict(ref_id=r['ref_id'], record_hash=canonical_hash('record',
                     {k:v for k,v in r.items() if k!='record_hash'}), pointer='/data')
                for r in bundle['supporting_records'] if r['kind']==kind]
    trace = request['trace']
    binding = dict(schema_version='negotiator.review-binding.v0.2',
        project_id=trace['project_id'], project_revision=trace['project_revision'],
        latest_estimate=trace['baseline_estimate'], latest_plan=trace['baseline_plan'],
        response_event_id=trace['response_event_id'], response_body_hash=request['response']['body_hash'],
        absence_observation_ref=request['response']['observation_ref'], context_bundle=request['context_bundle'],
        evidence_refs=refs('reply_evidence'), delivery_refs=refs('delivery_proof'),
        approval_refs=refs('approval_proof'), validation_refs=refs('validation_proof'),
        condition_refs=refs('condition_record'), policy_refs=refs('policy'),
        unresolved_condition_ids=output['classification']['unresolved_condition_ids'],
        reference_manifest=request['reference_manifest'], ruleset_version=request['ruleset_version'],
        prompt_version=request['prompt_version'], review_subject_hash=subject_hash(output))
    validate('review-binding', binding)
    return deepcopy(binding)
