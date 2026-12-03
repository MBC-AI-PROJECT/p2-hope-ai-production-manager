"""Offline-only tests against untouched official fixtures."""
from copy import deepcopy
import json
from pathlib import Path
import socket
import unittest
from unittest.mock import patch

from producer_plan_mapper import PlanMapper, PlanValidationError
from producer_plan_offline import OfflinePlanSession, native_exchange

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'producer_references'


def read(name):
    return json.loads((REF / name).read_text(encoding='utf-8-sig'))


class ProducerPlanTests(unittest.TestCase):
    def setUp(self):
        self.network = patch.object(socket.socket, 'connect', side_effect=AssertionError('NETWORK_FORBIDDEN'))
        self.network.start()
        self.addCleanup(self.network.stop)
        self.mapper = PlanMapper()
        self.original = read('producer-original.json')
        self.preview = read('preview-expected.json')
        self.fixture = read('plan-expected.json')

    def native(self, index=1, **overrides):
        scenario = deepcopy(self.original['scenarios'][index])
        args = dict(producer_input=scenario['input'], producer_output=scenario['expected_output'],
                    project_id=scenario['input']['project']['project_id'],
                    project_revision=scenario['input']['project']['revision'], expected_plan_version=0,
                    source_registry=scenario['input']['source_registry'],
                    snapshot_id=scenario['input']['context']['snapshot_id'])
        args.update(overrides)
        return args

    def candidate_args(self):
        f = deepcopy(self.fixture)
        return dict(project_id=f['detail']['data']['project_id'], project_revision=1,
                    latest_plan_version_id=f['save']['response']['data']['plan_version_id'],
                    save_request=f['save']['request'], save_response=f['save']['response'],
                    detail_response=f['detail'], review_response=f['review']['response'],
                    reason='Synthetic review verified')

    def group_a(self, index):
        scenario = self.original['scenarios'][index]
        expected = next(c for c in self.preview['cases'] if c['case_id'] == scenario['case_id'])
        args = self.native(index)
        before = deepcopy(args)
        request = self.mapper.map_native(**args)
        self.assertEqual(args, before)
        self.assertEqual(request, expected['request'])
        self.assertEqual(request['producer_result'], scenario['expected_output'])
        self.mapper.validate_api(request, 'SavePlan')
        evidence = native_exchange(self.mapper, args['project_id'], request)
        self.assertEqual(evidence['disposition'], expected['expected_disposition'])
        self.assertEqual(evidence['detail']['data']['producer_result'], scenario['expected_output'])
        self.assertEqual(evidence['detail']['data']['source_registry'], args['source_registry'])
        self.assertEqual([c['method'] for c in evidence['calls']], ['POST', 'GET'])
        self.assertEqual(evidence['calls'][1]['path'], '/api/v1/production-plans/' + evidence['saved']['data']['plan_version_id'])
        self.assertEqual(evidence['forbidden_calls'], {'B29': 0, 'B14': 0, 'human_review': 0})
        self.assertFalse(evidence['detail']['data']['producer_result']['handoff']['can_submit_estimate'])
        request['producer_result']['source_refs'].append('MUTATED-COPY')
        self.assertEqual(args, before)

    def test_group_b_accepted_external_review(self):
        args = self.candidate_args()
        with OfflinePlanSession(self.mapper, args['project_id'], self.fixture['save']['response'], self.fixture['detail']) as session:
            args['save_response'] = session.save(args['save_request'])
            args['detail_response'] = session.detail(args['save_response']['data']['plan_version_id'])
            actual = self.mapper.transition_candidate(**args)
            self.assertEqual(actual, self.fixture['transition_request'])
            self.assertEqual(session.forbidden_counts(), {'B29': 0, 'B14': 0, 'human_review': 0})
            self.assertEqual(len(session.calls), 2)

    def test_response_ids_are_extracted_not_hardcoded(self):
        args = self.candidate_args()
        for record in (args['save_response']['data'], args['detail_response']['data'],
                       args['review_response']['data'], args['detail_response']['data']['review']):
            record['plan_version_id'] = 'PLANV-ALTERNATE'
        args['latest_plan_version_id'] = 'PLANV-ALTERNATE'
        for record in (args['review_response']['data'], args['detail_response']['data']['review']):
            record['review_id'] = 'PLANREV-ALTERNATE'
        actual = self.mapper.transition_candidate(**args)
        self.assertEqual(actual['plan_version_id'], 'PLANV-ALTERNATE')
        self.assertEqual(actual['plan_review_id'], 'PLANREV-ALTERNATE')

    def test_offline_boundary_denies_review_transition_estimate(self):
        with OfflinePlanSession(self.mapper, 'PRJ-003', self.fixture['save']['response'], self.fixture['detail']) as session:
            for path in ('/api/v1/production-plans/PLANV-EXAMPLE/reviews',
                         '/api/v1/projects/PRJ-003/transitions', '/api/v1/estimates'):
                with self.assertRaises(PlanValidationError):
                    session.request('POST', path, {})
            self.assertEqual(session.calls, [])
            self.assertEqual(len(session.blocked), 3)

    def test_real_transport_rejected(self):
        with self.assertRaises(PlanValidationError):
            OfflinePlanSession(self.mapper, 'PRJ-003', self.fixture['save']['response'], self.fixture['detail'], transport=object())

    def test_mapper_identity_mismatch(self):
        for field, value in (('project_id', 'OTHER'), ('project_revision', 2), ('snapshot_id', 'OTHER')):
            with self.subTest(field=field), self.assertRaises(PlanValidationError):
                self.mapper.map_native(**self.native(**{field: value}))

    def test_strict_revision_and_plan_version(self):
        for key in ('project_revision', 'expected_plan_version'):
            for value in (True, 1.0, '1', -1, None, 2147483648):
                with self.subTest(key=key, value=value), self.assertRaises(PlanValidationError):
                    self.mapper.map_native(**self.native(**{key: value}))

    def test_registry_substitution_blocked(self):
        args = self.native()
        args['source_registry'] = deepcopy(args['source_registry'])
        args['source_registry'][0]['source_id'] = 'REAL-PROJECT'
        with self.assertRaises(PlanValidationError):
            self.mapper.map_native(**args)

    def test_mock_promoted_to_backend_evidence_blocked(self):
        args = self.native()
        args['source_registry'][0].update(origin='backend_read', review_status='verified', source_hash='a' * 64)
        with self.assertRaises(PlanValidationError):
            self.mapper.map_native(**args)

    def test_can_submit_estimate_tampering_blocked(self):
        args = self.native()
        args['producer_output']['handoff']['can_submit_estimate'] = True
        with self.assertRaises(PlanValidationError):
            self.mapper.map_native(**args)

    def test_native_go_never_becomes_synthetic_candidate(self):
        args = self.candidate_args()
        args['save_request'] = self.mapper.map_native(**self.native())
        with self.assertRaises(PlanValidationError):
            self.mapper.transition_candidate(**args)

    def test_invalid_output_and_unknown_request_field(self):
        args = self.native()
        args['producer_output']['approved'] = True
        with self.assertRaises(PlanValidationError):
            self.mapper.map_native(**args)
        request = deepcopy(self.fixture['save']['request'])
        request['approved'] = True
        with self.assertRaises(PlanValidationError):
            self.mapper.validate_api(request, 'SavePlan')

    def test_missing_latest_state_blocks_candidate(self):
        args = self.candidate_args()
        args['latest_plan_version_id'] = None
        with self.assertRaises(PlanValidationError):
            self.mapper.transition_candidate(**args)

    def test_selected_option_missing_in_consistent_plan(self):
        args = self.candidate_args()
        for result in (args['save_request']['producer_result'], args['detail_response']['data']['producer_result']):
            result['options'] = [result['options'][1]]
        with self.assertRaisesRegex(PlanValidationError, 'Selected option'):
            self.mapper.transition_candidate(**args)

    def test_unresolved_cost_policy_in_consistent_plan(self):
        args = self.candidate_args()
        for result in (args['save_request']['producer_result'], args['detail_response']['data']['producer_result']):
            result['options'][0]['contingency'] = 'unresolved'
        with self.assertRaisesRegex(PlanValidationError, 'Cost policy'):
            self.mapper.transition_candidate(**args)

    def test_future_existing_plan_version_is_not_assumed_zero(self):
        request = self.mapper.map_native(**self.native(expected_plan_version=4))
        self.assertEqual(request['expected_plan_version'], 4)

    def test_native_request_requires_original_source_ids(self):
        args = self.native()
        args['producer_output']['evidence_ids'] = ['REAL-CHUNK']
        with self.assertRaisesRegex(PlanValidationError, 'Unregistered evidence'):
            self.mapper.map_native(**args)

    def test_external_schema_reference_never_resolves(self):
        self.mapper.api['components']['schemas']['SavePlan'] = {'$ref': 'https://offline.invalid/evil'}
        with self.assertRaises(PlanValidationError):
            self.mapper.validate_api(self.fixture['save']['request'], 'SavePlan')


