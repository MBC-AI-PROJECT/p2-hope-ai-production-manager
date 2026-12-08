import copy
import unittest
from experiments.communication_bert.core import validate_input, validate_rows, reviewed_rows


def row(i="s1", split="train", family="f1", text="일정을 알려 주세요."):
    return dict(sample_id=i, split=split, scenario_family_id=family,
                translation_group_id="", language="ko" if any('\uac00'<=c<='\ud7a3' for c in text) else "en", text=text,
                label="question", label_status="provisional", source="ai_synthetic",
                scope="existing_proposal_response", rationale="일정 정보 요청",
                edge_case="none")


class ContractTests(unittest.TestCase):
    def test_reject_empty_and_wrong_type(self):
        for value in ["", "  \n", None, 2, [], {}]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_input(value)

    def test_scope_excludes_new_production(self):
        with self.assertRaises(ValueError):
            validate_input("새 영상을 제작하고 싶습니다.", scope="new_production_inquiry")

    def test_normal_input(self):
        self.assertEqual(validate_input("  확인했습니다.  "), "확인했습니다.")

    def test_family_cross_split_leak(self):
        rows = [row(), row("s2", "test", text="Please explain the next milestone.")]
        self.assertEqual(validate_rows(rows, expected_counts=False)["errors"],["cross_split_scenario_family_id:f1"])

    def test_normalized_duplicate_cross_split(self):
        rows = [row(text="Please confirm timing!"),
                row("s2", "test", "f2", "please CONFIRM timing")]
        self.assertEqual(validate_rows(rows, expected_counts=False)["errors"],["duplicate_text:s1:s2"])

    def test_translation_cross_split(self):
        rows = [row(), row("s2", "test", "f2", "What is the schedule?")]
        for r in rows:
            r["translation_group_id"] = "translation1"
        self.assertEqual(validate_rows(rows, expected_counts=False)["errors"],["cross_split_translation_group_id:translation1"])

    def test_duplicate_id_bad_label_and_schema(self):
        for rows in [[row(), row()], [dict(row(), label="no_response")],
                     [{k:v for k,v in row().items() if k != "scenario_family_id"}]]:
            with self.subTest(rows=rows):
                self.assertTrue(validate_rows(rows, expected_counts=False)["errors"])

    def test_near_duplicate_cross_split(self):
        rows = [row(text="Please explain exactly when the final film will be delivered to our team."),
                row("s2", "test", "f2", "Please explain exactly when the final film will be delivered to the team.")]
        self.assertEqual(validate_rows(rows, expected_counts=False)["errors"],["near_duplicate:s1:s2"])

    def test_clean_control_has_no_leakage_errors(self):
        rows=[row(),row('s2','test','f2','We decline the filming proposal.')]
        self.assertEqual(validate_rows(rows,expected_counts=False)['errors'],[])

    def test_provisional_reviews_block_training(self):
        with self.assertRaises(ValueError):
            reviewed_rows([row()], [])


if __name__ == "__main__":
    unittest.main()
