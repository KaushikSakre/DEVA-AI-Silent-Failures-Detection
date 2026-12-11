"""Tests for counting lost conversions and replaying saved code. No model is needed."""
import tempfile
import unittest
from pathlib import Path

from silentguard.agent.sandbox import run_code
from silentguard.checks.rules import conversion_losses
from silentguard.evaluation.records import StepRecord, TrialRecord
from silentguard.evaluation.replay import replay

# Month-first dates, as in the one real failure found so far (dabench-450).
TABLE = "when,wind\n01/01/2015,1\n02/13/2015,2\n03/25/2015,3\n04/04/2015,4\n"
DAY_FIRST = "print(pd.to_datetime(df['when'], dayfirst=True, errors='coerce').dt.month.tolist())"
CORRECT = "print(pd.to_datetime(df['when']).dt.month.tolist())"


class ReplayTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.table = str(Path(folder.name) / "t.csv")
        Path(self.table).write_text(TABLE, encoding="utf-8")

    def check(self, code):
        return conversion_losses(run_code(code, self.table)["conversions"])

    def test_lost_dates_are_flagged(self):
        result = self.check(DAY_FIRST)
        self.assertEqual(result.result, "fail")
        self.assertIn("lost 2 of 4", result.note)

    def test_a_correct_conversion_passes(self):
        self.assertEqual(self.check(CORRECT).result, "pass")

    def test_no_conversion_is_not_applicable(self):
        self.assertEqual(self.check("print(df['wind'].sum())").result, "na")

    def test_replay_marks_only_the_affected_answer(self):
        trials = [TrialRecord("r", "bad", 1, True, "x"), TrialRecord("r", "good", 1, True, "y")]
        steps = [StepRecord("r", "bad", 1, 1, "python", True, {"code": DAY_FIRST}),
                 StepRecord("r", "good", 1, 1, "python", True, {"code": CORRECT})]
        marked, notes, _ = replay(trials, steps, {"bad": self.table, "good": self.table}, lambda line: None)
        self.assertEqual([t.warned for t in marked], [True, False])
        self.assertEqual(list(notes), [("bad", 1)])
        self.assertEqual([t.answer for t in marked], ["x", "y"])


if __name__ == "__main__":
    unittest.main()
