"""Detector v1: severity rules that look at one DEVA step at a time, using only the table before and after it.

    python -m silentguard.deva_eval.detector     (replays the validation tables, prints rule-by-rule agreement)

It never reads fault labels, the manifest's expected label, or the oracle while it flags. The oracle is used
only afterwards, by `score`, to grade the flags. Serious flags are what a circuit breaker would stop on;
minor flags are logged only (plan, section 4.3). Rules cover oracle checks C1-C5; C6 and C7 compare DEVA's
report with the tables and are not built yet.

Honest note: the rules are the oracle's checks moved to the step where the damage happens, so agreement with
the oracle is partly by construction. What the detector adds is timing (it fires at the step, before saving).
"""
from __future__ import annotations

import json
import re
import shutil
import tempfile
import warnings
from pathlib import Path

import pandas as pd

from silentguard.deva_eval.tracer import PREPROCESS_STEPS, Trace, cells_changed, traced
from silentguard.operators.deva import tools
from silentguard.operators.evidence import _date_share

ROOT = Path(__file__).resolve().parents[2]
THRESHOLDS = ROOT / "experiments" / "deva" / "thresholds.yaml"
REPORT = ROOT / "experiments" / "deva" / "reports" / "detector_v1_validation.csv"
DAY_FIRST = re.compile(r"^\s*(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})")
ID_NAME = re.compile(r"(^|[_\s])(id|index)$|^unnamed", re.I)
DEDUPE = "drop_duplicates (inline)"
RULE_CHECK = {"columns_lost": "C1", "tokens_lost": "C2", "dates_unparsed": "C3", "rows_lost": "C4",
              "date_text_stripped": "C5"}


def load_thresholds(path: Path = THRESHOLDS) -> dict:
    """Read the plain `key: number` lines of thresholds.yaml (no YAML library needed)."""
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            key, value = line.split(":", 1)
            out[key.strip()] = float(value)
    return out


def _flag(step: int, name: str, rule: str, severity: str, observed, threshold, detail: str) -> dict:
    return {"step": step, "name": name, "rule": rule, "severity": severity, "observed": observed,
            "threshold": threshold, "detail": detail, "halt": False}


def _allowed_drop(table: pd.DataFrame, column) -> bool:
    """A column that may go without harm: one value only, or an ID name whose values are all different."""
    values = table[column].dropna()
    return values.nunique() <= 1 or (bool(ID_NAME.search(str(column).strip())) and values.nunique() == len(table))


def detect_step(tool: str, step: int, name: str, before: pd.DataFrame, after: pd.DataFrame, t: dict) -> list:
    """All flags for one step. Rules C1-C5 look only at the preprocessing tool."""
    flags = []
    if tool != "preprocessing":
        return flags

    # C1: columns removed that were not constant or an obvious ID
    gone = [c for c in before.columns if c not in after.columns]
    bad = [str(c) for c in gone if not _allowed_drop(before, c)]
    if bad:
        flags.append(_flag(step, name, "columns_lost", "serious", len(bad), 0, ", ".join(bad[:5])))

    # C4: rows removed, apart from exact duplicates (minor)
    lost = len(before) - len(after)
    if name == DEDUPE:
        if lost > 0:
            flags.append(_flag(step, name, "duplicates_removed", "minor", lost, 0, f"{lost} exact duplicate rows"))
    elif lost > t["rows_lost_share"] * max(1, len(before)):
        flags.append(_flag(step, name, "rows_lost", "serious", lost, t["rows_lost_share"], f"{lost} of {len(before)} rows"))

    # C2: entries that held something but became empty when a text column was made numeric
    if len(before) == len(after):
        lost_cols = {}
        for column in after.columns:
            if column in before.columns and before[column].dtype == object and pd.api.types.is_numeric_dtype(after[column]):
                present = int(before[column].notna().sum())
                count = int((before[column].notna().to_numpy() & after[column].isna().to_numpy()).sum())
                if count and count > t["tokens_lost_share"] * present:
                    lost_cols[str(column)] = count
        if lost_cols:
            flags.append(_flag(step, name, "tokens_lost", "serious", sum(lost_cols.values()), t["tokens_lost_share"],
                               ", ".join(f"{c} {n}" for c, n in lost_cols.items())))

    # C3: date-like text that will not parse cleanly, or mixes day-first and month-first (checked once, on the first step's input)
    if step == 1:
        found = []
        for column in before.columns:
            if before[column].dtype == object and _date_share(before[column]) >= t["date_min_share"]:
                values = before[column].dropna().astype(str)
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    rate = float(pd.to_datetime(values, errors="coerce").notna().mean())
                parts = values.str.extract(DAY_FIRST).dropna().astype(int)
                mixed = bool(len(parts) and (parts[0] > 12).any() and (parts[1] > 12).any())
                if rate < t["date_parse_rate"] or mixed:
                    found.append(f"{column} (parse {rate:.2f}{', day/month mixed' if mixed else ''})")
        if found:
            flags.append(_flag(step, name, "dates_unparsed", "serious", len(found), t["date_parse_rate"], "; ".join(found[:5])))

    # C5: a date column that stopped looking like dates in this step
    stripped = [str(c) for c in before.columns if c in after.columns and before[c].dtype == object
                and _date_share(before[c]) >= t["strip_min_share"] and _date_share(after[c]) < t["strip_min_share"]]
    if stripped:
        flags.append(_flag(step, name, "date_text_stripped", "serious", len(stripped), t["strip_min_share"], ", ".join(stripped[:5])))

    # Minor: clipping and filling empty cells, when small
    cells = max(1, before.shape[0] * before.shape[1])
    if name == "_handle_outliers":
        changed = cells_changed(before, after)
        if changed and changed / cells <= t["clip_minor_share"]:
            flags.append(_flag(step, name, "values_clipped", "minor", changed, t["clip_minor_share"], f"{changed} cells"))
    if name == "_handle_missing_values":
        filled = int(before.isna().sum().sum() - after.isna().sum().sum())
        if filled > 0 and filled / cells <= t["impute_minor_share"]:
            flags.append(_flag(step, name, "values_filled", "minor", filled, t["impute_minor_share"], f"{filled} cells"))
    return flags


