"""Focused release packaging checks, no live Backend or external business calls."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('snapshot_builder', ROOT / 'scripts/prepare_readonly_snapshot.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class ReleaseReproductionTests(unittest.TestCase):
    def test_snapshot_matches_existing_input_structure(self):
        from test_final_readonly_flow import inputs
        expected = inputs()
        expected.pop('principal')
        self.assertEqual(builder.assemble(), expected)
        self.assertEqual(len(expected), 5)

    def test_tampered_record_is_rejected_without_replacement(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in builder.PINS:
                dest = root / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes((builder.EVIDENCE / name).read_bytes())
            path = root / next(iter(builder.PINS))
            path.write_bytes(path.read_bytes() + b' ')
            with self.assertRaisesRegex(ValueError, 'RECORDED_INPUT_HASH_MISMATCH'):
                builder.assemble(root)

    def test_verification_delayed_import_and_reference_closure(self):
        from verification.multi_target import load_cases
        from verification.runtime import Runtime
        assets = load_cases()
        cases = assets['fixtures/multi_target_v02.json']['cases']
        self.assertTrue(cases)
        # Exercise the formerly missing lazy import and all pinned asset loading.
        result = Runtime().verify_case(next(iter(cases)), key='release-packaging')
        self.assertFalse(result['execution_enabled'])
        self.assertIn('diagnostic_status', result)

    def test_bundled_native_imports(self):
        import finance.workflow_engine
        import negotiator.workflow
        for module in (finance.workflow_engine, negotiator.workflow):
            self.assertTrue(Path(module.__file__).resolve().is_relative_to(ROOT))

    def test_from_env_factory_and_required_configuration_fail_closed(self):
        from integration.service_final_readonly import from_env, APPROVAL_REFERENCE
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'recorded-input.json'
            path.write_text(json.dumps(builder.assemble()), encoding='utf-8')
            env = dict(P2_READ_TOKEN='isolated-reader-not-real',
                P2_AGENT_SERVICE_CLIENT_TOKEN='isolated-client-' + 'x' * 40,
                P2_FINAL_READONLY_INPUT_PATH=str(path),
                P2_FINAL_READONLY_APPROVAL_REFERENCE=APPROVAL_REFERENCE)
            with patch.dict('os.environ', env, clear=True):
                self.assertTrue(callable(from_env()))
            for key in env:
                missing = {k: v for k, v in env.items() if k != key}
                with self.subTest(missing=key), patch.dict('os.environ', missing, clear=True):
                    with self.assertRaises(ValueError):
                        from_env()
            wrong = {**env, 'P2_FINAL_READONLY_APPROVAL_REFERENCE': 'NOT_APPROVED'}
            with patch.dict('os.environ', wrong, clear=True):
                with self.assertRaisesRegex(ValueError, 'AUTHORIZATION_REQUIRED'):
                    from_env()


if __name__ == '__main__':
    unittest.main()
