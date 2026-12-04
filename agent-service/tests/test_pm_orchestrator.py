import unittest
from copy import deepcopy
from unittest.mock import patch

from pm_orchestrator.scenarios import build, event, successful_review, official_cases, run_scenarios


class PMTests(unittest.TestCase):
    def setUp(self):
        self.io_attempts = []
        def forbidden(*args, **kwargs):
            self.io_attempts.append('IO_ATTEMPT')
            raise AssertionError('NETWORK_FORBIDDEN')
        self.patches = [patch(name, side_effect=forbidden) for name in
                        ('socket.socket.connect', 'socket.socket.connect_ex', 'socket.create_connection',
                         'socket.getaddrinfo', 'subprocess.Popen', 'sqlite3.connect')]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        self.assertEqual(self.io_attempts, [], 'even caught external IO attempts must fail')

    def test_missing_and_duplicate(self):
        pm, be, dispatch = build(missing=True)
        e = event('inquiry', be)
        pm.handle(e); pm.handle(e)
        pm.handle(dict(e, event_id='different-event'))
        self.assertEqual(dispatch.counts(), {'communication': 1, 'producer': 0, 'estimator': 0})
        self.assertEqual(pm.snapshot('PRJ-003')['status'], 'waiting_clarification')

    def test_clarification_and_close(self):
        pm, be, dispatch = build(missing=True)
        pm.handle(event('inquiry', be))
        pm.handle(event('review_closed', be))
        self.assertEqual(pm.snapshot('PRJ-003')['status'], 'waiting_clarification')
        be.answer('2026-12-10')
        e = event('clarification', be)
        pm.handle(e); pm.handle(e); pm.handle(dict(e, event_id='new-answer-event'))
        self.assertEqual(dispatch.counts(), {'communication': 1, 'producer': 1, 'estimator': 0})
        self.assertEqual(dispatch.calls[-1]['payload']['project_revision'], 2)

    def test_official_seven(self):
        for case in official_cases():
            with self.subTest(case=case['case_id']):
                from pm_orchestrator.scenarios import official_setup
                pm, be, dispatch = official_setup(case)
                pm.handle(event('producer_result', be))
                self.assertEqual(dispatch.counts()['estimator'], 0)
                record = pm.snapshot(be.current['project']['project_id'])
                self.assertEqual(record['status'], 'waiting_review')
                self.assertNotIn('plan_version_id', record.get('plan', {}))

    def test_success_and_semantic_duplicate(self):
        pm, be, dispatch = successful_review()
        e = event('b29_result', be)
        pm.handle(e); pm.handle(e); pm.handle(dict(e, event_id='another-success'))
        self.assertEqual(dispatch.counts()['estimator'], 1)
        p = dispatch.calls[-1]['payload']
        for key in ['plan_id', 'plan_version_id', 'plan_review_id', 'content_hash', 'snapshot_id',
                    'b29_result_ref', 'run_id', 'event_id', 'assignment_id']:
            self.assertTrue(p[key])
        self.assertEqual(p['project_revision'], 2)

    def test_gate_without_b29(self):
        pm, be, dispatch = successful_review()
        pm.handle(event('human_review', be))
        self.assertEqual(dispatch.counts()['estimator'], 0)

    def test_reject_mutations(self):
        from pm_orchestrator.scenarios import negative_cases
        for name, mutate in negative_cases().items():
            with self.subTest(name=name):
                pm, be, dispatch = successful_review()
                mutate(be)
                pm.handle(event('b29_result', be))
                self.assertEqual(dispatch.counts()['estimator'], 0, name)
                self.assertNotEqual(pm.snapshot('PRJ-003')['status'], 'handed_off')

    def test_event_payload_conflict(self):
        pm, be, dispatch = build(missing=True)
        e = event('inquiry', be)
        pm.handle(e)
        pm.handle(dict(e, snapshot_id='wrong'))
        self.assertEqual(pm.snapshot('PRJ-003')['reason'], 'EVENT_ID_CONFLICT')
        self.assertEqual(dispatch.counts()['communication'], 1)

    def test_unknown_dispatch_no_automatic_retry(self):
        pm, be, dispatch = build(missing=True)
        dispatch.fail_agent = 'communication'
        pm.handle(event('inquiry', be))
        pm.handle(event('inquiry', be, event_id='retry'))
        self.assertEqual(dispatch.counts()['communication'], 1)
        self.assertEqual(pm.snapshot('PRJ-003')['status'], 'blocked')

    def test_input_reference_and_status(self):
        for change in ['snapshot', 'project', 'revision', 'status', 'missing', 'answer']:
            with self.subTest(change=change):
                pm, be, dispatch = build(missing=True)
                pm.handle(event('inquiry', be))
                be.answer('2026-12-10')
                e = event('clarification', be)
                if change == 'snapshot': e['snapshot_id'] = 'wrong'
                if change == 'project': e['project_id'] = 'OTHER'
                if change == 'revision': e['project_revision'] = 1
                if change == 'status': be.current['project']['status'] = 'needs_info'
                if change == 'missing': be.current['project']['requirements']['video_type'] = None
                if change == 'answer': be.clarification = None
                pm.handle(e)
                self.assertEqual(dispatch.counts()['producer'], 0)

    def test_cancel_remains_stopped(self):
        pm, be, dispatch = build(missing=True)
        pm.handle(event('cancel', be))
        pm.handle(event('inquiry', be))
        self.assertEqual(sum(dispatch.counts().values()), 0)

    def test_store_copies(self):
        pm, be, dispatch = build(missing=True)
        pm.handle(event('inquiry', be))
        state = pm.snapshot('PRJ-003')
        state['status'] = 'fake'
        self.assertEqual(pm.snapshot('PRJ-003')['status'], 'waiting_clarification')

    def test_producer_wrong_project_rejected(self):
        pm, be, dispatch = build()
        be.producer_result = deepcopy(official_cases()[1])
        pm.handle(event('producer_result', be))
        self.assertEqual(pm.snapshot('PRJ-003')['status'], 'blocked')

    def test_save_receipt_preserved_without_estimation(self):
        from pm_orchestrator.contracts import fixture
        pm, be, dispatch = build()
        be.producer_result = deepcopy(official_cases()[0])
        be.producer_result['request']['producer_result']['project_id'] = 'PRJ-003'
        be.producer_result['request']['producer_result']['project_id'] = 'PRJ-003'
        be.current['snapshot_id'] = be.producer_result['request']['snapshot_id']
        be.producer_result['save_receipt'] = fixture('plan_expected.json')['save']['response']['data']
        pm.handle(event('producer_result', be))
        self.assertEqual(pm.snapshot('PRJ-003')['plan']['plan_version_id'], 'PLANV-EXAMPLE')
        self.assertEqual(dispatch.counts()['estimator'], 0)

    def test_malformed_transition_request(self):
        pm, be, dispatch = successful_review()
        be.transition['request'].pop('reason')
        pm.handle(event('b29_result', be))
        self.assertEqual(dispatch.counts()['estimator'], 0)

    def test_non_mock_rejected(self):
        from pm_orchestrator.orchestrator import PMOrchestrator
        pm, be, dispatch = build()
        with self.assertRaises(ValueError):
            PMOrchestrator(object(), dispatch, pm.principal)

    def test_network_guard(self):
        import socket
        with self.assertRaisesRegex(AssertionError, 'NETWORK_FORBIDDEN'):
            socket.create_connection(('example.invalid', 443))
        self.assertEqual(len(self.io_attempts), 1)
        self.io_attempts.clear()  # only this deliberate guard probe is expected

    def test_backend_error_is_recorded(self):
        pm, be, dispatch = build()
        with patch.object(be, 'read', side_effect=RuntimeError('private raw adapter text')):
            result = pm.handle(event('inquiry', be))
        self.assertEqual(result['reason'], 'ADAPTER_OR_INTERNAL_ERROR')
        self.assertNotIn('private raw', str(result))
        self.assertEqual(sum(dispatch.counts().values()), 0)

    def test_full_scenario_evidence(self):
        rows, logs = run_scenarios()
        self.assertTrue(rows)
        self.assertTrue(logs)
        self.assertTrue(all(r['pass'] for r in rows), rows)


if __name__ == '__main__':
    unittest.main()
