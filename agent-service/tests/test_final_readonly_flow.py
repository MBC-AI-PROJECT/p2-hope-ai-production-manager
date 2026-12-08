"""Focused local snapshot replay, not a live PM workflow."""
import copy
import json
from pathlib import Path
import unittest
from agent_runtime import Principal
from integration.final_readonly_flow import run_final_readonly_flow

EVIDENCE = Path(__file__).resolve().parents[2] / 'docs/multi-agent-integration/evidence'


def inputs():
    def read(path):
        return json.loads((EVIDENCE / path).read_text(encoding='utf-8-sig'))
    approved = read('v31-handoff/approved-handoff.json')
    verification = read('v30-verification/actual-verification-input.json')
    expected = dict(verification['expected_target'], approval_id=approved['approval']['approval_id'], project_revision=4)
    history = {stage: dict(scope='PRIOR_ACTUAL_RECEIPT_REUSED', new_execution=False, reference=ref)
               for stage, ref in [('communication', 'B08 prior saved draft; no send'),
                                  ('producer', 'v29-business/plan-save-result.json'),
                                  ('estimator', 'v29-business/estimate-execution-result.json')]}
    return dict(approved=approved, verification_bundle=verification, expected_target=expected,
                principal=Principal('readonly-flow-reader', {'PRJ-001'}, {'read', 'run', 'finance_handoff'}),
                historical_receipts=history,
                offline_records={'scope': 'PRIOR_SYNTHETIC_RUNS_NOT_REEXECUTED',
                    'negotiator': 'v31-handoff/negotiator-result.json',
                    'finance': 'v31-handoff/finance-focused-results.json'})


class FinalReadonlyFlowTests(unittest.TestCase):
    def test_normal_bundled_pm_dispatch_and_human_gate(self):
        result = run_final_readonly_flow(**inputs())
        self.assertEqual(result['state'], 'REVIEW_REQUIRED', result)
        self.assertEqual(list(result['stages']), ['verification', 'negotiator', 'finance'])
        self.assertEqual(result['pm_record']['status'], 'waiting_review')
        events = result['pm_record']['events']
        self.assertEqual(sum(e['result_code'] == 'DISPATCH_STARTED' for e in events), 3)
        self.assertEqual(sum(e['result_code'] == 'DISPATCH_RECEIVED' for e in events), 3)
        self.assertFalse(result['execution_enabled'])
        self.assertEqual(result['business_api_calls'], 0)

    def test_stale_approval_stops_finance(self):
        args = inputs()
        args['approved']['approval']['target_version'] = 2
        result = run_final_readonly_flow(**args)
        self.assertEqual(result['state'], 'BLOCKED')
        self.assertEqual(result['blocking_reason'], 'DISPATCH_BLOCKED')
        self.assertNotIn('finance', result['stages'])

    def test_timeout_stops_later_dispatches_without_retry(self):
        calls = []
        def fail(agent):
            calls.append(agent)
            if agent == 'negotiator':
                raise TimeoutError('synthetic local stage timeout')
        result = run_final_readonly_flow(**inputs(), stage_hook=fail)
        self.assertEqual(result['state'], 'BLOCKED')
        self.assertEqual(result['pm_record']['status'], 'outcome_unknown')
        self.assertEqual(calls, ['verification', 'negotiator'])
        self.assertNotIn('finance', result['stages'])


if __name__ == '__main__':
    unittest.main()
