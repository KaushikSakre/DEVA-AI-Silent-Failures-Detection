import unittest

import pandas as pd

from silentguard.deva_eval.audit import COLUMNS, REVIEW, carry_answers


def sheet(*rows):
    return pd.DataFrame([{**{c: "" for c in COLUMNS}, "audit_id": a, "run_id": r, "check": k, **extra}
                         for a, r, k, extra in rows], columns=COLUMNS)


class CarryAnswersTest(unittest.TestCase):
    def test_answers_follow_run_and_check_not_row_number(self):
        old = sheet(("A01", "base-03-off", "C2", {"reviewer1_harmful": "yes"}))
        new = sheet(("A01", "base-01-off", "C1", {}), ("A02", "base-03-off", "C2", {}))
        out = carry_answers(new, old)
        self.assertEqual(list(out["reviewer1_harmful"]), ["", "yes"])
        self.assertEqual(list(out.columns), COLUMNS)

    def test_an_answered_row_that_disappears_stops_the_rebuild(self):
        old = sheet(("A01", "base-03-off", "C2", {REVIEW[0]: "no"}))
        with self.assertRaises(ValueError):
            carry_answers(sheet(("A01", "base-01-off", "C1", {})), old)


if __name__ == "__main__":
    unittest.main()
