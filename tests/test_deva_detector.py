import unittest

import pandas as pd

from silentguard.deva_eval.detector import DEDUPE, detect_step, load_thresholds, score

T = load_thresholds()


def rules(flags, severity="serious"):
    return {f["rule"] for f in flags if f["severity"] == severity}


class DetectStepTests(unittest.TestCase):
    def test_lost_column_is_serious_but_constant_and_id_columns_are_allowed(self):
        before = pd.DataFrame({"a": [1, 2, 3], "const": [7, 7, 7], "row_id": [1, 2, 3], "price": [3, 1, 2]})
        flags = detect_step("preprocessing", 2, "_drop_irrelevant_columns", before, before[["a"]], T)
        self.assertEqual(rules(flags), {"columns_lost"})
        self.assertEqual(flags[0]["detail"], "price")

    def test_tokens_turning_empty_in_a_numeric_conversion(self):
        before = pd.DataFrame({"x": ["1", "2", "n/a", "4"]})
        after = pd.DataFrame({"x": [1.0, 2.0, None, 4.0]})
        self.assertEqual(rules(detect_step("preprocessing", 1, "_convert_numeric_columns", before, after, T)), {"tokens_lost"})

    def test_clean_conversion_is_not_flagged(self):
        before = pd.DataFrame({"x": ["1", "2", "3"]})
        after = pd.DataFrame({"x": [1, 2, 3]})
        self.assertEqual(detect_step("preprocessing", 1, "_convert_numeric_columns", before, after, T), [])

    def test_unexplained_row_loss_is_serious_and_exact_duplicates_are_minor(self):
        before = pd.DataFrame({"a": range(100)})
        self.assertEqual(rules(detect_step("preprocessing", 3, "_handle_x", before, before.iloc[:90], T)), {"rows_lost"})
        flags = detect_step("preprocessing", 2, DEDUPE, before, before.iloc[:90], T)
        self.assertEqual((rules(flags), rules(flags, "minor")), (set(), {"duplicates_removed"}))

    def test_mixed_day_month_dates_flagged_on_first_step_only(self):
        table = pd.DataFrame({"d": ["25/01/2020", "01/25/2020", "03/04/2020", "05/06/2020"]})
        self.assertEqual(rules(detect_step("preprocessing", 1, "_convert_numeric_columns", table, table, T)), {"dates_unparsed"})
        self.assertEqual(detect_step("preprocessing", 2, "_drop_irrelevant_columns", table, table, T), [])

    def test_date_column_stripped_of_characters(self):
        before = pd.DataFrame({"d": ["2020-01-02", "2020-02-03", "2020-03-04"]})
        after = pd.DataFrame({"d": ["20200102", "20200203", "20200304"]})
        self.assertIn("date_text_stripped", rules(detect_step("preprocessing", 3, "_clean_categorical_columns", before, after, T)))

    def test_feature_engineering_steps_are_not_judged(self):
        before = pd.DataFrame({"a": [1, 2], "b": [3, 4]})
        self.assertEqual(detect_step("feature_engineering", 7, "_encode_categorical_features", before, before[["a"]], T), [])


class ScoreTests(unittest.TestCase):
    def test_counts_agree_with_the_oracle(self):
        flags = {"r1": [{"rule": "columns_lost", "severity": "serious"}], "r2": [], "r3": []}
        oracle = {r: {"checks": [{"check": "C1", "harmful": h}]} for r, h in {"r1": True, "r2": True, "r3": False}.items()}
        row = score(flags, oracle).set_index("check").loc["C1"]
        self.assertEqual((row.tp, row.fp, row.fn, row.tn), (1, 0, 1, 1))


if __name__ == "__main__":
    unittest.main()
