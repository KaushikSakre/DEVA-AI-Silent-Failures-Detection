"""Tests for the DEVA evaluation: each oracle check on a small table where we know the right answer."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from silentguard.deva_eval.harness import run_table
from silentguard.deva_eval.oracle import judge
from silentguard.deva_eval.tracer import column_entropy, info_loss

RNG = np.random.default_rng(42)
N = 120


def base() -> pd.DataFrame:
    """A table DEVA should leave alone: repeated integers and a short category, no dates, no gaps."""
    return pd.DataFrame({"a": RNG.integers(0, 40, N), "b": RNG.integers(0, 9, N),
                         "c": RNG.choice(["red", "green", "blue"], N)})


class OracleTests(unittest.TestCase):
    def verdict(self, table: pd.DataFrame) -> dict:
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "t.csv"
            table.to_csv(source, index=False)
            run_table("t", source, "t-off", runs_dir=Path(folder) / "runs")
            result = judge(Path(folder) / "runs" / "t-off")
        return {**result, "harmful_ids": [c["check"] for c in result["checks"] if c["harmful"]],
                "by_id": {c["check"]: c for c in result["checks"]}}

    def test_clean_table_is_not_flagged(self):
        result = self.verdict(base())
        self.assertEqual(result["harmful_ids"], [])
        self.assertFalse(result["silent_failure"])

    def test_distinct_float_column_dropped_is_disclosed_harm(self):
        table = base().assign(price=RNG.normal(50, 10, N).round(6))
        result = self.verdict(table)
        self.assertIn("C1", result["harmful_ids"])
        self.assertEqual(result["by_id"]["C1"]["evidence"]["columns_lost"], ["price"])
        self.assertTrue(result["by_id"]["C1"]["disclosed"])   # DEVA lists the dropped column

    def test_filled_text_gaps_are_counted_correctly(self):
        table = base()
        table.loc[:9, "c"] = None                 # 10 empty text cells; DEVA fills them and reports 10
        result = self.verdict(table)
        self.assertNotIn("C7", result["harmful_ids"])

    def test_constant_column_drop_is_allowed(self):
        result = self.verdict(base().assign(flag="x"))
        self.assertNotIn("C1", result["harmful_ids"])

    def test_numeric_tokens_lost_is_silent(self):
        table = base()
        table["a"] = table["a"].astype(str)
        table.loc[:17, "a"] = "unknown"          # 18 of 120 entries. Not "N/A": pandas reads that as empty on load
        result = self.verdict(table)
        self.assertEqual(result["by_id"]["C2"]["evidence"]["entries_lost"], {"a": 18})
        self.assertTrue(result["silent_failure"])

    def test_mixed_day_month_dates_flagged(self):
        days = pd.date_range("2020-01-01", periods=N)
        text = [d.strftime("%d/%m/%Y") if i % 2 else d.strftime("%m/%d/%Y") for i, d in enumerate(days)]
        result = self.verdict(base().assign(when=text))
        self.assertTrue(result["by_id"]["C3"]["harmful"])
        self.assertTrue(result["by_id"]["C3"]["evidence"]["columns"]["when"]["day_month_mixed"])

    def test_iso_dates_stripped_flagged(self):
        dates = pd.Series(pd.date_range("2020-01-01", periods=30).strftime("%Y-%m-%d")).repeat(4).reset_index(drop=True)
        result = self.verdict(base().assign(when=dates.to_numpy()))
        self.assertIn("C5", result["harmful_ids"])

    def test_all_columns_removed_is_total_failure_and_loud(self):
        table = pd.DataFrame({"id": [f"row{i}" for i in range(N)], "name": [f"n{i}" for i in range(N)]})
        result = self.verdict(table)
        self.assertTrue(result["by_id"]["C1"]["evidence"]["total_failure"])
        self.assertFalse(result["silent_failure"])   # the second tool failed, so it was not silent


class TracerTests(unittest.TestCase):
    def test_entropy_of_constant_is_zero(self):
        self.assertEqual(column_entropy(pd.Series([1, 1, 1, 1])), 0.0)

    def test_two_equal_values_is_one_bit(self):
        self.assertAlmostEqual(column_entropy(pd.Series(["a", "b", "a", "b"])), 1.0)

    def test_dropped_column_is_full_loss(self):
        before = pd.DataFrame({"x": [1, 2, 3, 4], "y": [1, 1, 2, 2]})
        self.assertAlmostEqual(info_loss(before, before[["y"]]), 0.5)

    def test_no_change_is_no_loss(self):
        before = pd.DataFrame({"x": [1, 2, 3, 4]})
        self.assertEqual(info_loss(before, before.copy()), 0.0)


class ExcelAndProbeTests(unittest.TestCase):
    def test_xlsx_table_runs_through_harness_and_oracle(self):
        """An .xlsx input must go through both tools and the oracle without a crash."""
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "t.xlsx"
            base().to_excel(source, index=False)
            record = run_table("t", source, "t-off", runs_dir=Path(folder) / "runs")
            result = judge(Path(folder) / "runs" / "t-off")
        self.assertEqual(record["status"], "ok")
        self.assertFalse(result["silent_failure"])

    def test_f8_reported_columns_differ_from_saved_columns(self):
        """F8: with a real datetime column in an .xlsx, the reported column count is one short."""
        from silentguard.deva_eval.probes import probe_f8
        with tempfile.TemporaryDirectory() as folder:
            result = probe_f8(Path(folder))
        self.assertTrue(result["confirmed"])
        self.assertEqual(result["datetime_columns_in_saved_file"], ["order_date"])


class InjectTests(unittest.TestCase):
    def table(self) -> pd.DataFrame:
        t = base()
        t["when"] = pd.date_range("2020-01-13", periods=N, freq="D").strftime("%Y-%m-%d")
        return t

    def run_fault(self, fault, rate=0.1, table=None):
        from silentguard.deva_eval.inject import inject
        table = self.table() if table is None else table
        keep = table.copy()
        changed, column = inject(table, fault, rate, np.random.default_rng(1))
        pd.testing.assert_frame_equal(table, keep)          # the base table is never edited
        return changed, column

    def test_numeric_tokens_turn_text_at_the_rate(self):
        changed, column = self.run_fault("numeric_tokens", 0.15)
        bad = pd.to_numeric(changed[column], errors="coerce").isna().sum()
        self.assertEqual(bad, round(0.15 * N))

    def test_missing_rate_blanks_that_share(self):
        changed, column = self.run_fault("missing_rate", 0.3)
        self.assertEqual(changed[column].isna().sum(), round(0.3 * N))

    def test_heavy_tail_multiplies_two_percent(self):
        table = self.table()                                # base() draws new random data on every call
        changed, column = self.run_fault("heavy_tail", 0.02, table)
        moved = int((changed[column] != table[column]).sum())
        self.assertIn(moved, (1, 2))                       # 2 rows chosen; a zero stays zero

    def test_unique_floats_are_all_different_and_constant_is_constant(self):
        changed, column = self.run_fault("all_unique_floats", 1.0)
        self.assertEqual(changed[column].nunique(), N)
        changed, column = self.run_fault("constant_col", 1.0)
        self.assertEqual(changed[column].nunique(), 1)

    def test_duplicates_add_exact_copies(self):
        changed, _ = self.run_fault("duplicates", 0.05)
        self.assertEqual(len(changed), N + round(0.05 * N))
        self.assertEqual(int(changed.duplicated().sum()) >= round(0.05 * N), True)

    def test_date_strip_and_swap(self):
        changed, column = self.run_fault("date_strip", 1.0)
        self.assertEqual(changed[column].iloc[0], "2020-01-13")
        changed, column = self.run_fault("date_swap", 0.5)
        self.assertEqual(changed[column].iloc[0], "13/01/2020")     # even row: day first
        self.assertEqual(changed[column].iloc[1], "01/14/2020")     # odd row: month first

    def test_recipe_not_applied_where_it_does_not_fit(self):
        from silentguard.deva_eval.inject import applicable
        self.assertFalse(applicable(base(), "date_swap"))
        self.assertTrue(applicable(self.table(), "date_swap"))


class VerifyTests(unittest.TestCase):
    def test_changed_file_and_missing_file_are_caught(self):
        from silentguard.deva_eval.harness import sha256
        from silentguard.deva_eval.verify import check_run
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "t.csv"
            base().to_csv(source, index=False)
            run_table("t", source, "t-off", runs_dir=Path(folder) / "runs")
            judge(Path(folder) / "runs" / "t-off")
            runs = Path(folder) / "runs"
            self.assertEqual(check_run("t", sha256(source), source, runs), [])
            (runs / "t-off" / "steps.jsonl").write_text("tampered", encoding="utf-8")
            self.assertIn("hash differs: steps.jsonl", check_run("t", sha256(source), source, runs))
            (runs / "t-off" / "oracle.json").unlink()
            self.assertIn("missing oracle.json", check_run("t", sha256(source), source, runs))
            self.assertIn("no run folder", check_run("none", sha256(source), source, runs))


if __name__ == "__main__":
    unittest.main()
