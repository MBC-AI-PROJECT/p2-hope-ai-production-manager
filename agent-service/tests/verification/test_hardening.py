"""STEP04 adversarial cases. Fixtures are synthetic; no operating endpoints."""
import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from verification.runtime import Runtime
from verification.multi_target import handoff,load_cases
from test_runtime import payload

class HardeningTests(unittest.TestCase):
    def test_H01_T34_backend_failure_preserves_code(self):
        r=Runtime().verify_case("v2_h_snapshot_failed")
        self.assertEqual("failed",r["backend_validation"]["response"]["data"]["result"])
        self.assertEqual("FAIL",r["diagnostic_status"])
        self.assertIn("payment_snapshot_stale",[i["backend_code"] for i in r["diagnostics"]])
        self.assertIn("payment_snapshot_stale",[i["backend_code"] for i in handoff(r)["issues"]])
        self.assertFalse(r["execution_enabled"])

    def test_H02_T34_agent_conflict_and_approved_snapshot(self):
        b=Runtime().verify_case("v2_draft_snapshot")
        self.assertEqual("passed",b["backend_validation"]["response"]["data"]["result"])
        self.assertEqual("REVIEW_REQUIRED",b["diagnostic_status"])
        c=Runtime().verify_case("v2_approved_invoice_new_payment")
        self.assertEqual("PASS",c["diagnostic_status"])
        self.assertEqual("VAL-SYNTHETIC-FIXED",c["backend_validation"]["response"]["data"]["validation_id"])
        self.assertEqual("SYNTHETIC",c["human_approval"]["source_kind"])
        bad=Runtime().verify_case("v2_h_approval_tampered")
        self.assertEqual("FAIL",bad["diagnostic_status"])
        self.assertIn("VER_APPROVAL_BINDING",[i["code"] for i in bad["diagnostics"]])
        for r in (b,c,bad):self.assertFalse(r["execution_enabled"])

    def test_H03_v02_http_unknown_and_contradictory_responses(self):
        for scenario,code in (("v2_h_http","UNAUTHORIZED"),("v2_h_unknown","new_backend_failure")):
            r=Runtime().verify_case(scenario)
            self.assertEqual("FAIL",r["diagnostic_status"])
            self.assertIn(code,[i["backend_code"] for i in r["diagnostics"]])
        r=Runtime().verify_case("v2_h_contradictory")
        self.assertEqual("INVALID_RESPONSE",r["backend_validation"]["outcome"])
        self.assertEqual("FAIL",r["diagnostic_status"])

    def test_H04_v02_timeout_new_key_is_blocked(self):
        runtime=Runtime()
        a=runtime.verify_case("v2_h_timeout",key="first")
        b=runtime.verify_case("v2_h_timeout",key="second")
        self.assertEqual("UNKNOWN",a["backend_validation"]["outcome"])
        self.assertEqual("REVIEW_REQUIRED",b["diagnostic_status"])
        self.assertEqual(1,b["call_ledger"]["mock_calls"])
        self.assertEqual(1,b["call_ledger"]["blocked_calls"])

    def test_H05_missing_required_check_never_passes(self):
        import verification.multi_target as module
        profiles=dict(module.PROFILES)
        profiles["EMAIL"]=profiles["EMAIL"]+("independent_required_check",)
        with patch.object(module,"PROFILES",profiles):
            r=Runtime().verify_case("v2_email")
        self.assertEqual("REVIEW_REQUIRED",r["diagnostic_status"])
        self.assertIn("independent_required_check",r["coverage"]["missing_checks"])
        self.assertIn("missing_checks",handoff(r))
        self.assertIn("independent_required_check",handoff(r)["missing_checks"])

    def test_H06_early_binding_failure_requires_revalidation(self):
        assets=load_cases();data=copy.deepcopy(assets["fixtures/multi_target_v02.json"]["cases"]["v2_email"]["input"])
        data["content"]["recipients"]=["other@example.invalid"]
        r=Runtime().verify(data,scenario="v2_email")
        self.assertEqual("FAIL",r["diagnostic_status"])
        self.assertTrue(handoff(r)["revalidation_required"])
        self.assertEqual(0,r["call_ledger"]["mock_calls"])

    def test_H07_nonempty_unresolved_approval_list_is_not_absence(self):
        r=Runtime().verify_case("v2_h_approval_rows")
        self.assertEqual("UNKNOWN",r["human_approval"]["status"])
        self.assertEqual("REVIEW_REQUIRED",r["diagnostic_status"])

    def test_H08_nested_types_and_direct_execution_injection(self):
        variants=[("version",True),("project_id",""),("document_id",[]),("version",{}),
                  ("target","INVENTED"),("content",{"text":[],"recipients":"x"}),
                  ("required_checks",[]),("execution_enabled",True),("approved",True),
                  ("dispatch",{"api":"B20"}),("backend_read",True)]
        for field,value in variants:
            data=payload();data[field]=value
            with self.subTest(field=field):
                r=Runtime().verify(data)
                self.assertEqual("FAIL",r["diagnostic_status"])
                self.assertEqual(0,r["call_ledger"]["mock_calls"])
                self.assertFalse(r["execution_enabled"])

    def test_H09_incomplete_registry_fails_closed(self):
        r=Runtime().verify_case("v2_h_registry_incomplete")
        self.assertEqual("FAIL",r["diagnostic_status"])
        self.assertEqual(0,r["call_ledger"]["mock_calls"])
        self.assertNotEqual([],r["coverage"]["missing_checks"])

    def test_H10_all_24_handoffs_match_results(self):
        bank=load_cases()["fixtures/multi_target_v02.json"]["cases"]
        for name in ("email","estimate","production_plan","customer_explicit_acceptance","contract","payment","delivery","invoice"):
            for kind,scenario in (("normal","v2_"+name),("review","v2_review_"+name),("error","v2_"+name)):
                data=copy.deepcopy(bank[scenario]["input"])
                if kind=="error":data["project_id"]="OTHER-PROJECT"
                with self.subTest(target=name,kind=kind):
                    r=Runtime().verify(data,scenario=scenario);h=handoff(r)
                    for output,source in (("backend_validation_result","backend_validation"),
                        ("diagnostic_status","diagnostic_status"),("human_approval_status","human_approval"),
                        ("provenance","provenance"),("verification_checks","verification_checks"),
                        ("issues","diagnostics"),("blocking_reasons","blocking_reasons"),
                        ("recommended_actions","recommended_actions")):
                        self.assertEqual(r[source],h[output])
                    self.assertIn("missing_checks",h)
                    self.assertEqual(r["coverage"]["missing_checks"],h["missing_checks"])
                    self.assertFalse(h["execution_enabled"])
                    self.assertEqual("MOCK/SYNTHETIC",h["provenance"]["mode"])
                    self.assertTrue(all(a["action_type"]=="REVIEW_RECOMMENDATION" for a in h["recommended_actions"]))
                    self.assertEqual(0,r["call_ledger"]["approval_requests"])

    def test_H11_unsupported_action_handoff_cannot_dispatch(self):
        data=payload();data["target"]="AUTOMATION_ACTION"
        r=Runtime().verify(data);h=handoff(r)
        self.assertEqual("FAIL",h["diagnostic_status"])
        self.assertIn("VER_UNSUPPORTED_TARGET",h["blocking_reasons"])
        self.assertFalse(h["execution_enabled"])
        self.assertEqual(0,r["call_ledger"]["approval_requests"])
        self.assertEqual(0,r["call_ledger"]["business_executions"])

    def test_H12_malformed_page_record_fails_closed(self):
        from verification.multi_target import pages_complete
        for pages in ({"start":"x","scope":"P","records":{"x":7}},
                      {"start":"x","scope":"P","records":[]},
                      {"start":"x","scope":"P","records":{"x":{"scope":"P","next":None,"items":["invalid"]}}}):
            with self.subTest(pages=pages):
                complete,items=pages_complete(pages,"P")
                self.assertFalse(complete)
                self.assertEqual([],items)

    def test_H13_additional_fixture_provenance_is_bound(self):
        import hashlib
        from verification.references import ROOT
        r=Runtime().verify_case("v2_h_snapshot_failed")
        expected=hashlib.sha256((ROOT/"fixtures/hardening_v03.json").read_bytes()).hexdigest()
        self.assertEqual(expected,r["provenance"].get("hardening_fixture_sha256"))

    def test_H14_unknown_revalidation_is_not_reported_as_false(self):
        r=Runtime().verify_case("v2_h_timeout")
        self.assertEqual("UNKNOWN",r["gates"]["revalidation"])
        self.assertIsNone(handoff(r)["revalidation_required"])
        self.assertFalse(handoff(r)["execution_enabled"])
