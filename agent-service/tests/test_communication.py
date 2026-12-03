import copy
import json
from pathlib import Path
import unittest

from communication_agent import execute, load_package, DEFAULT_FIXTURE


class CommunicationTests(unittest.TestCase):
    def setUp(self):
        self.package = load_package(DEFAULT_FIXTURE)
        self.request = dict(project_id='PRJ-001', workflow='intake', mode='demo',
                            expected_project_revision=1)

    def run_case(self, scenario='normal_inquiry', request=None):
        return execute(request or self.request, scenario, self.package)

    def assert_error(self, result, code):
        self.assertNotIn('data', result)
        self.assertEqual(result['error']['code'], code)

    def test_normal_requirements_evidence_and_draft(self):
        result = self.run_case()
        view = result['data']
        analysis = view['analysis_result']
        self.assertEqual(analysis['extracted_requirements']['budget_krw'], 5000000)
        self.assertEqual(analysis['missing_fields'], [])
        self.assertEqual(analysis['outcome'], 'requirements_complete')
        self.assertEqual(len(analysis['field_evidence']), 6)
        self.assertIn('내부 검토', view['draft_preview']['body'])
        self.assertFalse(result['execution']['llm_called'])
        self.assertFalse(result['execution']['backend_called'])
        self.assertEqual(result['execution']['kind'], 'fixture_playback')

    def test_missing_shoot_date_is_not_delivery_date(self):
        self.request['project_id'] = 'MOCK-PRJ-MISSING-001'
        view = self.run_case('missing_shoot_date')['data']
        analysis = view['analysis_result']
        self.assertIsNone(analysis['extracted_requirements']['shoot_date'])
        self.assertEqual(analysis['missing_fields'], ['shoot_date'])
        self.assertEqual(analysis['extracted_requirements']['delivery_date'], '2026-12-12')
        self.assertTrue(any(q['field'] == 'shoot_date' for q in analysis['questions']))
        self.assertIn('촬영 시작일', view['draft_preview']['body'])

    def test_no_approval_or_save_in_both_scenarios(self):
        for name in ('normal_inquiry', 'missing_shoot_date'):
            with self.subTest(name=name):
                self.request['project_id'] = self.package['scenarios'][name]['backend']['project_response']['data']['project_id']
                view = self.run_case(name)['data']
                self.assertIsNone(view['run'])
                self.assertEqual(view['draft_persistence'], {'state': 'not_saved', 'document_ref': None})
                self.assertEqual(view['human_approval'], {'state': 'not_requested', 'approval_id': None})
                self.assertNotIn('waiting_human', json.dumps(view))

    def test_invalid_input(self):
        for change in ({'expected_project_revision': True}, {'project_id': ''},
                       {'unexpected': 'value'}, {'mode': 'live'}, {'workflow': 'estimate'}):
            with self.subTest(change=change):
                self.assert_error(self.run_case(request=self.request | change), 'INVALID_INPUT')

    def test_lookup_failure(self):
        self.assert_error(self.run_case(request=self.request | {'project_id': 'NOT-FOUND'}), 'NOT_FOUND')

    def test_stale_revision(self):
        self.assert_error(self.run_case(request=self.request | {'expected_project_revision': 2}), 'STALE_VERSION')

    def test_unknown_or_future_scenario(self):
        self.assert_error(self.run_case('approval_waiting_future'), 'INVALID_INPUT')

    def test_bad_fixture(self):
        del self.package['scenarios']['normal_inquiry']['backend']['emails_response']
        self.assert_error(self.run_case(), 'FIXTURE_INVALID')

    def test_backend_error_is_not_success(self):
        self.package['scenarios']['normal_inquiry']['backend']['emails_response'] = {
            'error': {'code': 'SERVICE_UNAVAILABLE', 'message': 'unavailable', 'details': {}},
            'request_id': 'mock_backend_error'}
        self.assert_error(self.run_case(), 'MOCK_LOOKUP_FAILED')

    def test_bad_evidence_and_cross_project_email(self):
        original = copy.deepcopy(self.package)
        for mutation in ('evidence', 'project', 'partial', 'empty', 'date', 'approval'):
            with self.subTest(mutation=mutation):
                self.package = copy.deepcopy(original)
                scenario = self.package['scenarios']['normal_inquiry']
                if mutation == 'evidence':
                    scenario['view_model']['analysis_result']['field_evidence'][0]['excerpt'] = 'invented'
                elif mutation == 'project':
                    scenario['backend']['emails_response']['data']['items'][0]['project_id'] = 'OTHER'
                elif mutation == 'partial':
                    scenario['backend']['emails_response']['data']['next_cursor'] = 'more'
                elif mutation == 'empty':
                    scenario['backend']['emails_response']['data']['items'] = []
                elif mutation == 'date':
                    scenario['view_model']['analysis_result']['extracted_requirements']['shoot_date'] = '2026-02-30'
                else:
                    scenario['view_model']['human_approval']['approval_id'] = 'FAKE'
                self.assertIn('error', self.run_case())

    def test_package_is_not_modified(self):
        before = copy.deepcopy(self.package)
        self.run_case()
        self.assertEqual(self.package, before)


if __name__ == '__main__':
    unittest.main()
