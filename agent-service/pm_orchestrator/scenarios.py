"""Synthetic test driver. Fixture injection is deliberately outside PM decisions."""
from copy import deepcopy
from uuid import uuid4
from agent_runtime import Principal
from .adapters import MockBackendAdapter, MockDispatcher
from .contracts import fixture, fingerprint
from .orchestrator import PMOrchestrator


def build(missing=False):
    p = deepcopy(fixture('b29_success_synthetic.json')['response']['data'])
    p.update(status='planning', revision=1)
    if missing:
        p['status'] = 'needs_info'
        p['requirements']['shoot_date'] = None
        p['requirements']['missing_fields'] = ['shoot_date']
    snapshot = {'project': p, 'snapshot_id': 'SYNTH-MISSING' if missing else 'SYNTH-SNAPSHOT',
                'source_refs': ['SYNTH-INQUIRY'], 'current_plan_version_id': None}
    be = MockBackendAdapter(snapshot)
    d = MockDispatcher()
    pm = PMOrchestrator(be, d, Principal('SYNTH-PM', {'PRJ-003'}, {'read', 'run'}))
    return pm, be, d


def event(kind, be, event_id=None):
    return {'kind': kind, 'event_id': event_id or 'evt_' + uuid4().hex,
            'project_id': be.current['project']['project_id'],
            'project_revision': be.current['project']['revision'],
            'snapshot_id': be.current['snapshot_id'],
            'result_ref': be.transition['result_ref'] if be.transition else None}


def inject_review(be):
    official = fixture('plan_expected.json')
    be.plan = deepcopy(official['detail']['data'])
    be.current['current_plan_version_id'] = be.plan['plan_version_id']
    be.review_binding = {'project_id': 'PRJ-003', 'project_revision': 1,
                         'plan_version_id': be.plan['plan_version_id'],
                         'review_id': be.plan['review']['review_id'],
                         'selected_option_id': 'A', 'decision': 'accepted',
                         'content_hash': official['review']['request']['content_hash'],
                         'input_fingerprint': fingerprint(be.current)}


def inject_b29(be):
    official = fixture('plan_expected.json')
    response = fixture('b29_success_synthetic.json')['response']
    be.transition = {'operation': 'B29', 'method': 'POST',
                     'path': '/api/v1/projects/PRJ-003/transitions',
                     'project_id': 'PRJ-003', 'request_id': response['meta']['request_id'],
                     'request': deepcopy(official['transition_request']),
                     'before': deepcopy(be.current['project']), 'response': response,
                     'result_ref': 'SYNTH-B29-RESULT'}
    be.current['project'] = deepcopy(response['data'])


def successful_review():
    pm, be, d = build()
    inject_review(be)
    inject_b29(be)
    return pm, be, d


def official_cases():
    return fixture('producer_expected.json')['cases']


def official_setup(case):
    pm, be, d = build()
    # Preserve the official synthetic project identity of every fixture.
    pid = case['request']['producer_result'].get('project_id', 'PRJ-003')
    be.current['project']['project_id'] = pid
    be.current['snapshot_id'] = case['request']['snapshot_id']
    pm.principal = Principal('SYNTH-PM', {pid}, {'read', 'run'})
    be.producer_result = deepcopy(case)
    return pm, be, d


def negative_cases():
    def changed(be):
        be.current['project']['requirements']['shoot_date'] = '2026-12-11'
        be.current['project']['revision'] += 1
    def error(code):
        return lambda be: be.transition.update(response=deepcopy(fixture('plan_expected.json')['errors'][code]))
    return {
        'review_without_b29': lambda be: setattr(be, 'transition', None),
        'shoot_conditions_changed': changed,
        'other_project_review': lambda be: be.review_binding.update(project_id='OTHER'),
        'other_plan_review': lambda be: be.plan['review'].update(plan_version_id='OTHER'),
        'content_hash_mismatch': lambda be: be.review_binding.update(content_hash='0' * 64),
        'B29_REVIEW_REQUIRED': error('REVIEW_REQUIRED'),
        'B29_STALE_VERSION': error('STALE_VERSION'),
        'human_rejected': lambda be: be.plan['review'].update(decision='rejected', selected_option_id=None),
        'missing_review_record': lambda be: be.plan.update(review=None),
        'uncorrelated_success': lambda be: be.transition.update(request_id='OTHER'),
        'outdated_current_plan': lambda be: be.current.update(current_plan_version_id='NEW-PLAN'),
        'input_current_false': lambda be: be.plan.update(input_current=False),
        'wrong_transition_source': lambda be: be.transition['before'].update(status='needs_info'),
        'request_other_review': lambda be: be.transition['request'].update(plan_review_id='OTHER'),
        'wrong_revision_increment': lambda be: be.transition['response']['data'].update(revision=3),
        'wrong_response_project': lambda be: be.transition['response']['data'].update(project_id='OTHER'),
        'missing_reviewer': lambda be: be.plan['review'].pop('reviewed_by'),
        'option_B': lambda be: be.plan['review'].update(selected_option_id='B'),
        'changed_evidence': lambda be: be.current['source_refs'].append('NEW-EMAIL'),
        'changed_snapshot': lambda be: be.current.update(snapshot_id='NEW-SNAPSHOT'),
        'missing_response_metadata': lambda be: be.transition['response'].pop('meta'),
        'wrong_request_path': lambda be: be.transition.update(path='/wrong'),
    }


