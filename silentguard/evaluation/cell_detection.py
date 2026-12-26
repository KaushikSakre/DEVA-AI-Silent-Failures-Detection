"""Cell-level error detection score on dirty/clean table pairs. Offline only: it reads the answer key.

A cell is an error when dirty and clean differ after the same text normalisation Raha uses.
Cells are (row number, column number), because column names can differ between the two files.

    python -m silentguard.evaluation.cell_detection dev      # Hospital, Beers
    python -m silentguard.evaluation.cell_detection test     # only once the detector is frozen
"""
from __future__ import annotations

import csv
import hashlib
import html
import json
import re
import sys
import time
from pathlib import Path

from silentguard.checks import cell_errors

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "raw" / "Raha_benchmarks"
REPORTS = ROOT / "experiments" / "deva" / "reports"
SPLITS = {"dev": ("hospital", "beers"), "test": ("flights", "rayyan")}


def normalise(value: str) -> str:
    return re.sub(r"[\t\n ]+", " ", html.unescape(value)).strip()


def read_table(path: Path) -> list:
    """Data rows of a CSV file as lists of normalised text. The header row is left out."""
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    return [[normalise(v) for v in row] for row in rows[1:]]


def true_errors(dirty: list, clean: list) -> set:
    if len(dirty) != len(clean) or any(len(a) != len(b) for a, b in zip(dirty, clean)):
        raise ValueError("dirty and clean tables have different shapes")
    return {(r, c) for r, row in enumerate(dirty) for c, value in enumerate(row) if value != clean[r][c]}


def score(flagged: set, errors: set) -> dict:
    """Precision, recall and F1. A value with nothing to divide by is None, never 0."""
    hit = len(flagged & errors)
    precision = hit / len(flagged) if flagged else None
    recall = hit / len(errors) if errors else None
    f1 = 2 * hit / (len(flagged) + len(errors)) if flagged or errors else None
    return {"flagged": len(flagged), "errors": len(errors), "true_positives": hit,
            "precision": precision, "recall": recall, "f1": f1}


def run(split: str) -> list:
    results = []
    for name in SPLITS[split]:
        dirty = read_table(DATA / name / "dirty.csv")
        errors = true_errors(dirty, read_table(DATA / name / "clean.csv"))
        started = time.perf_counter()
        by_rule = cell_errors.detect_by_rule(dirty)
        seconds = round(time.perf_counter() - started, 2)
        methods = {"empty_only": by_rule["empty"], "all_rules": set().union(*by_rule.values())}
        methods.update({f"rule_{rule}": cells for rule, cells in by_rule.items()})
        for method, cells in methods.items():
            results.append({"split": split, "dataset": name, "method": method, "seconds": seconds,
                            **score(cells, errors)})
    return results


def main(split: str) -> None:
    results = run(split)
    REPORTS.mkdir(parents=True, exist_ok=True)
    code = Path(cell_errors.__file__).read_bytes().replace(b"\r\n", b"\n")
    report = {"detector_sha256": hashlib.sha256(code).hexdigest(), "results": results}
    path = REPORTS / f"cell_detection_{split}.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for r in results:
        shown = " ".join(f"{k}={'-' if r[k] is None else format(r[k], '.2f')}"
                         for k in ("precision", "recall", "f1"))
        print(f"{r['dataset']:9s} {r['method']:18s} flagged={r['flagged']:5d} errors={r['errors']:5d} {shown}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dev")
