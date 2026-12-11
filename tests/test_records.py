import tempfile
import unittest
from pathlib import Path

from silentguard.evaluation.records import (CheckResult, Grade, RecordError, StepRecord, Task,
                                            TrialRecord, append_jsonl, read_jsonl)


def trial(**changes):
    data = {"run_id": "r1", "task_id": "t1", "trial": 1, "delivered": True, "answer": "42"}
    data.update(changes)
    return TrialRecord.from_dict(data)


class RecordTests(unittest.TestCase):
    def test_round_trip_through_a_file(self):
        step = StepRecord(run_id="r1", task_id="t1", trial=1, step=1, operator="Query", ok=True,
                          rows_before=10, rows_after=8, checks=[{"name": "row_loss", "result": "fail"}])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "run" / "steps.jsonl"
            append_jsonl(path, step)
            loaded = read_jsonl(path, StepRecord)
        self.assertEqual(loaded, [step])
        self.assertIsInstance(loaded[0].checks[0], CheckResult)

    def test_bad_trials_are_rejected(self):
        for changes in ({"answer": None}, {"delivered": False}, {"trial": 0}, {"trial": True},
                        {"breaker_action": "explode"}, {"breaker_action": "stop"}, {"tokens": -1},
                        {"surprise": 1}, {"run_id": " "}):
            with self.subTest(changes=changes), self.assertRaises(RecordError):
                trial(**changes)

    def test_missing_field_is_rejected(self):
        with self.assertRaises(RecordError):
            TrialRecord.from_dict({"run_id": "r1"})

    def test_failed_step_needs_an_error(self):
        with self.assertRaises(RecordError):
            StepRecord(run_id="r1", task_id="t1", trial=1, step=1, operator="Query", ok=False)

    def test_check_and_grade_results_are_limited(self):
        with self.assertRaises(RecordError):
            CheckResult(name="x", result="maybe")
        with self.assertRaises(RecordError):
            Grade(run_id="r1", task_id="t1", trial=1, grader="g", result="pass", score=1.5)

    def test_task_cannot_carry_an_answer_key(self):
        with self.assertRaises(RecordError):
            Task(task_id="t1", benchmark="b", question="q", files=[], metadata={"gold": "42"})

    def test_bad_line_is_reported_with_its_number(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "trials.jsonl"
            append_jsonl(path, trial())
            with path.open("a", encoding="utf-8") as handle:
                handle.write("not json\n")
            with self.assertRaisesRegex(RecordError, "line 2"):
                read_jsonl(path, TrialRecord)


if __name__ == "__main__":
    unittest.main()
