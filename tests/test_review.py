"""Tests for the second score and the review file."""
import unittest

from silentguard.evaluation.graders.code import grade_dabench, grade_dabench_numeric, unchecked_values
from silentguard.evaluation.graders.human import review_text
from silentguard.evaluation.records import Task, TrialRecord

GOLD = [["values", "9.03,9.0"]]


def answered(answer):
    return TrialRecord("r", "t", 1, True, answer)


class ReviewTests(unittest.TestCase):
    def test_numeric_score_accepts_equal_numbers_in_a_list(self):
        trial = answered("@values[9.03, 9.00]")
        self.assertEqual(grade_dabench(trial, GOLD).result, "fail")
        self.assertEqual(grade_dabench_numeric(trial, GOLD).result, "pass")

    def test_numeric_score_still_rejects_wrong_lists(self):
        for answer in ("@values[9.03,9.01]", "@values[9.03]", "@values[9.0,9.03]", "@other[1]", "no format"):
            with self.subTest(answer=answer):
                self.assertEqual(grade_dabench_numeric(answered(answer), GOLD).result, "fail")

    def test_undelivered_stays_a_fail(self):
        trial = TrialRecord("r", "t", 1, False, error="step limit")
        self.assertEqual(grade_dabench_numeric(trial, GOLD).result, "fail")

    def test_values_missing_from_the_key_are_reported(self):
        self.assertEqual(unchecked_values("@values[1] @p_value[0.5]", GOLD), ["p_value"])

    def test_review_shows_input_output_key_and_both_scores(self):
        task = Task("t", "test", "Which values?", ["table.csv"], "@values[list]")
        text = review_text([answered("@values[9.03,9.00]")], [], {"t": task}, {"t": GOLD})
        for piece in ("Which values?", "@values[9.03,9.00]", "values = 9.03,9.0",
                      "Official score: 0/1. Numeric score: 1/1.", "Your verdict"):
            self.assertIn(piece, text)


if __name__ == "__main__":
    unittest.main()
