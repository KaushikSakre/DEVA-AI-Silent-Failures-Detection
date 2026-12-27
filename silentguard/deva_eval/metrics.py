"""Breaker off against breaker on, from the saved validation runs. DEVA is not run again.

    python -m silentguard.deva_eval.metrics

Reads experiments/runs/deva_eval/<table>-off and <table>-on (local) and writes three tables:
    breaker_v1_runs.csv       one row per table
    breaker_v1_intervals.csv  rates off and on, with 95% bootstrap intervals
    breaker_v1_by_fault.csv   injected copies, per fault
Natural and injected tables are never pooled. Copies of one base table are not independent, so the
bootstrap resamples base tables, not runs. The answer key (oracle v0) is NOT audited. A halted run
delivers nothing, so delivery is reported beside the harm it prevents.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from silentguard.deva_eval.harness import MANIFEST, ROOT, RUNS

REPORTS = ROOT / "experiments" / "deva" / "reports"
SEED, RESAMPLES = 42, 10_000
# rate name -> (column with the breaker off, column with it on)
RATES = {"delivered": ("off_delivered", "on_delivered"),
         "silent_failure_delivered": ("off_silent", "on_silent"),
         "harmed_output_delivered": ("off_harm_delivered", "on_harm_delivered")}


def run_row(off_run: dict, oracle: dict, on_run: dict) -> dict:
    """One table, breaker off and on. Delivered means both tools finished and saved their files."""
    halted = on_run["status"] == "halted"
    off_delivered, on_delivered = off_run["status"] == "ok", on_run["status"] == "ok"
    harmful, silent = oracle["harmful_count"] > 0, bool(oracle["silent_failure"])
    return {"off_status": off_run["status"], "on_status": on_run["status"],
            "halt_reason": on_run["halt"]["reason"] if halted else "",
            "harmful": harmful, "halted": halted,
            "off_delivered": off_delivered, "on_delivered": on_delivered,
            "off_silent": silent, "on_silent": silent and not halted,
            "off_harm_delivered": harmful and off_delivered, "on_harm_delivered": harmful and on_delivered}


def interval(group: pd.DataFrame, column: str, minus: str | None = None) -> tuple:
    """Share of runs where `column` is true (or that share minus the share for `minus`), with a
    95% percentile interval from resampling whole base tables."""
    values = group[column].astype(float) - (group[minus].astype(float) if minus else 0)
    sums = values.groupby(group["base_id"]).agg(["sum", "count"]).to_numpy()
    picks = np.random.default_rng(SEED).integers(0, len(sums), (RESAMPLES, len(sums)))
    shares = sums[picks, 0].sum(axis=1) / sums[picks, 1].sum(axis=1)
    low, high = np.percentile(shares, [2.5, 97.5])
    return round(float(values.mean()), 3), round(float(low), 3), round(float(high), 3)


def intervals(runs: pd.DataFrame) -> pd.DataFrame:
    out = []
    for kind, group in runs.groupby("set", sort=False):
        for rate, (off, on) in RATES.items():
            for arm, args in (("off", (off,)), ("on", (on,)), ("on minus off", (on, off))):
                share, low, high = interval(group, *args)
                out.append({"set": kind, "rate": rate, "breaker": arm, "runs": len(group),
                            "base_tables": group["base_id"].nunique(), "share": share, "low": low, "high": high})
    return pd.DataFrame(out)


def by_fault(runs: pd.DataFrame) -> pd.DataFrame:
    injected = runs[runs["set"] == "injected"]
    return injected.groupby(["fault", "negative_control"]).agg(
        runs=("table_id", "size"), off_delivered=("off_delivered", "sum"), on_delivered=("on_delivered", "sum"),
        off_silent=("off_silent", "sum"), on_silent=("on_silent", "sum"), halted=("halted", "sum")).reset_index()


def load() -> pd.DataFrame:
    manifest = pd.read_csv(MANIFEST)
    rows = []
    for table in manifest[manifest["split"] == "validation"].itertuples():   # held-out is never opened here
        def read(arm, name):
            return json.loads((RUNS / f"{table.table_id}-{arm}" / name).read_text(encoding="utf-8"))
        injected = table.table_id.startswith("inj-")
        rows.append({"table_id": table.table_id, "base_id": table.base_id,
                     "set": "injected" if injected else "natural",
                     "fault": table.fault if injected else "", "rate": table.rate if injected else "",
                     "negative_control": bool(table.negative_control) if injected else False,
                     **run_row(read("off", "run.json"), read("off", "oracle.json"), read("on", "run.json"))})
    return pd.DataFrame(rows)


def main() -> None:
    runs = load()
    REPORTS.mkdir(parents=True, exist_ok=True)
    for name, table in (("runs", runs), ("intervals", intervals(runs)), ("by_fault", by_fault(runs))):
        table.to_csv(REPORTS / f"breaker_v1_{name}.csv", index=False)
        if name != "runs":
            print(table.to_string(index=False), end="\n\n")


if __name__ == "__main__":
    main()
