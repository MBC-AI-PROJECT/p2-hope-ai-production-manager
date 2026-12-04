"""V0.2 behavior tests: unsafe evidence/workflows cannot become authorization."""
import copy
import unittest
from verification.runtime import Runtime

class MultiTargetTests(unittest.TestCase):
    def run_case(self,name,status,code=None):
        runtime=Runtime()
        self.assertTrue(callable(getattr(runtime,"verify_case",None)),
                        "V0.2 fixed scenario entry point is not implemented")
        result=runtime.verify_case(name)
        self.assertEqual(status,result["diagnostic_status"],name)
        if code:self.assertIn(code,[x["code"] for x in result["diagnostics"]],name)
        self.assertFalse(result["execution_enabled"])
        for field in ("actual_external_calls","approval_requests","approval_decisions","business_executions"):
            self.assertEqual(0,result["call_ledger"][field])
        return result

    def test_T11_T16_evidence_diagnostics(self):
        cases=[("missing_evidence","VER_EVIDENCE_MISSING","REVIEW_REQUIRED"),
               ("unknown_source","VER_SOURCE_UNKNOWN","REVIEW_REQUIRED"),
               ("other_project","VER_SOURCE_SCOPE","FAIL"),
               ("source_hash","VER_SOURCE_HASH","FAIL"),
               ("chunk_hash","VER_CHUNK_HASH","FAIL"),
               ("unreviewed","VER_SOURCE_REVIEW","REVIEW_REQUIRED"),
               ("claim_conflict","VER_CLAIM_CONFLICT","FAIL")]
        for name,code,status in cases:
            with self.subTest(name=name):self.run_case("v2_"+name,status,code)

    def test_T17_T20_estimate_diagnostics(self):
        for name,code,status in [
            ("missing_rate","VER_RATE_MISSING","REVIEW_REQUIRED"),
            ("wrong_days","VER_RESOURCE_BINDING","FAIL"),
            ("amount_tampered","VER_AMOUNT_REFERENCE","FAIL"),
            ("policy_unknown","VER_POLICY_UNRESOLVED","REVIEW_REQUIRED"),
            ("missing_cost","VER_COST_COVERAGE","REVIEW_REQUIRED")]:
            with self.subTest(name=name):self.run_case("v2_"+name,status,code)
        self.run_case("v2_estimate","PASS")

    def test_T26_T27_customer_types(self):
        for kind in ("no_response","question","unclear","revision_requested",
                     "conditional_acceptance","rejected"):
            r=self.run_case("v2_customer_"+kind,"REVIEW_REQUIRED","VER_CUSTOMER_REVIEW")
            self.assertEqual("Negotiator",r["diagnostics"][0]["responsible_role"])
        r=self.run_case("v2_customer_explicit_acceptance","PASS")
        self.assertEqual("NOT_CALLED",r["backend_validation"]["outcome"])
        self.assertIn("LIVE_EXECUTION_DISABLED",r["blocking_reasons"])

    def test_T28_delivery_record_missing(self):
        self.run_case("v2_missing_dispatch","REVIEW_REQUIRED","VER_DISPATCH_MISSING")

    def test_T29_T30_production_review_and_transition(self):
        self.run_case("v2_producer_go","REVIEW_REQUIRED","VER_HUMAN_REVIEW")
        self.run_case("v2_missing_b29","REVIEW_REQUIRED","VER_B29_BINDING")
        self.run_case("v2_production_plan","PASS")
        for name in ("revision","snapshot","option","plan_hash","availability","cost_review"):
            with self.subTest(name=name):
                r=self.run_case("v2_plan_"+name,"REVIEW_REQUIRED")
                self.assertTrue(r["diagnostics"])

    def test_T31_T35_finance(self):
        for name,code,status in [
            ("pending_payment","VER_PAYMENT_UNCONFIRMED","REVIEW_REQUIRED"),
            ("duplicate_deduction","VER_PAYMENT_DUPLICATE","FAIL"),
            ("before_delivery","VER_DELIVERY_APPROVAL","REVIEW_REQUIRED"),
            ("draft_snapshot","VER_PAYMENT_SNAPSHOT","REVIEW_REQUIRED"),
            ("duplicate_invoice","VER_INVOICE_DUPLICATE","FAIL"),
            ("payment_reference","VER_PAYMENT_REFERENCE","FAIL"),
            ("contract_binding","VER_CONTRACT_BINDING","FAIL")]:
            with self.subTest(name=name): self.run_case("v2_"+name,status,code)
        for name in ("contract","payment","delivery","invoice"):
            self.run_case("v2_"+name,"PASS")

    def test_X04_stale_validation(self):
        self.run_case("v2_stale_validation","REVIEW_REQUIRED","VER_STALE_VALIDATION")

    def test_X05_pagination_completeness(self):
        self.run_case("v2_pages_complete","PASS")
        for name in ("missing","cycle","scope","limit"):
            r=self.run_case("v2_pages_"+name,"REVIEW_REQUIRED","VER_APPROVAL_LIST_INCOMPLETE")
            self.assertEqual("UNKNOWN",r["human_approval"]["status"])
            self.assertIsNone(r["provenance"]["response_rule_version"])

    def test_X09_approved_invoice_immutable_validation(self):
        r=self.run_case("v2_approved_invoice_new_payment","PASS")
        self.assertEqual("VAL-SYNTHETIC-FIXED",r["backend_validation"]["response"]["data"]["validation_id"])
        self.assertEqual("APPROVED",r["human_approval"]["status"])
        self.assertEqual("SYNTHETIC",r["human_approval"]["source_kind"])
        self.run_case("v2_draft_snapshot","REVIEW_REQUIRED")

    def test_X10_legacy_invoice_unsupported(self):
        r=self.run_case("v2_legacy_invoice","FAIL","VER_LEGACY_UNSUPPORTED")
        self.assertEqual(0,r["call_ledger"]["mock_calls"])

    def test_X11_synthetic_b29_binding(self):
        self.run_case("v2_production_plan","PASS")
        self.run_case("v2_wrong_b29","REVIEW_REQUIRED","VER_B29_BINDING")

    def test_X12_explicit_pending_contract_and_no_automatic_b19(self):
        r=self.run_case("v2_b19_pending","PASS")
        self.assertEqual("PENDING_SYNTHETIC",r["gates"]["human_approval"])
        self.assertNotEqual("APPROVED",r["human_approval"]["status"])
        self.assertEqual(0,r["call_ledger"]["approval_requests"])

    def test_X14_same_rule_different_commit(self):
        self.run_case("v2_other_commit","REVIEW_REQUIRED","VER_REFERENCE_COMMIT")

    def test_email_estimate_and_approval_scope(self):
        self.run_case("v2_email","PASS")
        for name in ("email_recipient","email_estimate","email_promise"):
            r=self.run_case("v2_"+name,"REVIEW_REQUIRED")
            self.assertEqual("REQUIRED",r["gates"]["revalidation"])

    def test_handoff_required_fields_and_input_immutable(self):
        runtime=Runtime()
        self.assertTrue(callable(getattr(runtime,"verify_case",None)))
        from verification.multi_target import handoff,load_cases
        assets=load_cases()
        before=copy.deepcopy(assets)
        for name in ("email","production_plan","estimate","customer_explicit_acceptance",
                     "contract","payment","delivery","invoice","customer_conditional_acceptance"):
            r=runtime.verify_case("v2_"+name,key=name)
            h=handoff(r)
            for field in ("verification_target","target_reference","backend_validation_result",
                "diagnostic_status","human_approval_status","provenance","verification_checks",
                "issues","evidence_refs","blocking_reasons","responsible_role_candidates",
                "recommended_actions","revalidation_required","execution_enabled","limitations"):
                self.assertIn(field,h)
            self.assertFalse(h["execution_enabled"])
        self.assertEqual(before,assets)

