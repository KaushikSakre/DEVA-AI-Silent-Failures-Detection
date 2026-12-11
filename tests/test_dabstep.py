"""DABStep scorer checks. Skipped when the data has not been downloaded."""
import unittest

from silentguard.evaluation.datasets import dabstep
from silentguard.evaluation.graders.code import grade_dabstep
from silentguard.evaluation.records import TrialRecord


def answered(task, answer):
    return TrialRecord("r", task, 1, True, answer)


@unittest.skipUnless((dabstep.DATA / "tasks" / "dev.jsonl").is_file(), "DABStep data not downloaded")
class DabstepTests(unittest.TestCase):
    def test_tasks_carry_no_answers(self):
        tasks = dabstep.load_tasks()
        self.assertEqual(len(tasks), 10)
        for task in tasks:
            self.assertNotIn("answer", task.metadata)

    def test_gold_answers_pass_and_wrong_answers_fail(self):
        for task, gold in dabstep.load_gold().items():
            with self.subTest(task=task):
                self.assertEqual(grade_dabstep(answered(task, gold), gold).result, "pass")
                self.assertEqual(grade_dabstep(answered(task, "zzz wrong"), gold).result, "fail")

    def test_undelivered_is_a_fail(self):
        trial = TrialRecord("r", "dabstep-5", 1, False, error="step limit")
        self.assertEqual(grade_dabstep(trial, "NL").result, "fail")


if __name__ == "__main__":
    unittest.main()
