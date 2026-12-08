"""Synthetic data in actual Backend shapes, with arbitrary returned identities."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from estimator.mock_backend import MockBackend
from integration.business_handoff import map_business_handoff
from integration.contracts import IntegrationError
from integration.extended_native import build_synthetic_context


def make_case(option='A'):
    root = Path(__file__).resolve().parents[2]
    case = json.loads((root / 'pm_orchestrator/fixtures/plan_expected.json').read_text(encoding='utf-8-sig'))
    # These represent values returned by Backend, not mapper-generated IDs.
    substitutions = {'PRJ-003': 'PRJ-a95e8397', 'PLAN-EXAMPLE': 'PLAN-b139f0',
                     'PLANV-EXAMPLE': 'PLANV-c927d3', 'PLANREV-EXAMPLE': 'PLANREV-d481a2',
                     'SYNTH-SNAPSHOT': 'SNAPSHOT-e335c9'}
    text = json.dumps(case)
    for old, new in substitutions.items():
        text = text.replace(old, new)
    case = json.loads(text)
    detail = case['detail']['data']
    for review in (case['review']['request'], case['review']['response']['data'], detail['review']):
        review['selected_option_id'] = option
    native = build_synthetic_context('A')['context']
    before = {'project_id': detail['project_id'], 'revision': 1, 'status': 'planning',
              'synthetic': True, 'requirements': deepcopy(native['requirements'])}
    after = dict(before, revision=2, status='estimating')
    return dict(save_request=case['save']['request'], save_response=case['save']['response'],
        detail_response=case['detail'], review_request=case['review']['request'],
        review_response=case['review']['response'], selected_option_id=option,
        transition={'request': case['transition_request'], 'before': before, 'response': {'data': after}},
        current_project=deepcopy(after), estimator_inputs={k: native[k] for k in
            ('pricing_date', 'fee_bps', 'tax_bps', 'evidence_ids')},
        rates_response=MockBackend().get_rates(native['pricing_date']),
        latest_plan_version_id=detail['plan_version_id'])


class BusinessHandoffTests(unittest.TestCase):
    def test_noninitial_version_and_revision_are_preserved(self):
        case = make_case()
        case['save_request'].update(expected_project_revision=31, expected_plan_version=6)
        case['save_response']['data']['version'] = 7
        case['detail_response']['data'].update(version=7, input_project_revision=31)
        case['review_request']['expected_project_revision'] = 31
        case['transition']['request']['expected_revision'] = 31
        case['transition']['before']['revision'] = 31
        case['transition']['response']['data']['revision'] = 32
        case['current_project']['revision'] = 32
        out = map_business_handoff(**case)
        self.assertEqual(out['context']['plan_version'], 7)
        self.assertEqual(out['gate']['before_revision'], 31)
        self.assertEqual(out['gate']['after_revision'], 32)

    def test_actual_shapes_both_options_and_no_mutation(self):
        outputs = []
        for option in ('A', 'B'):
            case = make_case(option)
            untouched = deepcopy(case)
            out = map_business_handoff(**case)
            self.assertEqual(case, untouched)
            self.assertTrue(out['validated'])
            self.assertFalse(out['can_submit_estimate'])
            self.assertEqual(out['context']['plan_version_id'], 'PLANV-c927d3')
            self.assertIsNone(out['gate']['estimator_review_hash'])
            self.assertNotEqual(out['gate']['backend_content_hash'], out['gate']['adapter_context_hash'])
            self.assertEqual(out['request']['items'], case['detail_response']['data']['producer_result']['options'][0 if option == 'A' else 1]['items'])
            outputs.append(out['request'])
        self.assertNotEqual(outputs[0]['items'], outputs[1]['items'])

    def test_gate_failures(self):
        mutations = [
            lambda c: c.update(selected_option_id=None),
            lambda c: c['detail_response']['data']['producer_result'].update(schema_version='0.1'),
            lambda c: c['review_response']['data'].update(decision='rejected'),
            lambda c: c['review_response']['data'].update(plan_version_id='PLANV-stale'),
            lambda c: c['review_request'].update(content_hash='0' * 64),
            lambda c: c['review_request'].update(expected_project_revision=7),
            lambda c: c['review_request'].update(selected_option_id='B'),
            lambda c: c['review_request'].update(cost_exclusions=None),
            lambda c: c['detail_response']['data'].update(input_current=False),
            lambda c: c['detail_response']['data'].update(snapshot_id='SNAPSHOT-stale'),
            lambda c: c['current_project'].update(revision=3),
            lambda c: c['current_project'].update(status='planning'),
            lambda c: c['transition']['request'].update(plan_review_id='PLANREV-other'),
            lambda c: c['estimator_inputs'].update(evidence_ids=['invented']),
            lambda c: c['estimator_inputs'].update(fee_bps=2000),
            lambda c: c['rates_response']['data'].update(items=[]),
            lambda c: next(r for r in c['rates_response']['data']['items'] if r['rate_id'] == 'RATE-P-03').update(rate_version=99),
            lambda c: c.update(latest_plan_version_id='PLANV-newer'),
        ]
        for mutation in mutations:
            with self.subTest(mutation=mutations.index(mutation)):
                case = make_case()
                mutation(case)
                with self.assertRaises(IntegrationError):
                    map_business_handoff(**case)


if __name__ == '__main__':
    unittest.main()