NEGATIVES = {
    'no_review': lambda a: a.update(review_response=None),
    'rejected': lambda a: a['review_response']['data'].update(decision='rejected'),
    'plan_version_mismatch': lambda a: a['review_response']['data'].update(plan_version_id='OTHER'),
    'missing_review_id': lambda a: a['review_response']['data'].pop('review_id'),
    'wrong_review_link': lambda a: a['review_response']['data'].update(review_id='OTHER'),
    'other_project': lambda a: a['detail_response']['data'].update(project_id='OTHER'),
    'hash_mismatch': lambda a: a['detail_response']['data'].update(content_hash='0' * 64),
    'revision_changed': lambda a: a.update(project_revision=2),
    'latest_version_mismatch': lambda a: a.update(latest_plan_version_id='NEWER'),
    'input_stale': lambda a: a['detail_response']['data'].update(input_current=False),
    'option_absent': lambda a: a['detail_response']['data']['producer_result'].update(options=[]),
    'go_without_stored_review': lambda a: a['detail_response']['data'].update(review=None),
    'missing_detail_hash': lambda a: a['detail_response']['data'].pop('content_hash'),
    'receipt_plan_mismatch': lambda a: a['detail_response']['data'].update(plan_id='OTHER'),
    'snapshot_mismatch': lambda a: a['detail_response']['data'].update(snapshot_id='OTHER'),
    'tampered_saved_result': lambda a: a['detail_response']['data']['producer_result'].update(can_submit_estimate=True),
    'unknown_review_project': lambda a: a['review_response']['data'].update(project_id='OTHER'),
    'unresolved_policy': lambda a: a['save_request']['producer_result']['options'][0].update(contingency='unresolved'),
}


def negative_test(mutate):
    def test(self):
        args = self.candidate_args()
        mutate(args)
        with OfflinePlanSession(self.mapper, 'PRJ-003', self.fixture['save']['response'], self.fixture['detail']) as session:
            with self.assertRaises(PlanValidationError):
                self.mapper.transition_candidate(**args)
            self.assertEqual(session.calls, [])
    return test


for index in range(7):
    setattr(ProducerPlanTests, f'test_group_a_P0{index}', lambda self, i=index: self.group_a(i))
for name, mutation in NEGATIVES.items():
    setattr(ProducerPlanTests, 'test_negative_' + name, negative_test(mutation))

if __name__ == '__main__':
    unittest.main()
