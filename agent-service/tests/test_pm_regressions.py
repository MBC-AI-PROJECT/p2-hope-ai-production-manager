"""Regression cases for the three pre-commit findings; baseline tests stay intact."""
from copy import deepcopy
from contextlib import ExitStack
import unittest
from unittest.mock import patch
from pm_orchestrator.scenarios import build, event, successful_review


class RegressionTests(unittest.TestCase):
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

    def tearDown(self):
        self.assertEqual(self.io_attempts, [])

    def waiting(self):
        pm, be, d = build(missing=True)
        pm.handle(event('inquiry', be))
        be.answer('2026-12-10')
        return pm, be, d

    def test_r1_inquiry_without_answer_cannot_resume(self):
        pm, be, d = self.waiting()
        be.clarification = None
        pm.handle(event('inquiry', be))
        pm.handle(event('inquiry', be))  # blocked status must retain the pending gate
        self.assertEqual(d.counts()['producer'], 0)

    def test_r1_valid_answer_via_inquiry_once(self):
        pm, be, d = self.waiting()
        pm.handle(event('inquiry', be))
        pm.handle(event('clarification', be))
        pm.handle(event('inquiry', be))
        self.assertEqual(d.counts()['producer'], 1)

    def test_r1_repetition_and_close_do_not_resolve(self):
        pm, be, d = build(missing=True)
        for kind in ('inquiry', 'review_closed', 'inquiry', 'review_closed'):
            pm.handle(event(kind, be))
        self.assertEqual(d.counts(), {'communication': 1, 'producer': 0, 'estimator': 0})
        self.assertEqual(pm.snapshot('PRJ-003')['status'], 'waiting_clarification')

    def test_r1_new_complete_inquiry_unaffected(self):
        pm, be, d = build()
        pm.handle(event('inquiry', be))
        self.assertEqual(d.counts()['producer'], 1)

    def test_r1_valid_answer_after_block_resumes(self):
        pm, be, d = self.waiting()
        saved = deepcopy(be.clarification)
        be.clarification = None
        pm.handle(event('inquiry', be))
        self.assertEqual(d.counts()['producer'], 0)
        be.clarification = saved
        pm.handle(event('clarification', be))
        self.assertEqual(d.counts()['producer'], 1)

    def test_r2_normal_reference_once(self):
        pm, be, d = successful_review()
        e = event('b29_result', be)
        pm.handle(e); pm.handle(e); pm.handle(dict(e, event_id='new-id'))
        self.assertEqual(d.counts()['estimator'], 1)
        self.assertEqual(d.calls[-1]['payload']['b29_result_ref'], 'SYNTH-B29-RESULT')

    def test_r2_other_result_reference(self):
        pm, be, d = successful_review()
        pm.handle(dict(event('b29_result', be), result_ref='OTHER-RESULT'))
        self.assertEqual(d.counts()['estimator'], 0)

    def test_r2_other_request_reference(self):
        pm, be, d = successful_review()
        be.transition['request_id'] = 'OTHER-REQUEST'
        pm.handle(event('b29_result', be))
        self.assertEqual(d.counts()['estimator'], 0)

    def test_r3_normal_event(self):
        pm, be, d = build(missing=True)
        pm.handle(event('inquiry', be))
        self.assertEqual(d.counts()['communication'], 1)

    def invalid_without_effects(self, value):
        for existing in (False, True):
            with self.subTest(existing_run=existing):
                pm, be, d = build(missing=True)
                if existing:
                    pm.handle(event('inquiry', be))
                before = (deepcopy(pm.runs), deepcopy(pm.seen), deepcopy(pm.assignments),
                          deepcopy(d.calls), deepcopy(be.reads), pm.snapshot('PRJ-003') if existing else None)
                result = pm.handle(value)
                self.assertEqual(result['status'], 'blocked')
                self.assertEqual(result['reason'], 'INVALID_INPUT')
                self.assertEqual(result['error']['code'], 'INVALID_INPUT')
                after = (pm.runs, pm.seen, pm.assignments, d.calls, be.reads,
                         pm.snapshot('PRJ-003') if existing else None)
                self.assertEqual(before, after)


def answer_test(field, value):
    def test(self):
        for kind in ('inquiry', 'clarification'):
            with self.subTest(kind=kind):
                pm, be, d = self.waiting()
                be.clarification[field] = value
                pm.handle(event(kind, be))
                self.assertEqual(d.counts()['producer'], 0)
    return test


for name, field, value in (
    ('other_project', 'project_id', 'OTHER'), ('unrelated_question', 'previous_snapshot_id', 'OTHER'),
    ('old_revision', 'project_revision', 1), ('other_snapshot', 'snapshot_id', 'OLD'),
    ('unknown_answer_ref', 'answer_id', 'UNSAVED-ANSWER'), ('empty_answer_ref', 'answer_id', ''),
    ('blank_answer', 'text', '   ')):
    setattr(RegressionTests, 'test_r1_' + name, answer_test(field, value))


def reference_test(value, missing=False):
    def test(self):
        for where in ('event', 'backend', 'both'):
            with self.subTest(where=where):
                pm, be, d = successful_review()
                e = event('b29_result', be)
                for target in ([e] if where == 'event' else [be.transition] if where == 'backend' else [e, be.transition]):
                    if missing: target.pop('result_ref')
                    else: target['result_ref'] = value
                pm.handle(e)
                self.assertEqual(d.counts()['estimator'], 0)
    return test


for name, value in (('null', None), ('empty', ''), ('whitespace', '  '), ('wrong_type', 7)):
    setattr(RegressionTests, 'test_r2_' + name, reference_test(value))
setattr(RegressionTests, 'test_r2_missing', reference_test(None, missing=True))


def invalid_test(value):
    def test(self):
        self.invalid_without_effects(deepcopy(value))
    return test


base = {'project_id': 'PRJ-003', 'event_id': 'INVALID-INPUT-PROBE', 'kind': 'inquiry',
        'project_revision': 1, 'snapshot_id': 'SYNTH-MISSING', 'result_ref': None}
for name, value in (('none', None), ('empty_object', {}), ('list', []), ('string', 'event'), ('number', 42),
                    ('unknown_type', dict(base, kind='approve')), ('type_list', dict(base, kind=[])),
                    ('bool_revision', dict(base, project_revision=True)), ('zero_revision', dict(base, project_revision=0)),
                    ('blank_project', dict(base, project_id=' ')), ('blank_snapshot', dict(base, snapshot_id=''))):
    setattr(RegressionTests, 'test_r3_' + name, invalid_test(value))
for field in ('project_id', 'event_id', 'kind', 'project_revision', 'snapshot_id'):
    value = deepcopy(base); value.pop(field)
    setattr(RegressionTests, 'test_r3_missing_' + field, invalid_test(value))


if __name__ == '__main__':
    unittest.main()
