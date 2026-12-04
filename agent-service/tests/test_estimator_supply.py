"""Supply failure paths use temporary synthetic bytes only."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from hashlib import sha256

import supply_estimator_references as supply
from verify_estimator import select_suite, REFERENCE_TEST


class SupplyTests(unittest.TestCase):
    def test_missing_raw_is_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, 'RAW_MISSING'):
                supply.supply(directory)

    def test_wrong_raw_is_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, 'master-plan.md').write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError, 'RAW_HASH_MISMATCH'):
                supply.supply(directory)

    def test_recipe_and_existing_conflict(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'references').mkdir()
            (root/'raw').mkdir()
            raw = b'synthetic\r\ntext'
            derived = b'synthetic\ntext\n'
            (root/'reference-supply.json').write_text(json.dumps({'files': [{'file': 'sample.md', 'raw_bytes': len(raw), 'raw_sha256': sha256(raw).hexdigest()}]}))
            (root/'references/manifest.json').write_text(json.dumps([{'file':'sample.md','sha256':sha256(derived).hexdigest()}]))
            (root/'raw/sample.md').write_bytes(raw)
            with patch.object(supply, 'ROOT', root):
                self.assertEqual('PASS', supply.supply(root/'raw',root/'references')['verdict'])
                self.assertEqual(derived,(root/'references/sample.md').read_bytes())
                self.assertEqual('PASS', supply.supply(root/'raw',root/'references')['verdict'])
                (root/'references/sample.md').write_bytes(b'preserve')
                with self.assertRaisesRegex(ValueError, 'EXISTING_FILE_CONFLICT'):
                    supply.supply(root/'raw',root/'references')
                self.assertEqual(b'preserve',(root/'references/sample.md').read_bytes())

    def test_scope_partition_preserves_all_cases(self):
        class Case(unittest.TestCase):
            def runTest(self):
                pass
        a,b=Case(),Case()
        a.id=lambda:REFERENCE_TEST
        b.id=lambda:'product.test'
        for scope,count in [('full',2),('product',1),('references',1)]:
            self.assertEqual(count,select_suite(unittest.TestSuite([a,b]),scope).countTestCases())
