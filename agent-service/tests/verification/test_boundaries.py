"""Boundary tests catch manifest bypass, unknown-write retries and output leakage."""
import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from verification.runtime import Runtime
from verification.references import ROOT,load
from verification.contracts import check
from test_runtime import payload

class BoundaryTests(unittest.TestCase):
    def test_timeout_with_new_key_cannot_execute_same_unknown_operation(self):
        runtime=Runtime()
        runtime.verify(payload(),scenario="timeout",key="first")
        result=runtime.verify(payload(),scenario="timeout",key="new-key")
        self.assertEqual(1,result["call_ledger"]["mock_calls"])
        self.assertEqual(1,result["call_ledger"]["blocked_calls"])
        self.assertEqual("REVIEW_REQUIRED",result["diagnostic_status"])

    def test_manifest_tampering_is_blocked_without_external_calls(self):
        original=Path.read_bytes
        def corrupt(path):
            data=original(path)
            return data+b" " if path.name=="manifest.json" else data
        with patch.object(Path,"read_bytes",corrupt):
            result=Runtime().verify(payload())
        self.assertEqual("VER_REFERENCE_INTEGRITY",result["diagnostics"][0]["code"])
        self.assertEqual(0,result["call_ledger"]["mock_calls"])

    def test_fixture_tampering_is_blocked_before_use(self):
        original=Path.read_bytes
        def corrupt(path):
            data=original(path)
            return data.replace(b'"constructed_mock"',b'"backend_read"') if path.name=="cases.json" else data
        with patch.object(Path,"read_bytes",corrupt):
            result=Runtime().verify(payload())
        self.assertEqual("VER_REFERENCE_INTEGRITY",result["diagnostics"][0]["code"])

    def test_all_fixture_results_obey_internal_schema(self):
        assets,_=load()
        for name,case in assets["fixtures/cases.json"]["cases"].items():
            with self.subTest(name=name):
                result=Runtime().verify(case["input"],scenario=name)
                check(result,assets["schemas/output.json"])
                self.assertFalse(result["provenance"]["runtime_rule_version_verified"])
                self.assertIsNone(result["provenance"]["response_rule_version"])

    def test_approved_invoice_keeps_fixed_validation_and_never_executes(self):
        result=Runtime().verify(payload("INVOICE"),scenario="approved_invoice")
        self.assertEqual("PASS",result["diagnostic_status"])
        self.assertEqual("VAL-SYNTHETIC-FIXED",result["backend_validation"]["response"]["data"]["validation_id"])
        self.assertEqual("APPROVED_INVOICE_FIXED_VALIDATION",result["provenance"]["validation_binding_mode"])
        self.assertEqual("APPROVED",result["human_approval"]["status"])
        self.assertFalse(result["execution_enabled"])
        self.assertEqual("INELIGIBLE",result["approval_request_eligibility"])

    def test_failed_checks_do_not_show_document_gate_not_tested(self):
        result=Runtime().verify(payload(),scenario="backend_failed")
        self.assertEqual("FAIL",result["gates"]["document_validation"])

    def test_source_registry_tampering_is_not_caller_verified(self):
        original=Path.read_bytes
        def corrupt(path):
            data=original(path)
            return data.replace(b'"mock_only"',b'"approved"') if path.name=="registry.json" else data
        with patch.object(Path,"read_bytes",corrupt):
            result=Runtime().verify(payload())
        self.assertEqual("FAIL",result["diagnostic_status"])
        self.assertEqual(0,result["call_ledger"]["mock_calls"])

    def test_schema_byte_limit_remains_on_user_input(self):
        data=payload(); data["content"]["text"]="x"*270000
        result=Runtime().verify(data)
        self.assertEqual("FAIL",result["diagnostic_status"])
        self.assertEqual(0,result["call_ledger"]["mock_calls"])

    def test_workflow_is_explicitly_unimplemented_not_b18(self):
        for target in ("PRODUCTION_PLAN","CUSTOMER_RESPONSE","CONTRACT","PAYMENT","DELIVERY"):
            data=payload(); data["target"]=target
            result=Runtime().verify(data)
            self.assertEqual("REVIEW_REQUIRED",result["diagnostic_status"])
            self.assertEqual("VER_WORKFLOW_NOT_IMPLEMENTED",result["diagnostics"][0]["code"])
            self.assertEqual(0,result["call_ledger"]["mock_calls"])
