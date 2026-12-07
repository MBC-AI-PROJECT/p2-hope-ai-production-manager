"""Regression checks for important failure modes of the offline validator."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tests.validate_synthetic_data import LAYOUTS, load, payment_and_workflow, verify
from scripts.generate_synthetic_data import generate, round_bps


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="p2-be01-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        generate(self.root)

    def change_json(self, entity, mutate):
        path = self.root / LAYOUTS[entity][0]
        rows = json.loads(path.read_text(encoding="utf-8"))
        mutate(rows)
        path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")

    def failed(self, label, detail):
        results = verify(self.root)["results"]
        result = next(row for row in results if label in row["check"])
        self.assertEqual(result["status"], "FAIL")
        assert "detail" in result
        self.assertIn(detail, result["detail"])

    def test_duplicate_json_key_is_rejected(self):
        path = self.root / LAYOUTS["estimates"][0]
        path.write_text('[{"total_krw": 1, "total_krw": 2}]', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate JSON field"):
            load(self.root)

    def test_generator_rounds_at_half_won(self):
        self.assertEqual(round_bps(300004, 1000), 30000)
        self.assertEqual(round_bps(300005, 1000), 30001)

    def test_rate_price_tampering_is_rejected(self):
        self.change_json("estimates", lambda rows: rows[0]["lines"][0].update(unit_price_krw=1))
        self.failed("단가 버전", "rate snapshot")

    def test_duplicate_payment_allocation_is_rejected(self):
        def duplicate(rows):
            allocations = rows[0]["allocations"]
            allocations.append({**allocations[0], "allocation_id": "ALLOC-DUPLICATE"})

        self.change_json("invoices", duplicate)
        self.failed("건수·기본 키", "allocations: expected 1, got 2")
        with self.assertRaisesRegex(ValueError, "duplicate payment allocation"):
            payment_and_workflow(load(self.root))

    def test_payment_confirmed_after_invoice_is_rejected_in_snapshot(self):
        self.change_json("invoices", lambda rows: rows[0]["confirmed_payment_ids"].append("PAY-003-02"))
        self.failed("중복 배분", "snapshot IDs")

    def test_non_synthetic_email_domain_is_detected(self):
        self.change_json("evaluation", lambda rows: rows[0]["input_payload"].update(test_address="fixture@extra.example.invalid"))
        self.failed("개인정보 패턴", "unexpected email domain")


if __name__ == "__main__":
    unittest.main()