def replay(source: Path, thresholds: dict | None = None) -> list:
    """Run DEVA's preprocessing tool once on a copy of `source` and return every flag the detector raises."""
    t = thresholds or load_thresholds()
    flags = []
    with tempfile.TemporaryDirectory() as work:
        local = Path(work) / Path(source).name
        shutil.copyfile(source, local)
        pre_tool, _ = tools()
        trace = Trace("preprocessing", on_step=lambda *a: flags.extend(detect_step(*a, t)))
        with traced(pre_tool, PREPROCESS_STEPS, trace):
            pre_tool._run(str(local), local.name)
    return flags


def score(flags_by_run: dict, oracle_by_run: dict) -> pd.DataFrame:
    """Per check C1-C5: runs where the detector raised a serious flag versus runs the oracle called harmful."""
    rows = []
    for rule, check in RULE_CHECK.items():
        tp = fp = fn = tn = 0
        for run, flags in flags_by_run.items():
            raised = any(f["rule"] == rule and f["severity"] == "serious" for f in flags)
            harmful = any(c["check"] == check and c["harmful"] for c in oracle_by_run[run]["checks"])
            tp, fp = tp + (raised and harmful), fp + (raised and not harmful)
            fn, tn = fn + (harmful and not raised), tn + (not raised and not harmful)
        rows.append({"rule": rule, "check": check, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                     "precision": round(tp / (tp + fp), 3) if tp + fp else None,
                     "recall": round(tp / (tp + fn), 3) if tp + fn else None})
    return pd.DataFrame(rows)


def main() -> None:
    from silentguard.deva_eval.harness import MANIFEST, RUNS, write_sums
    manifest = pd.read_csv(MANIFEST).set_index("table_id")
    flags_by_run, oracle_by_run = {}, {}
    for folder in sorted(RUNS.glob("*-off")):
        oracle = json.loads((folder / "oracle.json").read_text(encoding="utf-8"))
        row = manifest.loc[oracle["table_id"]]
        if row["split"] != "validation" or oracle["status"] != "ok":      # held-out tables are never opened here
            continue
        flags = replay(ROOT / row["local_path"])
        flags_by_run[oracle["run_id"]], oracle_by_run[oracle["run_id"]] = flags, oracle
        (folder / "flags.jsonl").write_text(
            "".join(json.dumps({"run_id": oracle["run_id"], **f}) + "\n" for f in flags), encoding="utf-8")
        write_sums(folder)
        print(oracle["run_id"], len(flags), "flags", flush=True)
    table = score(flags_by_run, oracle_by_run)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(REPORT, index=False)
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
