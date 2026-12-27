"""How much time do tracing and the breaker add to DEVA's tools?

    python -m silentguard.deva_eval.timing             (one pass, validation tables only)
    python -m silentguard.deva_eval.timing --reps 10
    python -m silentguard.deva_eval.timing --report-only

Three modes on the same table: `plain` (DEVA's tools alone), `traced` (every step profiled, breaker off)
and `breaker` (traced, and halted at the first serious flag). Only the two `_run` calls are timed:
copying, hashing and writing run records are left out. The mode order rotates from table to table.
A halted run does less work, so overhead is reported for halted and not-halted tables separately.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import shutil
import tempfile
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from silentguard.deva_eval.breaker import Breaker
from silentguard.deva_eval.harness import MANIFEST, ROOT
from silentguard.deva_eval.tracer import ENGINEER_STEPS, PREPROCESS_STEPS, Trace, traced
from silentguard.operators.deva import tools

REPORTS = ROOT / "experiments" / "deva" / "reports"
RAW = REPORTS / "timing_v1_validation_runs.csv"
SUMMARY = REPORTS / "timing_v1_validation.csv"
TESTS = REPORTS / "timing_v1_validation_tests.csv"
MODES = ("plain", "traced", "breaker")
SEED, RESAMPLES = 42, 10_000


def time_run(source: Path, mode: str) -> dict:
    """Time both tools once on a throw-away copy of `source`."""
    pre_tool, fe_tool = tools()
    breaker = Breaker() if mode == "breaker" else None
    with tempfile.TemporaryDirectory() as work:
        local = Path(work) / Path(source).name
        shutil.copyfile(source, local)

        def call(tool, steps, trace, args):
            if mode == "plain":
                return json.loads(tool._run(*args))
            if breaker:
                breaker.watch(trace)
            with traced(tool, steps, trace):
                return json.loads(tool._run(*args))

        with contextlib.redirect_stdout(io.StringIO()):
            start = time.perf_counter()
            trace = Trace("preprocessing")
            report = call(pre_tool, PREPROCESS_STEPS, trace, (str(local), local.name))
            if "error" not in report:
                trust = trace.steps[-1]["cumulative_trust"] if trace.steps else 1.0
                trace = Trace("feature_engineering", trust=trust, first_step=len(trace.steps) + 1)
                report = call(fe_tool, ENGINEER_STEPS, trace,
                              (report["preprocessed_file_path"], report["preprocessed_file_name"]))
            seconds = time.perf_counter() - start

    halted = bool(breaker and breaker.halted)
    status = "halted" if halted else "tool_error" if "error" in report else "ok"
    return {"seconds": seconds, "status": status}


def summarise(runs: pd.DataFrame) -> pd.DataFrame:
    """Per set and per group of tables: median over repeats, then totals and per-table ratios to plain.

    Natural and injected tables are never pooled. `halted` is what the breaker did on that table."""
    per_table = runs.groupby(["set", "table_id", "mode"])["seconds"].median().unstack("mode")
    halted = runs[runs["mode"] == "breaker"].groupby("table_id")["status"].agg(lambda s: (s == "halted").any())
    per_table["halted"] = per_table.index.get_level_values("table_id").map(halted)

    out = []
    for kind in ("natural", "injected"):
        for label, was_halted in (("not halted", False), ("halted", True)):
            group = per_table[(per_table.index.get_level_values("set") == kind) & (per_table["halted"] == was_halted)]
            if group.empty:
                continue
            row = {"set": kind, "tables": label, "n": len(group),
                   "reps": int(runs.groupby(["table_id", "mode"]).size().min())}
            for mode in MODES:
                row[f"{mode}_total_s"] = round(group[mode].sum(), 2)
            for mode in MODES[1:]:
                row[f"{mode}_median_ratio"] = round((group[mode] / group["plain"]).median(), 2)
            out.append(row)
    return pd.DataFrame(out)


def holm(p_values: list) -> list:
    """Holm step-down adjusted p-values, in the order given."""
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    adjusted, worst = [0.0] * len(p_values), 0.0
    for rank, i in enumerate(order):
        worst = max(worst, min(1.0, (len(p_values) - rank) * p_values[i]))
        adjusted[i] = worst
    return adjusted


def tests(runs: pd.DataFrame) -> pd.DataFrame:
    """Paired Wilcoxon on per-table median times (Holm over all rows), and a 95% interval for the
    median ratio from resampling base tables. Repeats are reduced to one median first, so a table
    counts once however often it was timed."""
    from scipy.stats import wilcoxon
    manifest = pd.read_csv(MANIFEST).set_index("table_id")
    per_table = runs.groupby(["set", "table_id", "mode"])["seconds"].median().unstack("mode").reset_index()
    halted = set(runs[(runs["mode"] == "breaker") & (runs["status"] == "halted")]["table_id"])
    per_table["tables"] = np.where(per_table["table_id"].isin(halted), "halted", "not halted")
    per_table["base_id"] = per_table["table_id"].map(manifest["base_id"])
    out = []
    for (kind, label), group in per_table.groupby(["set", "tables"], sort=False):
        for mode, against in (("traced", "plain"), ("breaker", "plain"), ("breaker", "traced")):
            ratio = group[mode] / group[against]
            clusters = [g.to_numpy() for _, g in ratio.groupby(group["base_id"])]
            rng = np.random.default_rng(SEED)
            medians = [np.median(np.concatenate([clusters[i] for i in rng.integers(0, len(clusters), len(clusters))]))
                       for _ in range(RESAMPLES)]
            low, high = np.percentile(medians, [2.5, 97.5])
            out.append({"set": kind, "tables": label, "compare": f"{mode} / {against}", "n": len(group),
                        "base_tables": len(clusters), "median_ratio": round(float(ratio.median()), 3),
                        "low": round(float(low), 3), "high": round(float(high), 3),
                        "p": float(wilcoxon(group[mode], group[against]).pvalue) if len(group) > 1 else 1.0})
    result = pd.DataFrame(out)
    result["p_holm"] = holm(list(result["p"]))
    return result


def report(runs: pd.DataFrame) -> None:
    for path, table in ((SUMMARY, summarise(runs)), (TESTS, tests(runs))):
        table.to_csv(path, index=False)
        print(table.to_string(index=False), end="\n\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--report-only", action="store_true", help="recompute the tables from the saved times")
    args = parser.parse_args()
    if args.report_only:
        report(pd.read_csv(RAW))
        return
    warnings.filterwarnings("ignore")
    manifest = pd.read_csv(MANIFEST)
    tables = list(manifest[manifest["split"] == "validation"].itertuples())   # held-out is never opened here

    for mode in MODES:                                  # warm-up, not counted: first imports are slow
        time_run(ROOT / tables[0].local_path, mode)

    rows = []
    REPORTS.mkdir(parents=True, exist_ok=True)
    for rep in range(1, args.reps + 1):
        for index, table in enumerate(tables):
            turn = (index + rep) % len(MODES)
            for mode in MODES[turn:] + MODES[:turn]:
                rows.append({"set": "injected" if table.table_id.startswith("inj-") else "natural",
                             "table_id": table.table_id, "rep": rep, "mode": mode,
                             **time_run(ROOT / table.local_path, mode)})
            print(rep, index + 1, "of", len(tables), table.table_id, flush=True)
        pd.DataFrame(rows).to_csv(RAW, index=False, float_format="%.4f")   # keep each finished pass

    report(pd.DataFrame(rows))


if __name__ == "__main__":
    main()
