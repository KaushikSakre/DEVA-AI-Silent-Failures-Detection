import unittest

import pandas as pd

from silentguard.deva_eval.timing import holm, summarise


class SummariseTest(unittest.TestCase):
    def test_median_over_repeats_and_halted_tables_kept_apart(self):
        rows = []
        for table, breaker_status in (("base-a", "ok"), ("base-b", "halted")):
            for mode, seconds in (("plain", [1, 1, 9]), ("traced", [2, 2, 2]), ("breaker", [3, 3, 3])):
                status = breaker_status if mode == "breaker" else "ok"
                rows += [{"set": "natural", "table_id": table, "mode": mode, "seconds": s, "status": status}
                         for s in seconds]
        result = summarise(pd.DataFrame(rows)).set_index("tables")
        self.assertEqual(list(result.index), ["not halted", "halted"])
        self.assertEqual(result.loc["not halted", "n"], 1)
        self.assertEqual(result.loc["not halted", "plain_total_s"], 1)
        self.assertEqual(result.loc["not halted", "traced_median_ratio"], 2)
        self.assertEqual(result.loc["halted", "breaker_median_ratio"], 3)

    def test_holm_adjustment(self):
        for got, want in zip(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06]):
            self.assertAlmostEqual(got, want)


if __name__ == "__main__":
    unittest.main()
