import unittest

from silentguard.evaluation import metrics
from silentguard.evaluation.records import Grade, TrialRecord


def make(rows):
    """rows: (task, trial number, correct or None when not delivered, warned)."""
    trials, grades = [], []
    for task, number, correct, warned in rows:
        delivered = correct is not None
        trials.append(TrialRecord(run_id="r", task_id=task, trial=number, delivered=delivered,
                                  answer="a" if delivered else None, warned=warned,
                                  breaker_action=None if delivered else "stop"))
        grades.append(Grade(run_id="r", task_id=task, trial=number, grader="g",
                            result="pass" if correct else "fail"))
    return trials, grades


# 10 trials: 4 successes, 1 false alarm, 2 silent errors, 2 caught errors, 1 stop
ROWS = ([(f"s{i}", 1, True, False) for i in range(4)] + [("f", 1, True, True)]
        + [(f"e{i}", 1, False, False) for i in range(2)] + [(f"c{i}", 1, False, True) for i in range(2)]
        + [("n", 1, None, False)])


class MetricTests(unittest.TestCase):
    def test_summary_matches_hand_calculation(self):
        result = metrics.summarize(*make(ROWS))
        self.assertEqual(result["counts"], {"success": 4, "false_alarm": 1, "silent_error": 2,
                                            "caught_error": 2, "non_delivery": 1})
        self.assertEqual(result["accuracy"], 0.5)
        self.assertEqual(result["silent_error_rate"], 0.2)
        self.assertEqual(result["non_delivery_rate"], 0.1)
        self.assertEqual(result["detector_precision"], 2 / 3)
        self.assertEqual(result["detector_recall"], 0.5)
        self.assertEqual(result["detector_true_negative_rate"], 0.8)

    def test_empty_denominator_is_none(self):
        result = metrics.summarize(*make([("a", 1, True, False)]))
        self.assertIsNone(result["detector_precision"])
        self.assertIsNone(result["detector_recall"])

    def test_ungraded_or_doubly_graded_trials_are_refused(self):
        trials, grades = make(ROWS)
        with self.assertRaises(ValueError):
            metrics.summarize(trials, grades[:-1])
        with self.assertRaises(ValueError):
            metrics.summarize(trials, grades + grades[:1])
        with self.assertRaises(ValueError):
            metrics.summarize(trials + trials[:1], grades)

    def test_pass_all_k(self):
        rows = [("a", i, True, False) for i in (1, 2, 3)] + [("b", 1, True, False), ("b", 2, False, False),
                                                              ("b", 3, True, False)]
        self.assertEqual(metrics.pass_all_k(*make(rows), k=3), 0.5)
        with self.assertRaises(ValueError):
            metrics.pass_all_k(*make(rows[:-1]), k=3)

    def test_warn_only_accuracy_on_stopped_tasks(self):
        stopping, _ = make([("a", 1, None, False), ("b", 1, True, False)])
        reference = make([("a", 1, True, True), ("a", 2, False, True), ("b", 1, True, False)])
        self.assertEqual(metrics.warn_only_accuracy_on_stopped(stopping, *reference), 0.5)

    def test_bootstrap_interval_is_repeatable_and_contains_the_estimate(self):
        trials, grades = make(ROWS)
        low, high = metrics.bootstrap_interval(trials, grades, "accuracy")
        self.assertEqual((low, high), metrics.bootstrap_interval(trials, grades, "accuracy"))
        self.assertTrue(0 <= low <= 0.5 <= high <= 1)

    def test_mcnemar_exact(self):
        first = {str(i): True for i in range(6)}
        second = {str(i): False for i in range(6)}
        self.assertAlmostEqual(metrics.mcnemar_exact(first, second), 2 / 64)
        self.assertEqual(metrics.mcnemar_exact(first, first), 1.0)

    def test_holm(self):
        adjusted = metrics.holm({"a": 0.01, "b": 0.04, "c": 0.03})
        for name, expected in {"a": 0.03, "b": 0.06, "c": 0.06}.items():
            self.assertAlmostEqual(adjusted[name], expected)


if __name__ == "__main__":
    unittest.main()
