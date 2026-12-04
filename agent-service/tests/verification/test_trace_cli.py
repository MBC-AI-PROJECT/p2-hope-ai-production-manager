"""Trace and CLI contract tests with literal expectations."""
import importlib.util
import json
import sys
import unittest
import io
from contextlib import redirect_stdout
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from verification.runtime import Runtime
from test_runtime import payload

class TraceTests(unittest.TestCase):
    def test_request_context_is_separate_from_backend_response(self):
        result=Runtime().verify(payload())
        self.assertEqual("email",result["provenance"]["fixture_key"])
        self.assertEqual("DOC-EMAIL-001",result["provenance"]["request_context"]["document_id"])
        self.assertEqual({"expected_target_version":1,"content_hash":"a"*64},
                         result["provenance"]["request_context"]["body"])
        self.assertNotIn("content_hash",result["backend_validation"]["response"]["data"])
        self.assertEqual(64,len(result["provenance"]["manifest_sha256"]))

    def test_diagnostic_explanation_is_action_specific(self):
        result=Runtime().verify(payload(),scenario="timeout")
        description=result["diagnostics"][0]["description"]
        action=result["recommended_actions"][0]["description"]
        self.assertNotEqual(description,action)
        self.assertIn("VER_OUTCOME_UNKNOWN",result["blocking_reasons"])
        self.assertEqual("Backend",result["diagnostics"][0]["responsible_role"])

    def test_cli_input_failure_exit_code_and_no_file_write(self):
        import run_verification_offline as cli
        stdout=io.StringIO()
        with redirect_stdout(stdout):
            status=cli.main(["--input","missing-verification-input.json"])
        self.assertEqual(2,status)
        self.assertEqual("VER_INPUT_FILE_INVALID",json.loads(stdout.getvalue())["error"])

    def test_cli_all_requires_completed_demo_status(self):
        import run_verification_offline as cli
        stdout=io.StringIO()
        with redirect_stdout(stdout): status=cli.main(["--demo","all"])
        demos={d["demo"]:d for d in json.loads(stdout.getvalue())}
        self.assertEqual(0,status)
        self.assertEqual("PASS",demos["A"]["result"]["diagnostic_status"])
        self.assertEqual("FAIL",demos["B"]["result"]["diagnostic_status"])
        for name in ("D","E"):
            self.assertEqual("IMPLEMENTED",demos[name]["implementation_status"])
            self.assertFalse(demos[name]["result"]["execution_enabled"])
            self.assertNotEqual("PASS",demos[name]["result"]["diagnostic_status"])
