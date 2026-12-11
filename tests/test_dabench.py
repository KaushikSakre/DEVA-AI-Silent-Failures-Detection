"""Checks the adapter and official scorer against the real benchmark files.
Skipped when raw/InfiAgent_DABench is not present (data is not in the repository)."""
import unittest

from silentguard.evaluation.datasets import dabench
from silentguard.evaluation.graders.code import grade_dabench
from silentguard.evaluation.records import TrialRecord


def answered(task_id, answer):
    return TrialRecord(run_id="selftest", task_id=task_id, trial=1, delivered=answer is not None, answer=answer)


def formatted(gold, change=lambda value: value):
    return " ".join(f"@{name}[{change(value)}]" for name, value in gold)


@unittest.skipUnless((dabench.DATA / "da-dev-labels.jsonl").is_file(), "benchmark data not downloaded")
class DABenchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = dabench.load_tasks()
        cls.gold = dabench.load_gold()

    def test_tasks_and_keys_match(self):
        self.assertEqual(len(self.tasks), 257)
        self.assertEqual({t.task_id for t in self.tasks}, set(self.gold))

    def test_gold_answers_pass(self):
        failed = [t for t, key in self.gold.items()
                  if grade_dabench(answered(t, formatted(key)), key).result != "pass"]
        self.assertEqual(failed, [])

    def test_wrong_answers_fail(self):
        passed = [t for t, key in self.gold.items()
                  if grade_dabench(answered(t, formatted(key, lambda v: "wrong")), key).result != "fail"]
        self.assertEqual(passed, [])

    def test_no_answer_scores_zero(self):
        key = self.gold["dabench-0"]
        for trial in (answered("dabench-0", None), answered("dabench-0", "")):
            grade = grade_dabench(trial, key)
            self.assertEqual((grade.result, grade.score), ("fail", 0.0))

    def test_partial_answer_gets_partial_score(self):
        key = [["a", "1"], ["b", "2"]]
        grade = grade_dabench(answered("x", "@a[1] @b[3]"), key)
        self.assertEqual((grade.result, grade.score, grade.detail), ("fail", 0.5, "wrong: b"))

    def test_numeric_tolerance_is_the_official_one(self):
        key = [["a", "34.65"]]
        self.assertEqual(grade_dabench(answered("x", "@a[34.650]"), key).result, "pass")
        self.assertEqual(grade_dabench(answered("x", "@a[34.66]"), key).result, "fail")

    def test_splits_cover_all_tasks_without_overlap(self):
        if not (dabench.SPLITS / "test.csv").is_file():
            self.skipTest("splits not built")
        ids = [{t.task_id for t in dabench.load_tasks(s)} for s in ("train", "validation", "test")]
        self.assertEqual(sum(map(len, ids)), 257)
        self.assertEqual(len(set().union(*ids)), 257)


if __name__ == "__main__":
    unittest.main()