def run_scenarios():
    rows, logs = [], []
    def measure(name, pm, be, d, before, expected, note):
        counts = d.counts()
        actual = {k: counts[k] - before[k] for k in counts}
        state = pm.snapshot(be.current['project']['project_id'])
        wanted = ('waiting_clarification' if name in ('PM-01', 'PM-02-CLOSED') else
                  'waiting_producer' if name == 'PM-02' else
                  'waiting_review' if name == 'PM-03-SEQUENCE' or name.startswith(('P00-', 'P01-', 'P02-', 'P03-', 'P04-', 'P05-', 'P06-')) else
                  'waiting_transition' if name == 'PM-04-REVIEW-ONLY' else
                  'handed_off' if name == 'PM-04' else 'blocked')
        rows.append({'scenario': name, 'expected_new': expected, 'actual_new': actual,
                     'actual_cumulative': counts, 'reason': state['reason'], 'status': state['status'],
                     'note': note, 'expected_status': wanted, 'pass': actual == expected and state['status'] == wanted})
        logs.append({'scenario': name, 'run': state, 'dispatcher_calls': deepcopy(d.calls),
                     'backend_inputs': be.read(be.current['project']['project_id'])})
    zero = {'communication': 0, 'producer': 0, 'estimator': 0}
    pm, be, d = build(missing=True)
    e = event('inquiry', be)
    pm.handle(e); pm.handle(e); pm.handle(dict(e, event_id='inquiry-semantic-repeat'))
    measure('PM-01', pm, be, d, zero, dict(zero, communication=1), 'same and different event IDs')
    before = d.counts()
    pm.handle(event('review_closed', be))
    measure('PM-02-CLOSED', pm, be, d, before, zero, 'no answer, keep waiting')
    be.answer('2026-12-10')
    before = d.counts(); e = event('clarification', be)
    pm.handle(e); pm.handle(e); pm.handle(dict(e, event_id='answer-semantic-repeat'))
    measure('PM-02', pm, be, d, before, dict(zero, producer=1), 'updated snapshot revision 2')
    # Sequential 01->02->03 keeps the original project/revision and no receipt.
    be.producer_result = deepcopy(official_cases()[0])
    be.producer_result['request']['expected_project_revision'] = 2
    be.producer_result['request']['snapshot_id'] = be.current['snapshot_id']
    be.producer_result['request']['producer_result'].update(project_id='PRJ-003', project_revision=2,
                                                           snapshot_id=be.current['snapshot_id'])
    before = d.counts(); pm.handle(event('producer_result', be))
    measure('PM-03-SEQUENCE', pm, be, d, before, zero, 'P00-derived synthetic sequential input; original unchanged')
    for case in official_cases():
        pm, be, d = official_setup(case)
        pm.handle(event('producer_result', be))
        measure(case['case_id'], pm, be, d, zero, zero, 'official EXPECTED_MOCK; no server execution')
    # PM-04 is independent by requirement: the official example uses revision 1.
    pm, be, d = build()
    inject_review(be)
    pm.handle(event('human_review', be))
    measure('PM-04-REVIEW-ONLY', pm, be, d, zero, zero, 'review does not imply B29')
    inject_b29(be)
    e = event('b29_result', be)
    pm.handle(e); pm.handle(e); pm.handle(dict(e, event_id='b29-semantic-repeat'))
    measure('PM-04', pm, be, d, zero, dict(zero, estimator=1), 'independent synthetic B29 success')
    for name, mutate in negative_cases().items():
        pm, be, d = successful_review()
        mutate(be)
        pm.handle(event('b29_result', be))
        measure('PM-04-' + name, pm, be, d, zero, zero, 'negative regression')
    return rows, logs
