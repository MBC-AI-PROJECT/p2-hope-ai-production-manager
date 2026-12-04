"""T18 closure: independent equipment schedule references, no amount calculation."""
import copy
import unittest
from verification.runtime import Runtime
from verification.multi_target import load_cases

class T18ClosureTests(unittest.TestCase):
    def test_T18_five_equipment_variants(self):
        expected=[
            ("v2_t18_days","FAIL","VER_RESOURCE_BINDING"),
            ("v2_t18_quantity","FAIL","VER_RESOURCE_BINDING"),
            ("v2_t18_normal","PASS",None),
            ("v2_t18_preparation_return","PASS",None),
            ("v2_t18_reference_missing","REVIEW_REQUIRED","VER_RESOURCE_REFERENCE_MISSING")]
        for scenario,status,code in expected:
            with self.subTest(scenario=scenario):
                r=Runtime().verify_case(scenario)
                self.assertEqual(status,r["diagnostic_status"])
                if code:self.assertIn(code,[x["code"] for x in r["diagnostics"]])
                self.assertEqual("passed",r["backend_validation"]["response"]["data"]["result"])
                self.assertFalse(r["execution_enabled"])
                for field in ("actual_external_calls","approval_requests","approval_decisions","business_executions"):
                    self.assertEqual(0,r["call_ledger"][field])

    def test_T18_longer_rental_uses_approved_reference_and_preserves_input(self):
        assets=load_cases()
        self.assertIn("references/equipment_t18.json",assets)
        cases=assets["fixtures/multi_target_v02.json"]["cases"]
        c=cases["v2_t18_preparation_return"];before=copy.deepcopy(c)
        ref=assets["references/equipment_t18.json"]["equipment-preparation-return"]
        self.assertEqual(2,ref["shooting_days"])
        self.assertEqual(4,ref["resources"]["camera"]["days"])
        self.assertEqual(1,ref["resources"]["camera"]["quantity"])
        self.assertEqual("human_fixture",ref["conditions_approval"]["actor_kind"])
        r=Runtime().verify(c["input"],scenario="v2_t18_preparation_return")
        self.assertEqual("PASS",r["diagnostic_status"])
        self.assertEqual("PASS",next(x["result"] for x in r["verification_checks"] if x["check_id"]=="resources"))
        self.assertEqual(before,c)
        self.assertIn("equipment_reference_sha256",r["provenance"])
        self.assertFalse(r["execution_enabled"])
