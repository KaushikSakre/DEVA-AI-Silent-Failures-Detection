"""The circuit breaker: it must stop a harmful run before a file is saved, and leave a clean one alone."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from silentguard.deva_eval.breaker import Breaker, compare
from silentguard.deva_eval.harness import run_table

RNG = np.random.default_rng(42)
N = 120


def clean() -> pd.DataFrame:
    return pd.DataFrame({"a": RNG.integers(0, 40, N), "b": RNG.integers(0, 9, N),
                         "c": RNG.choice(["red", "green", "blue"], N)})


def run(table: pd.DataFrame, breaker: Breaker) -> tuple:
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "t.csv"
        table.to_csv(source, index=False)
        record = run_table("t", source, "t-on", mode="breaker_on", runs_dir=Path(folder) / "runs", breaker=breaker)
        saved = sorted(p.name for p in (Path(folder) / "runs" / "t-on" / "work").iterdir())
        flags = (Path(folder) / "runs" / "t-on" / "flags.jsonl").read_text(encoding="utf-8")
    return record, saved, [json.loads(line) for line in flags.splitlines()]


class BreakerTests(unittest.TestCase):
    def test_a_clean_table_runs_to_the_end(self):
        breaker = Breaker()
        record, saved, _ = run(clean(), breaker)
        self.assertIsNone(breaker.halted)
        self.assertEqual(record["status"], "ok")
        self.assertIn("engineered_file", record)

    def test_lost_entries_halt_before_anything_is_saved(self):
        table = clean()
        table["price"] = [str(v) for v in RNG.integers(100, 900, N)]
        table.loc[:5, "price"] = "unknown"
        breaker = Breaker()
        record, saved, flags = run(table, breaker)
        self.assertEqual(record["status"], "halted")
        self.assertIn("tokens_lost", breaker.halted["reason"])
        self.assertEqual(saved, ["t.csv"])            # only the copy of the input
        self.assertIn("error", record["preprocessing_report"])
        self.assertEqual(sum(f["halt"] for f in flags), 1)

    def test_compare_keeps_natural_and_injected_apart(self):
        row = {"off_silent": True, "off_harmful": True, "halted": True}
        rows = [{"set": "natural", **row},
                {"set": "injected", "off_silent": False, "off_harmful": False, "halted": True}]
        natural, injected = compare(rows).to_dict("records")
        self.assertEqual((natural["silent_off"], natural["silent_halted"], natural["false_halts"]), (1, 1, 0))
        self.assertEqual((injected["runs"], injected["clean_off"], injected["false_halts"]), (1, 1, 1))


if __name__ == "__main__":
    unittest.main()
