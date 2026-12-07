"""STEP 02-A 의존성 검증. Negotiator Runtime 또는 NEG-T01~T42 대체가 아님."""

import json
import math
import unittest
from importlib.metadata import version

import rfc8785
from jsonschema import Draft202012Validator


class JCSDependencyTests(unittest.TestCase):
    def test_installed_version(self):
        self.assertEqual(version("rfc8785"), "0.1.4")

    def test_rfc_number_example(self):
        # RFC 8785 3.2.2의 숫자 예제. 기대값은 규격에서 직접 고정한다.
        values = [333333333.33333329, 1e30, 4.50, 2e-3, 1e-27]
        self.assertEqual(rfc8785.dumps(values), b"[333333333.3333333,1e+30,4.5,0.002,1e-27]")

    def test_field_order(self):
        self.assertEqual(rfc8785.dumps({"b": 2, "a": 1}), b'{"a":1,"b":2}')
        self.assertEqual(rfc8785.dumps({"a": 1, "b": 2}), b'{"a":1,"b":2}')

    def test_whitespace_for_unique_keys(self):
        # 표준 파서는 이 정상 입력에만 사용한다. 업무 입력 파서가 아니다.
        self.assertEqual(rfc8785.dumps(json.loads(' { "a" : 1 } ')), b'{"a":1}')

    def test_rag_score(self):
        self.assertEqual(rfc8785.dumps({"score": 0.875}), b'{"score":0.875}')

    def test_one_and_float_one(self):
        self.assertEqual(rfc8785.dumps([1, 1.0]), b'[1,1]')

    def test_negative_zero(self):
        self.assertEqual(rfc8785.dumps(-0.0), b'0')

    def test_utf16_order(self):
        keys = ["\ufb33", "\U0001f600", "\u20ac", "\u00f6", "\u0080", "1", "\r"]
        actual = json.loads(rfc8785.dumps(dict.fromkeys(keys, 1)))
        self.assertEqual(list(actual), ["\r", "1", "\u0080", "\u00f6", "\u20ac", "\U0001f600", "\ufb33"])

    def test_unicode_preserved_without_normalization(self):
        self.assertEqual(rfc8785.dumps("가"), '"가"'.encode("utf-8"))
        self.assertNotEqual(rfc8785.dumps("\u00e9"), rfc8785.dumps("e\u0301"))

    def test_array_order(self):
        self.assertEqual(rfc8785.dumps([2, 1]), b'[2,1]')
        self.assertNotEqual(rfc8785.dumps([2, 1]), rfc8785.dumps([1, 2]))

    def test_nested_objects(self):
        self.assertEqual(rfc8785.dumps([{"z": 0, "a": 1}]), b'[{"a":1,"z":0}]')

    def test_nan_rejected(self):
        with self.assertRaises(rfc8785.CanonicalizationError):
            rfc8785.dumps(math.nan)

    def test_infinity_rejected(self):
        for value in (math.inf, -math.inf):
            with self.subTest(value=value), self.assertRaises(rfc8785.CanonicalizationError):
                rfc8785.dumps(value)

    def test_unsafe_integer_rejected(self):
        for value in (2**53, -(2**53)):
            with self.subTest(value=value), self.assertRaises(rfc8785.CanonicalizationError):
                rfc8785.dumps(value)

    def test_safe_integer_boundary(self):
        self.assertEqual(rfc8785.dumps(2**53 - 1), b'9007199254740991')

    def test_lone_surrogate_value_rejected(self):
        with self.assertRaises((rfc8785.CanonicalizationError, UnicodeError)):
            rfc8785.dumps("\ud800")

    def test_lone_surrogate_key_rejected(self):
        with self.assertRaises((rfc8785.CanonicalizationError, UnicodeError)):
            rfc8785.dumps({"\ud800": 1})

    def test_fractional_amount_schema_characterization(self):
        # 임시 의존성 특성 확인용 Schema이며 공식 금액 계약이 아니다.
        validator = Draft202012Validator({"type": "integer"})
        self.assertFalse(validator.is_valid(0.875))
        self.assertFalse(validator.is_valid(True))
        self.assertTrue(validator.is_valid(1))
        self.assertTrue(validator.is_valid(1.0))

    def test_standard_parser_loses_duplicate_keys(self):
        # 위험 특성 확인: 이 동작은 향후 업무 파서에서 반드시 차단해야 한다.
        self.assertEqual(json.loads('{"a":1,"a":2}'), {"a": 2})


if __name__ == "__main__":
    unittest.main(verbosity=2)
