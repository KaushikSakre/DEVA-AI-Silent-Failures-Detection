"""Run DEVA's two tools on one table and save everything needed to judge the run.

    python -m silentguard.deva_eval.harness base-03

What is saved (local only, under experiments/runs/deva_eval/<run_id>/):
    run.json     status, paths and hashes, and DEVA's own report JSON word for word
    steps.jsonl  one line per traced step (before/after profile, information lost, trust)
    SHA256SUMS   hashes of the files above and of the saved tables
DEVA's tools are called through their own `_run`, exactly as the app would. Nothing in deva_ai/ changes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from silentguard.deva_eval.tracer import ENGINEER_STEPS, PREPROCESS_STEPS, Trace, traced
from silentguard.operators.deva import tools

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "experiments" / "runs" / "deva_eval"
MANIFEST = ROOT / "experiments" / "deva" / "manifest.csv"


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run_table(table_id: str, source: Path, run_id: str, mode: str = "breaker_off", runs_dir: Path = RUNS,
              breaker=None) -> dict:
    """Run both tools on a copy of `source`. Returns the run record (also written to run.json).
    A `breaker` watches each step and may stop the run (see breaker.py)."""
    folder = Path(runs_dir) / run_id
    work = folder / "work"                       # DEVA writes its output files next to its input
    work.mkdir(parents=True, exist_ok=True)
    local = work / Path(source).name
    shutil.copyfile(source, local)               # the original table is never touched

    pre_tool, fe_tool = tools()
    started = datetime.now(timezone.utc)
    record = {"run_id": run_id, "table_id": table_id, "mode": mode, "level": "tool",
              "started_utc": started.isoformat(timespec="seconds"), "input": str(local),
              "input_sha256": sha256(local), "status": "ok", "stopped_at": None}
    steps = []

    # Tool 1: preprocessing
    trace = Trace("preprocessing")
    if breaker:
        breaker.watch(trace)
    with traced(pre_tool, PREPROCESS_STEPS, trace):
        report = json.loads(pre_tool._run(str(local), local.name))
    steps += trace.steps
    record["preprocessing_report"] = report
    if "error" in report:
        record.update(status="tool_error", stopped_at="preprocessing")
    else:
        record["preprocessed_file"] = report["preprocessed_file_path"]
        record["preprocessed_sha256"] = sha256(report["preprocessed_file_path"])

        # Tool 2: feature engineering, on the file tool 1 saved
        trace = Trace("feature_engineering", trust=steps[-1]["cumulative_trust"], first_step=len(steps) + 1)
        if breaker:
            breaker.watch(trace)
        with traced(fe_tool, ENGINEER_STEPS, trace):
            fe_report = json.loads(fe_tool._run(report["preprocessed_file_path"], report["preprocessed_file_name"]))
        steps += trace.steps
        record["engineering_report"] = fe_report
        if "error" in fe_report:
            record.update(status="tool_error", stopped_at="feature_engineering")
        else:
            record["engineered_file"] = fe_report["engineered_file_path"]
            record["engineered_sha256"] = sha256(fe_report["engineered_file_path"])

    if breaker:
        if breaker.halted:   # DEVA reports the halt as its own error; say what really stopped it
            record.update(status="halted", stopped_at=breaker.halted["tool"], halt=breaker.halted)
        (folder / "flags.jsonl").write_text(
            "".join(json.dumps({"run_id": run_id, **f}) + "\n" for f in breaker.flags), encoding="utf-8")

    record["seconds"] = round((datetime.now(timezone.utc) - started).total_seconds(), 3)
    (folder / "run.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
    with (folder / "steps.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for step in steps:
            handle.write(json.dumps({"run_id": run_id, "table_id": table_id, "mode": mode, **step}) + "\n")
    write_sums(folder)
    return record


def write_sums(folder: Path) -> None:
    """SHA256SUMS: one hash per file in the run folder (so any later edit can be noticed)."""
    lines = [f"{sha256(p)}  {p.relative_to(folder).as_posix()}"
             for p in sorted(folder.rglob("*")) if p.is_file() and p.name != "SHA256SUMS"]
    (folder / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("table_id", help="id from experiments/deva/manifest.csv (base-03), 'all', or 'injected' (inj-* only)")
    args = parser.parse_args()
    manifest = pd.read_csv(MANIFEST).set_index("table_id")
    ids = {"all": list(manifest.index), "injected": [i for i in manifest.index if i.startswith("inj-")]}
    for table_id in ids.get(args.table_id, [args.table_id]):
        row = manifest.loc[table_id]
        try:
            record = run_table(table_id, ROOT / row["local_path"], f"{table_id}-off")
            print(table_id, row["base_table"], "->", record["status"], f"({record['seconds']} s)", flush=True)
        except Exception as exc:   # a crash of our own code must not stop the other tables
            print(table_id, row["base_table"], "-> HARNESS ERROR", type(exc).__name__, exc, flush=True)


if __name__ == "__main__":
    main()