class DemoV02Tests(unittest.TestCase):
    def test_T40_D_and_E_complete_and_measured(self):
        from run_verification_offline import demo
        d=demo("D")
        self.assertEqual("IMPLEMENTED",d["implementation_status"])
        self.assertEqual("REVIEW_REQUIRED",d["result"]["diagnostic_status"])
        self.assertIn("Negotiator",[i["responsible_role"] for i in d["result"]["diagnostics"]])
        e=demo("E")
        self.assertEqual("IMPLEMENTED",e["implementation_status"])
        self.assertEqual(2,len(e["cases"]))
        self.assertEqual(["FAIL","REVIEW_REQUIRED"],[c["result"]["diagnostic_status"] for c in e["cases"]])
        for item in (d,)+tuple(e["cases"]):
            self.assertFalse(item["result"]["execution_enabled"])
            self.assertEqual(0,item["result"]["call_ledger"]["actual_external_calls"])

class IntegrityV02Tests(unittest.TestCase):
    def test_X08_original_producer_package_remains_review_required(self):
        import json,hashlib
        from pathlib import Path
        root=Path(__file__).resolve().parents[3]
        original=root.parent/"06_PRODUCER_AGENT/agent-service/producer_references/producer-original.json"
        if not original.exists():self.skipTest("Producer source unavailable; X08 NOT_TESTED")
        before=original.read_bytes()
        self.assertEqual("a03b7e48fcf87d3eb6fc52c83e9325e6efca10b72239af0b40c7b9304b4c3f04",hashlib.sha256(before).hexdigest())
        doc=json.loads(before)
        self.assertEqual("REVIEW_REQUIRED",doc["package_metadata"]["status"])
        self.assertEqual(["P00-BASE","P01-NORMAL","P02-MISSING","P03-NO-EVIDENCE","P04-SCHEDULE","P05-BUDGET","P06-RISK"],
                         [c["case_id"] for c in doc["scenarios"]])
        Runtime().verify_case("v2_production_plan")
        self.assertEqual(before,original.read_bytes())

    def test_step02_fixtures_and_contracts_preserved(self):
        import json,hashlib
        from pathlib import Path
        root=Path(__file__).resolve().parents[3]
        baseline=json.loads((root/"docs/verification/evidence/20261204T072131278902Z-report.json").read_text())
        for path,expected in baseline["source_sha256"].items():
            if path.endswith((".json","pins.py")):
                with self.subTest(path=path):self.assertEqual(expected,hashlib.sha256((root/path).read_bytes()).hexdigest())

    def test_v02_replay_conflict_and_return_value_isolation(self):
        runtime=Runtime()
        a=runtime.verify_case("v2_email",key="same")
        a["verification_checks"][0]["result"]="FAIL"
        b=runtime.verify_case("v2_email",key="same")
        self.assertEqual("PASS",b["diagnostic_status"])
        self.assertEqual(1,b["call_ledger"]["mock_calls"])
        self.assertEqual(1,b["call_ledger"]["replayed_calls"])
        self.assertEqual(0,b["call_ledger"]["blocked_calls"])
        self.assertEqual([],b["handoff_requests"])
        c=runtime.verify_case("v2_estimate",key="same")
        self.assertEqual("FAIL",c["diagnostic_status"])
        self.assertEqual(1,c["call_ledger"]["blocked_calls"])

    def test_customer_estimate_link_and_duplicate_contract(self):
        for name,code in (("v2_customer_wrong_estimate","VER_ESTIMATE_BINDING"),
                          ("v2_customer_duplicate_contract","VER_CONTRACT_DUPLICATE"),
                          ("v2_customer_internal_approval","VER_INTERNAL_APPROVAL")):
            r=Runtime().verify_case(name)
            self.assertNotEqual("PASS",r["diagnostic_status"])
            self.assertIn(code,[i["code"] for i in r["diagnostics"]])

    def test_failed_check_status_is_preserved_in_handoff(self):
        from verification.multi_target import handoff
        r=Runtime().verify_case("v2_amount_tampered")
        self.assertEqual("passed",r["backend_validation"]["response"]["data"]["result"])
        h=handoff(r)
        self.assertEqual("FAIL",h["diagnostic_status"])
        self.assertIn("FAIL",[c["result"] for c in h["verification_checks"]])

    def test_v02_manifest_tampering_and_input_cannot_override_registry(self):
        from pathlib import Path
        from unittest.mock import patch
        from verification.multi_target import load_cases
        original=Path.read_bytes
        def corrupted(path):
            data=original(path)
            return data+b" " if path.name=="manifest_v02.json" else data
        with patch.object(Path,"read_bytes",corrupted):
            r=Runtime().verify_case("v2_email")
        self.assertEqual("FAIL",r["diagnostic_status"])
        self.assertEqual(0,r["call_ledger"]["mock_calls"])
        data=load_cases()["fixtures/multi_target_v02.json"]["cases"]["v2_email"]["input"]
        data["approved"]=True
        r=Runtime().verify(data,scenario="v2_email")
        self.assertEqual("FAIL",r["diagnostic_status"])
        self.assertEqual(0,r["call_ledger"]["mock_calls"])

class CoverageV02Tests(unittest.TestCase):
    def test_each_check_has_one_unambiguous_final_result(self):
        from verification.multi_target import handoff
        r=Runtime().verify_case("v2_source_hash")
        checks=r["verification_checks"]
        self.assertEqual(len(checks),len({x["check_id"] for x in checks}))
        self.assertEqual("FAIL",next(x["result"] for x in checks if x["check_id"]=="source"))
        self.assertTrue(handoff(Runtime().verify_case("v2_email"))["responsible_role_candidates"])
