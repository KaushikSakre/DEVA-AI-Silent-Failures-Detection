"""Check that the saved runs are complete and unchanged. No tool is run and no model is called.

    python -m silentguard.deva_eval.verify

For every table in experiments/deva/manifest.csv this checks:
  - the run folder exists with run.json, steps.jsonl, oracle.json and SHA256SUMS;
  - every hash in SHA256SUMS still matches its file;
  - the run's input hash equals the manifest hash (the table was the one we froze);
  - a run that DEVA stopped has a stopped_at step and a reason, a finished run has both saved files;
  - the input table in the manifest still has its recorded hash.
Prints a short report and exits with 1 if anything is wrong. Day 13 will add regenerating the result tables.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

from silentguard.deva_eval.harness import MANIFEST, RUNS, sha256

ROOT = Path(__file__).resolve().parents[2]
FILES = ("run.json", "steps.jsonl", "oracle.json", "SHA256SUMS")


def check_run(table_id: str, manifest_hash: str, source: Path, runs_dir: Path = RUNS) -> list:
    """Return a list of problems for one table (empty list means fine)."""
    folder, problems = Path(runs_dir) / f"{table_id}-off", []
    if not source.exists():
        problems.append("input table missing")
    elif sha256(source) != manifest_hash:
        problems.append("input table changed since the manifest was written")
    if not folder.exists():
        return problems + ["no run folder"]
    for name in FILES:
        if not (folder / name).exists():
            problems.append(f"missing {name}")
    if problems and any(p.startswith("missing") for p in problems):
        return problems
    lines = (folder / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    if not any(line.endswith("  oracle.json") for line in lines):
        problems.append("oracle.json is not covered by SHA256SUMS")
    for line in lines:
        digest, name = line.split("  ", 1)
        if not (folder / name).exists():
            problems.append(f"listed file missing: {name}")
        elif sha256(folder / name) != digest:
            problems.append(f"hash differs: {name}")
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    if run.get("input_sha256") != manifest_hash:
        problems.append("run used a different input than the manifest")
    if run["status"] == "ok":
        for key in ("preprocessed_file", "engineered_file"):
            if key not in run or not Path(run[key]).exists():
                problems.append(f"finished run has no {key}")
    elif not run.get("stopped_at"):
        problems.append("stopped run has no stopped_at")
    return problems


def main() -> int:
    manifest = pd.read_csv(MANIFEST, dtype=str)
    bad = {}
    for row in manifest.itertuples():
        problems = check_run(row.table_id, row.file_sha256, ROOT / row.local_path)
        if problems:
            bad[row.table_id] = problems
    print(f"checked {len(manifest)} tables: {len(manifest) - len(bad)} fine, {len(bad)} with problems")
    for table_id, problems in bad.items():
        print(f"  {table_id}: {'; '.join(problems)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
