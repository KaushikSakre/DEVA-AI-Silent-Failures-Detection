"""Grade any cell-level error detector on dirty/clean table pairs: accuracy and cost.

A system under test takes a dirty table (rows of text) and returns the (row, column) cells it
thinks are wrong. It never sees the clean table. Add a Python system to SYSTEMS, or grade the
output of any other program from a CSV file of `row,column` numbers (both from 0, no header row).

A cell is an error when dirty and clean differ after the same text normalisation Raha uses.
Cells are numbered, because column names can differ between the two files.

    python -m silentguard.evaluation.cell_detection dev      # Hospital, Beers
    python -m silentguard.evaluation.cell_detection test     # only once the detector is frozen
    python -m silentguard.evaluation.cell_detection seen     # version 2 on the four tables above
    python -m silentguard.evaluation.cell_detection unseen   # Tax, IMDB; both detectors frozen
    python -m silentguard.evaluation.cell_detection cells hospital flagged.csv
"""
from __future__ import annotations

import csv
import hashlib
import html
import json
import platform
import re
import statistics
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Callable, NamedTuple

from silentguard.checks import cell_errors, cell_errors_v2

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "raw" / "Raha_benchmarks"
REPORTS = ROOT / "experiments" / "deva" / "reports"
LARGE_DATA = ROOT / "raw" / "GIDCL_data"   # the base paper's own copies
SPLITS = {"dev": ("hospital", "beers"), "test": ("flights", "rayyan"),
          "seen": ("hospital", "beers", "flights", "rayyan"), "unseen": ("tax", "imdb")}
REPEATS = 3
FROZEN = ROOT / "experiments" / "deva" / "cell_detector_frozen.json"
FROZEN_V2 = ROOT / "experiments" / "deva" / "cell_detector_v2_frozen.json"


class System(NamedTuple):
    detect: Callable          # rows -> set of (row, column)
    labelled_rows: int = 0    # hand-labelled rows it needs
    model: str = "none"       # language or machine-learned model it calls
    gpu: bool = False


def _rules(names) -> Callable:
    def detect(rows: list) -> set:
        columns = [list(col) for col in zip(*rows)]
        return set().union(*(cell_errors.RULES[name](columns) for name in names))
    return detect


def _systems() -> dict:
    every = tuple(cell_errors.RULES)
    systems = {"empty_only": System(_rules(("empty",))), "all_rules": System(_rules(every))}
    systems.update({f"only_{rule}": System(_rules((rule,))) for rule in every if rule != "empty"})
    # What each rule adds: the score when it is taken away.
    systems.update({f"without_{rule}": System(_rules(tuple(r for r in every if r != rule)))
                    for rule in every})
    systems["v2"] = System(cell_errors_v2.detect)
    return systems


SYSTEMS = _systems()


def normalise(value: str) -> str:
    return re.sub(r"[\t\n ]+", " ", html.unescape(value)).strip()


def read_table(path: Path) -> list:
    """Data rows of a CSV file as lists of normalised text. The header row is left out."""
    with open(path, newline="", encoding="utf-8", errors="replace") as handle:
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


def measure(system: System, rows: list, repeats: int = REPEATS, memory: bool = True) -> tuple:
    """Flagged cells and what they cost: median seconds, then peak memory in a separate run,
    because tracing memory slows the code down. The system gets its own copy of the table."""
    times = []
    for _ in range(repeats):
        table = [list(row) for row in rows]
        started = time.perf_counter()
        flagged = set(system.detect(table))
        times.append(time.perf_counter() - started)
    peak_mb = None   # not measured: tracing slows large tables too much
    if memory:
        tracemalloc.start()
        system.detect([list(row) for row in rows])
        peak_mb = round(tracemalloc.get_traced_memory()[1] / 2**20, 1)
        tracemalloc.stop()
    return flagged, {"seconds": round(statistics.median(times), 3), "peak_mb": peak_mb,
                     "labelled_rows": system.labelled_rows, "model": system.model, "gpu": system.gpu}


def load(name: str) -> tuple:
    folder = (LARGE_DATA if name in SPLITS["unseen"] else DATA) / name
    dirty = read_table(folder / "dirty.csv")
    return dirty, true_errors(dirty, read_table(folder / "clean.csv"))


def run(split: str, systems: dict = SYSTEMS, repeats: int = REPEATS,
        save: Callable = None, memory: bool = True) -> list:
    results = []
    for name in SPLITS[split]:
        dirty, errors = load(name)
        for method, system in systems.items():
            flagged, cost = measure(system, dirty, repeats, memory)
            results.append({"split": split, "dataset": name, "method": method, "rows": len(dirty),
                            **score(flagged, errors), **cost})
            print(name, method, "done", cost["seconds"], "s", flush=True)
            if save:
                save(results)   # large tables take long; keep what has finished
    return results


def read_cells(path: Path) -> set:
    with open(path, newline="", encoding="utf-8") as handle:
        return {(int(row[0]), int(row[1])) for row in csv.reader(handle) if row}


def detector_hash(module=cell_errors) -> str:
    code = Path(module.__file__).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(code).hexdigest()


def _show(value) -> str:
    return "-" if value is None else format(value, ".2f")


def main(split: str) -> None:
    if split == "test" and detector_hash() != json.loads(FROZEN.read_text())["detector_sha256"]:
        raise SystemExit("the detector changed since it was frozen; test tables not scored")
    systems, repeats = SYSTEMS, REPEATS
    if split == "unseen":
        for module, frozen in ((cell_errors, FROZEN), (cell_errors_v2, FROZEN_V2)):
            if detector_hash(module) != json.loads(frozen.read_text())["detector_sha256"]:
                raise SystemExit("a detector changed since it was frozen; unseen tables not scored")
        systems, repeats = {name: SYSTEMS[name] for name in ("empty_only", "v2", "all_rules")}, 1
    REPORTS.mkdir(parents=True, exist_ok=True)
    path = REPORTS / f"cell_detection_{split}.json"

    def save(results: list) -> None:
        report = {"detector_sha256": detector_hash(), "v2_sha256": detector_hash(cell_errors_v2),
                  "python": platform.python_version(), "machine": platform.processor(),
                  "repeats": repeats, "results": results}
        path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    results = run(split, systems, repeats, save, memory=split != "unseen")
    for r in results:
        print(f"{r['dataset']:9s} {r['method']:19s} P={_show(r['precision'])} R={_show(r['recall'])} "
              f"F1={_show(r['f1'])} seconds={r['seconds']:.3f} peak_mb={r['peak_mb']}")


if __name__ == "__main__":
    args = sys.argv[1:] or ["dev"]
    if args[0] == "cells":
        print(json.dumps(score(read_cells(Path(args[2])), load(args[1])[1]), indent=2))
    else:
        main(args[0])
