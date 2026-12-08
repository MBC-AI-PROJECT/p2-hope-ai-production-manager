from copy import deepcopy
import unittest
from agent_runtime import Principal
from pm_orchestrator.adapters import MockBackendAdapter, MockDispatcher
from pm_orchestrator.contracts import fixture, fingerprint
from pm_orchestrator.orchestrator import PMOrchestrator
from integration.host import fixture_input


class ResultsDispatcher:
    def __init__(self, status='ACCEPTED'):
        self.status, self.calls = status, []
    def dispatch(self, agent, payload):
        self.calls.append((agent, deepcopy(payload)))
        return {'status': self.status}


def setup(status='ACCEPTED'):
    inp = fixture_input();p = deepcopy(inp['project']);p.pop('contract');p.pop('contract_id')
    be = MockBackendAdapter({'project': p, 'snapshot_id': inp['context']['snapshot_id'],
        'source_refs': [inp['emails'][0]['email_id']], 'current_plan_version_id': None})
    d = ResultsDispatcher(status)
    pm = PMOrchestrator(be, d, Principal('fixture-pm', {p['project_id']}, {'read', 'run'}), mode='integration_fixture')
    event = {'project_id': p['project_id'], 'project_revision': p['revision'],
             'snapshot_id': be.current['snapshot_id'], 'event_id': 'event', 'kind': 'inquiry'}
    return pm, be, d, event


def reviewed(option):
    official = fixture('plan_expected.json')
    before = deepcopy(fixture('b29_success_synthetic.json')['response']['data'])
    before.update(status='planning', revision=1)
    snapshot = {'project': before, 'snapshot_id': 'SYNTH-SNAPSHOT',
                'source_refs': ['SYNTH-INQUIRY'], 'current_plan_version_id': None}
    be = MockBackendAdapter(snapshot)
    be.plan = deepcopy(official['detail']['data'])
    be.plan['review']['selected_option_id'] = option
    be.current['current_plan_version_id'] = be.plan['plan_version_id']
    be.review_binding = {'project_id': 'PRJ-003', 'project_revision': 1,
        'plan_version_id': be.plan['plan_version_id'], 'review_id': be.plan['review']['review_id'],
        'selected_option_id': option, 'decision': 'accepted', 'content_hash': be.plan['content_hash'],
        'input_fingerprint': fingerprint(be.current)}
    response = fixture('b29_success_synthetic.json')['response']
    be.transition = {'operation': 'B29', 'method': 'POST', 'path': '/api/v1/projects/PRJ-003/transitions',
        'project_id': 'PRJ-003', 'request_id': response['meta']['request_id'],
        'request': deepcopy(official['transition_request']), 'before': deepcopy(before),
        'response': response, 'result_ref': 'SYNTH-B29-RESULT'}
    be.current['project'] = deepcopy(response['data'])
    d = ResultsDispatcher('DONE')
    pm = PMOrchestrator(be, d, Principal('fixture-pm', {'PRJ-003'}, {'read', 'run'}), mode='integration_fixture')
    event = {'kind': 'b29_result', 'event_id': 'review', 'project_id': 'PRJ-003',
             'project_revision': 2, 'snapshot_id': 'SYNTH-SNAPSHOT', 'result_ref': 'SYNTH-B29-RESULT'}
    return pm, be, d, event


class PMTests(unittest.TestCase):
    def test_explicit_interface_and_mock_default(self):
        pm, be, d, event = setup()
        with self.assertRaisesRegex(ValueError, 'OFFLINE_MOCK_REQUIRED'):
            PMOrchestrator(be, d, pm.principal)
        with self.assertRaisesRegex(ValueError, 'LIVE_MODE_NOT_APPROVED'):
            PMOrchestrator(be, d, pm.principal, mode='http')
        PMOrchestrator(be, MockDispatcher(), pm.principal)

    def test_received_is_not_done_and_no_duplicate_assignment(self):
        pm, be, d, event = setup()
        result = pm.handle(event)
        self.assertEqual(list(pm.assignments.values()), ['accepted'])
        pm.handle({**event, 'event_id': 'second'})
        self.assertEqual(len(d.calls), 1)
        self.assertNotIn('completed_handoff', result)

    def test_unknown_is_preserved_and_not_redispatched(self):
        pm, be, d, event = setup('OUTCOME_UNKNOWN')
        first = pm.handle(event)
        self.assertEqual(first['status'], 'outcome_unknown')
        second = pm.handle({**event, 'event_id': 'another'})
        self.assertEqual(second['status'], 'outcome_unknown')
        self.assertEqual(len(d.calls), 1)

    def test_review_state_not_regressed(self):
        pm, be, d, event = setup('REVIEW_REQUIRED')
        first = pm.handle(event)
        self.assertEqual(first['status'], 'waiting_review')
        second = pm.handle({**event, 'event_id': 'repeat-intake'})
        self.assertEqual(second['status'], 'waiting_review')
        self.assertEqual(len(d.calls), 1)

    def test_human_option_a_and_b_propagated(self):
        for option in ('A', 'B'):
            pm, be, d, event = reviewed(option)
            result = pm.handle(event)
            self.assertEqual(result['status'], 'handed_off', result.get('reason'))
            self.assertEqual(d.calls[0][1]['selected_option_id'], option)
            self.assertEqual(result['completed_handoff']['selected_option_id'], option)

    def test_missing_review_and_b29_blocked(self):
        for field in ('plan', 'transition'):
            pm, be, d, event = reviewed('A')
            setattr(be, field, None)
            self.assertEqual(pm.handle(event)['status'], 'blocked')
            self.assertEqual(d.calls, [])

    def test_terminal_state_preserved(self):
        pm, be, d, event = reviewed('A')
        first = pm.handle(event)
        second = pm.handle({**event, 'kind': 'cancel', 'event_id': 'late'})
        self.assertEqual(second['completed_handoff'], first['completed_handoff'])
        self.assertEqual(second['status'], 'handed_off')
        self.assertEqual(len(d.calls), 1)
