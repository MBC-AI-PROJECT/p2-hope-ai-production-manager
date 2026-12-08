"""V3.1 focused boundary tests; actual receipt mapping and isolated Mock separate."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from agent_runtime import Principal, ServiceError
from integration.contracts import IntegrationError
from integration.finance_handoff import prepare_finance_handoff, run_original_finance_mock


ROOT = Path(__file__).resolve().parents[2]


class FinanceHandoffTests(unittest.TestCase):
    observations = {}

    def setUp(self):
        self.approved = json.loads((ROOT / 'docs/multi-agent-integration/evidence/v31-handoff/approved-handoff.json')
                                  .read_text(encoding='utf-8-sig'))
        self.actor = Principal('integration-finance-reader', {'PRJ-001'}, {'read', 'finance_handoff'})

    def test_normal_actual_binding_and_separate_original_mock_stages(self):
        original = deepcopy(self.approved)
        handoff = prepare_finance_handoff(self.approved, self.actor)
        self.assertEqual(self.approved, original)
        self.assertEqual(handoff['status'], 'CANDIDATE_ONLY')
        self.assertEqual(handoff['approved_estimate']['approval_id'], 'APR-58498eae90a5497ab43f51eef514670c')
        self.assertEqual(handoff['approved_estimate']['estimate_document_status'], self.approved['estimate']['status'])
        self.assertEqual(handoff['approved_estimate']['total_krw'], self.approved['estimate']['total_krw'])
        self.assertFalse(handoff['customer_acceptance'])
        self.assertFalse(handoff['execution_enabled'])
        self.assertIsNone(handoff['contract_id'])
        self.assertIsNone(handoff['finance_runtime_input'])
        self.assertEqual([s['stage'] for s in handoff['stages']], ['contract', 'deposit', 'delivery', 'invoice', 'balance'])
        self.observations['actual_handoff'] = handoff
        mocks = []
        for workflow in ('contract_review', 'billing_review', 'draft_invoice', 'settlement_review'):
            result = run_original_finance_mock(workflow)
            self.assertEqual(result['project_id'], 'PRJ-003')
            self.assertNotEqual(result['project_id'], handoff['project_id'])
            self.assertFalse(result['actual_approved_estimate_injected'])
            self.assertEqual(result['output']['diagnostic_status'], 'PASS', result['output'].get('blockers'))
            self.assertEqual(result['audit'], {'network_attempts': 0, 'write_attempts': 0, 'subprocess_attempts': 0})
            self.assertTrue(all(not item.get('external_call', False) for item in result['mock_call_ledger']))
            mocks.append(result)
        self.observations['original_mock_workflows'] = mocks
        self.assertEqual(sum(item['operation'] == 'B30' for result in mocks for item in result['mock_call_ledger']), 1)
        self.assertFalse(any(item['operation'] in ('B20', 'B23', 'B25', 'B26', 'B28', 'B29', 'B34')
                             for result in mocks for item in result['mock_call_ledger']))

    def test_missing_human_evidence_and_unattested_acceptance_fail_closed(self):
        for field in ('validation_id', 'approved_by', 'decided_at'):
            with self.subTest(field=field):
                value = deepcopy(self.approved)
                value['approval'][field] = None
                with self.assertRaises(IntegrationError):
                    prepare_finance_handoff(value, self.actor)
        value = deepcopy(self.approved)
        value['customer_acceptance'] = True
        with self.assertRaises(IntegrationError):
            prepare_finance_handoff(value, self.actor)
        value = deepcopy(self.approved)
        value['estimate']['document_version_id'] = None
        value['approval']['document_version_id'] = None
        with self.assertRaises(IntegrationError):
            prepare_finance_handoff(value, self.actor)

    def test_approval_document_tuple_mismatch_is_rejected(self):
        value = deepcopy(self.approved)
        value['approval']['content_hash'] = '0' * 64
        with self.assertRaisesRegex(IntegrationError, 'FINANCE_APPROVAL_TUPLE_MISMATCH'):
            prepare_finance_handoff(value, self.actor)

    def test_handoff_and_original_runtime_permission_denial(self):
        actor = Principal('integration-reader-only', {'PRJ-001'}, {'read'})
        with self.assertRaises(ServiceError):
            prepare_finance_handoff(self.approved, actor)
        denied = run_original_finance_mock('draft_invoice', deny_principal=True)
        self.assertEqual(denied['output']['error']['code'], 'INVALID_INPUT')
        self.assertFalse(denied['output']['actual_business_execution'])
        self.assertEqual(denied['mock_call_ledger'], [])
        self.observations['native_denied'] = denied

    def test_missing_original_runtime_never_returns_mock_success(self):
        with self.assertRaisesRegex(IntegrationError, 'FINANCE_SOURCE_REQUIRED'):
            run_original_finance_mock('draft_invoice', source_root=ROOT / 'NO_FINANCE_SOURCE_CONFIGURED')


if __name__ == '__main__':
    unittest.main()
