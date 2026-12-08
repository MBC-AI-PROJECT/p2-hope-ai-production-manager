"""Actual internal approval binding and separately labelled offline scenarios."""
import copy
import json
from pathlib import Path
import sys
import unittest

from integration.negotiator_handoff import prepare_negotiator_handoff

REPO_ROOT = Path(__file__).resolve().parents[2]
NATIVE = REPO_ROOT / 'agent-service/negotiator'
sys.path.insert(0, str(NATIVE / 'src'))
sys.path.insert(0, str(NATIVE / 'tests'))
from engine_fixtures import make_case
from negotiator.negotiation_engine import analyze_offline
from negotiator.offline_guard import OfflineMeter

EVIDENCE = REPO_ROOT / 'docs/multi-agent-integration/evidence/v31-handoff'


def actual_inputs():
    data = json.loads((EVIDENCE / 'approved-handoff.json').read_text(encoding='utf-8-sig'))
    expected = dict(project_id='PRJ-001', project_revision=4,
        document_version_id='DOC-35aeb5273f3b467a8ef678f3b37bfb10',
        target_id='EST-4c86ef57811845148386cd5f47691321', target_version=1,
        content_hash='c5716183958bf4a836c945d97c0fdca894a959f97f6c04e69e69cbf44275a2d2',
        validation_id='VAL-3889231e7a5242f1a16f64eaa1329a6b',
        approval_id='APR-58498eae90a5497ab43f51eef514670c')
    return dict(project=data['project'], estimate=data['estimate'], approval=data['approval'], expected_target=expected)


def offline_scenarios():
    outputs = {}
    with OfflineMeter() as meter:
        for label, body in [('conditional', '장비와 촬영 일정이 변경되면 승인하겠습니다.'),
                            ('revision', '촬영을 3일로 늘려 주세요.'),
                            ('stale', '이전 견적에 동의합니다.')]:
            request, bundle, run, manifest, anchor = make_case(body)
            if label == 'stale':
                request['response']['referenced_estimate']['target_version'] = 0
            outputs[label] = analyze_offline(json.dumps(request, ensure_ascii=False),
                json.dumps(bundle, ensure_ascii=False), run, manifest,
                synthetic_test_anchor=anchor, source_root=NATIVE / 'references',
                diagnostic_id='DIAG-V31-' + label)
    return dict(scope='SYNTHETIC_FIXTURES_ONLY_NOT_PRJ001_CUSTOMER_RESPONSES',
                original_entrypoint='negotiator.negotiation_engine.analyze_offline',
                scenarios=outputs, external_counts=meter.counts)


class NegotiatorHandoffTests(unittest.TestCase):
    def test_actual_internal_approval_reference(self):
        result = prepare_negotiator_handoff(**actual_inputs())
        self.assertEqual(result['state'], 'PREPARED_READ_ONLY', result)
        self.assertFalse(result['customer_acceptance'])
        self.assertFalse(result['execution_enabled'])

    def test_stale_and_unapproved_binding_blocked(self):
        for path, value in [(('project', 'revision'), 5), (('estimate', 'target_version'), 2),
                (('approval', 'approval_status'), 'pending'), (('approval', 'content_hash'), '0' * 64)]:
            with self.subTest(path=path):
                args = copy.deepcopy(actual_inputs())
                args[path[0]][path[1]] = value
                self.assertEqual(prepare_negotiator_handoff(**args)['state'], 'BLOCKED')

    def test_original_offline_classification_and_stale_block(self):
        result = offline_scenarios()
        cases = result['scenarios']
        self.assertEqual(cases['conditional']['classification']['response_type'], 'conditional_acceptance')
        self.assertEqual(cases['conditional']['outcome'], 'REVIEW_REQUIRED')
        self.assertEqual(cases['revision']['classification']['response_type'], 'revision_requested')
        self.assertTrue(cases['revision']['impacts'][0]['requires_estimate_review'])
        self.assertEqual(cases['stale']['outcome'], 'BLOCKED')
        for case in cases.values():
            self.assertFalse(case['execution_authorized'])
            self.assertFalse(case['review_gate']['customer_acceptance_confirmed'])
            self.assertIsNone(case['handoff'])
        self.assertFalse(any(result['external_counts'].values()))


if __name__ == '__main__':
    unittest.main()
