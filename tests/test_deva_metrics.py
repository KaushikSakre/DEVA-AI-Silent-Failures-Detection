import unittest

import pandas as pd

from silentguard.deva_eval.metrics import interval, run_row


class MetricsTest(unittest.TestCase):
    def test_a_halt_removes_the_silent_failure_and_the_delivery(self):
        row = run_row({"status": "ok"}, {"harmful_count": 1, "silent_failure": True},
                      {"status": "halted", "halt": {"reason": "columns_lost"}})
        self.assertTrue(row["off_silent"] and row["off_harm_delivered"])
        self.assertFalse(row["on_silent"] or row["on_delivered"] or row["on_harm_delivered"])

    def test_a_crash_is_not_a_delivery(self):
        row = run_row({"status": "tool_error"}, {"harmful_count": 1, "silent_failure": False},
                      {"status": "tool_error"})
        self.assertFalse(row["off_delivered"] or row["off_harm_delivered"] or row["halted"])

    def test_interval_resamples_whole_base_tables(self):
        group = pd.DataFrame({"base_id": ["a", "a", "b", "b"], "x": [True, True, False, False]})
        self.assertEqual(interval(group, "x"), (0.5, 0.0, 1.0))


if __name__ == "__main__":
    unittest.main()
