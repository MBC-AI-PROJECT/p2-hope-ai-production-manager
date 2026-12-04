"""Completed handoff is immutable; a new workflow requires an agreed resume contract."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from contextlib import ExitStack
from pm_orchestrator.scenarios import successful_review, build, event


class FinalStateTests(unittest.TestCase):
    def setUp(self):
        self.io_attempts = []
        def forbidden(*args, **kwargs):
            self.io_attempts.append('IO_ATTEMPT')
            raise AssertionError('OFFLINE_IO_FORBIDDEN')
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        for name in ('socket.socket.connect', 'socket.socket.connect_ex', 'socket.create_connection',
                     'socket.getaddrinfo', 'subprocess.Popen', 'sqlite3.connect'):
            self.stack.enter_context(patch(name, side_effect=forbidden))
        self.pm, self.be, self.d = successful_review()
        self.review = event('human_review', self.be)
        self.pm.handle(self.review)
        self.success = event('b29_result', self.be)
        self.done = self.pm.handle(self.success)

    def tearDown(self):
        self.assertEqual(self.io_attempts, [])

    def check(self, e, code):
        before = deepcopy(self.be.current)
        state = self.pm.handle(e)
        self.assertEqual(state['status'], 'handed_off')
        self.assertEqual(state['next_action'], self.done['next_action'])
        self.assertEqual(state['plan'], self.done['plan'])
        self.assertEqual(self.d.counts()['estimator'], 1)
        self.assertEqual(self.be.current, before)
        self.assertEqual(state['events'][-1]['result_code'], code)
        return state

    def test_same_review_event(self):
        self.check(self.review, 'EVENT_DUPLICATE')

    def test_same_review_new_event_id(self):
        self.check(event('human_review', self.be), 'COMPLETED_HANDOFF_EVENT_IGNORED')

    def test_old_plan_review(self):
        self.be.plan['plan_version_id'] = 'OLD-PLAN'
        self.be.plan['review']['plan_version_id'] = 'OLD-PLAN'
        self.check(event('human_review', self.be), 'COMPLETED_HANDOFF_EVENT_IGNORED')

    def test_success_replay(self):
        self.check(self.success, 'EVENT_DUPLICATE')
        self.check(event('b29_result', self.be), 'COMPLETED_HANDOFF_EVENT_IGNORED')

    def test_late_b29_failure(self):
        self.be.transition['response'] = {'error': {'code': 'CONFLICT'}}
        self.check(event('b29_result', self.be), 'COMPLETED_HANDOFF_EVENT_IGNORED')

    def test_stale_event(self):
        self.check(dict(event('human_review', self.be), project_revision=1,
                        snapshot_id='OLD-SNAPSHOT'), 'COMPLETED_HANDOFF_EVENT_IGNORED')

    def test_event_id_conflict(self):
        self.check(dict(self.success, result_ref='OTHER'), 'EVENT_ID_CONFLICT')

    def test_new_plan_requires_review(self):
        self.be.current['current_plan_version_id'] = 'NEW-PLAN'
        state = self.check(event('human_review', self.be), 'NEW_WORK_RESUME_REVIEW_REQUIRED')
        self.assertEqual(state['events'][-1]['observed_plan_version_id'], 'NEW-PLAN')
        self.assertTrue(state['events'][-1]['resume_review_required'])

    def test_changed_requirements_require_review(self):
        self.be.current['project']['requirements']['shoot_date'] = '2026-12-20'
        state = self.check(event('inquiry', self.be), 'NEW_WORK_RESUME_REVIEW_REQUIRED')
        self.assertTrue(state['events'][-1]['resume_review_required'])

    def test_backend_read_failure_preserves_completion(self):
        with patch.object(self.be, 'read', side_effect=RuntimeError('offline failure')):
            self.check(event('human_review', self.be), 'ADAPTER_OR_INTERNAL_ERROR')

    def test_no_completion_marker_on_unknown_dispatch(self):
        pm, be, d = successful_review()
        d.fail_agent = 'estimator'
        state = pm.handle(event('b29_result', be))
        self.assertEqual(state['status'], 'blocked')
        self.assertNotIn('completed_handoff', state)

    def test_normal_new_work_unchanged(self):
        pm, be, d = build()
        state = pm.handle(event('inquiry', be))
        self.assertEqual(state['status'], 'waiting_producer')
        self.assertEqual(d.counts()['producer'], 1)


if __name__ == '__main__':
    unittest.main()
