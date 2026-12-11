"""DEVA's unchanged tools are run on small made-up tables. Each known defect (P01-P14, see
reports/deva_failure_surface.md) must raise a warning, and clean tables must raise none.

These show that the checks work on cases written for them, not how often DEVA fails in real use.
"""
import unittest

import numpy as np
import pandas as pd

from silentguard.checks.rules import check_step, warnings_of
from silentguard.operators.deva import engineer, preprocess, through_csv


def flagged(evidence) -> set:
    return {result.name for result in warnings_of(check_step(evidence))}


class DevaDefects(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(42)

    def assertFlags(self, table, expected):
        _, evidence = preprocess(table)
        self.assertIn(expected, flagged(evidence))

    def test_p01_price_column_dropped_as_an_id(self):
        n = 200
        self.assertFlags(pd.DataFrame({"price": self.rng.normal(50, 10, n).round(6),
                                       "qty": self.rng.integers(1, 5, n)}), "columns_removed")

    def test_p02_column_dropped_for_having_id_in_its_name(self):
        values = np.r_[np.arange(95) / 7.0, np.arange(5) / 7.0]
        self.assertFlags(pd.DataFrame({"paid_amount": values, "x": self.rng.integers(0, 3, 100)}),
                         "columns_removed")

    def test_p03_dates_turned_into_digit_strings(self):
        dates = pd.Series(pd.date_range("2020-01-01", periods=30).strftime("%Y-%m-%d")).repeat(4)
        self.assertFlags(pd.DataFrame({"order_date": dates.reset_index(drop=True),
                                       "v": self.rng.integers(0, 3, 120)}), "dates_not_kept")

    def test_p04_leading_zeros_lost(self):
        codes = self.rng.choice(["02134", "10001", "90210", "00501", "60601"], 100)
        self.assertFlags(pd.DataFrame({"zip": codes, "v": self.rng.integers(0, 3, 100)}),
                         "leading_zeros_lost")

    def test_p05_unreadable_entries_replaced_with_a_constant(self):
        values = [str(x) for x in self.rng.integers(10, 100, 85)] + ["N/A"] * 15
        self.assertFlags(pd.DataFrame({"amount": values, "u": np.arange(100) % 97}),
                         "unreadable_values_replaced")

    def test_p06_large_values_clipped(self):
        amounts = np.r_[self.rng.lognormal(3, 0.5, 970), self.rng.lognormal(7, 0.3, 30)].round(0)
        self.assertFlags(pd.DataFrame({"amount": amounts, "k": self.rng.integers(0, 50, 1000)}),
                         "different_values_merged")

    def test_p07_repeated_events_removed(self):
        self.assertFlags(pd.DataFrame({"store": ["s1"] * 6 + ["s2"] * 4, "amount": [2.0] * 6 + [3.0] * 4,
                                       "z": [1, 2] * 5}), "rows_removed")

    def test_p08_and_p13_missing_values_filled_without_a_flag(self):
        x = self.rng.normal(0, 1, 2000).round(1)
        y = (2 * x + self.rng.normal(0, 0.5, 2000)).round(1)
        y[x > 0.3] = np.nan
        self.assertFlags(pd.DataFrame({"x": x, "y": y, "c": self.rng.choice(["u", "v"], 2000)}),
                         "values_filled_in")

    def test_p09_different_categories_merged(self):
        values = self.rng.choice(["C++", "C#", "C", "AT&T", "ATT"], 500)
        self.assertFlags(pd.DataFrame({"lang": values, "v": self.rng.integers(0, 3, 500)}),
                         "different_values_merged")

    def test_p10a_dates_label_encoded_after_the_csv_hand_off(self):
        dates = ["05 January 2020", "17 February 2020", "09 March 2020", "21 April 2020"]
        table = pd.DataFrame({"when": self.rng.choice(dates, 300), "v": self.rng.integers(0, 3, 300)})
        cleaned, _ = preprocess(table)
        _, evidence = engineer(through_csv(cleaned))
        self.assertIn("dates_not_kept", flagged(evidence))

    def test_p11_scores_encoded_in_text_order(self):
        table = pd.DataFrame({"score": self.rng.integers(1, 11, 300)})
        _, evidence = engineer(table)
        self.assertIn("order_changed", flagged(evidence))

    def test_p14_constant_column_dropped(self):
        self.assertFlags(pd.DataFrame({"status": ["ok"] * 100, "v": self.rng.integers(0, 9, 100)}),
                         "columns_removed")


class CleanControls(unittest.TestCase):
    def controls(self):
        for seed in range(5):
            rng = np.random.default_rng(seed)
            table = pd.DataFrame({
                "city": rng.choice(["Pune", "Delhi", "Mumbai"], 300),
                "units": rng.integers(0, 10, 300),
                "price": rng.integers(100, 200, 300),
                "member": rng.choice(["yes", "no"], 300),
            }).drop_duplicates().reset_index(drop=True)
            yield seed, table

    def test_clean_tables_raise_no_warning(self):
        for seed, table in self.controls():
            with self.subTest(seed=seed):
                cleaned, first = preprocess(table)
                _, second = engineer(through_csv(cleaned))
                self.assertEqual(flagged(first), set())
                self.assertEqual(flagged(second), set())

    def test_the_original_table_is_not_changed(self):
        _, table = next(self.controls())
        copy = table.copy()
        preprocess(table)
        engineer(table)
        pd.testing.assert_frame_equal(table, copy)


if __name__ == "__main__":
    unittest.main()
