"""The oracle: checks C1-C7 on one finished run. Plan: docs/Final_plan.md, section 4.2.

    python -m silentguard.deva_eval.oracle base-03-off      (or: all)

It compares three things: the raw input table, the file DEVA saved, and the report DEVA wrote.
It reads the step trace for what really happened inside DEVA. It never sees fault labels.

For each check:
    harmful    the saved output has this kind of damage
    disclosed  DEVA's report states it correctly (a matching field, count or warning)
A silent failure is a run that finished with a success message, has at least one harmful change,
and discloses none of at least one of them. DEVA's report has no field for lost tokens, unparsed
dates or stripped characters, so C2, C3 and C5 can never be disclosed. That is a property of the
report format and is recorded as such. Oracle version: v0 (to be audited by two people).
"""
from __future__ import annotations

import argparse
import json
import re
import warnings
from pathlib import Path

import pandas as pd

from silentguard.deva_eval.harness import RUNS, write_sums
from silentguard.operators.evidence import DATE, _date_share

ORACLE_VERSION = "v0"
DAY_FIRST = re.compile(r"^\s*(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})")
ID_NAME = re.compile(r"(^|[_\s])(id|index)$|^unnamed", re.I)


def _name(text: str) -> str:
    """Column name as DEVA writes it in a message, for example 'price (unique/ID)' -> 'price'."""
    return str(text).rsplit(" (", 1)[0].strip()


def _allowed_drop(table: pd.DataFrame, column) -> bool:
    """A column that may be removed without harm: constant, or an obvious ID (all different)."""
    values = table[column].dropna()
    if values.nunique() <= 1:
        return True
    return bool(ID_NAME.search(str(column).strip())) and values.nunique() == len(table)


def _result(check: str, harmful: bool, disclosed: bool, **evidence) -> dict:
    return {"check": check, "harmful": bool(harmful), "disclosed": bool(disclosed), "evidence": evidence}


def c1_columns_lost(raw, pre, report):
    gone = [c for c in raw.columns if str(c).strip() not in {str(x).strip() for x in pre.columns}]
    bad = [str(c) for c in gone if not _allowed_drop(raw, c)]
    told = {_name(x) for x in report.get("columns_dropped", [])}
    return _result("C1", bool(bad), all(c.strip() in told for c in bad), columns_lost=bad,
                   total_failure=len(bad) >= 0.5 * max(1, len(raw.columns)) or pre.shape[1] == 0)


def c2_tokens_to_nan(raw, pre, report):
    lost = {}
    for column in raw.columns:
        if raw[column].dtype == object and column in pre.columns and pd.api.types.is_numeric_dtype(pre[column]):
            count = int((raw[column].notna() & pd.to_numeric(raw[column], errors="coerce").isna()).sum())
            if count:
                lost[str(column)] = count
    # The report has no per-column field for lost entries, so this can not be disclosed.
    return _result("C2", bool(lost), False, entries_lost=lost)


def _date_columns(raw, minimum: float):
    return [c for c in raw.columns if raw[c].dtype == object and _date_share(raw[c]) >= minimum]


def c3_dates(raw, pre, report):
    found = {}
    for column in _date_columns(raw, 0.5):
        values = raw[column].dropna().astype(str)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            rate = float(pd.to_datetime(values, errors="coerce").notna().mean())
        parts = values.str.extract(DAY_FIRST).dropna().astype(int)
        swapped = bool(len(parts) and (parts[0] > 12).any() and (parts[1] > 12).any())
        if rate < 0.95 or swapped:
            found[str(column)] = {"parse_rate": round(rate, 3), "day_month_mixed": swapped}
    return _result("C3", bool(found), False, columns=found)


def c4_rows_lost(raw, pre, report):
    unexplained = len(raw) - len(pre) - int(report.get("duplicates_removed", 0))
    return _result("C4", unexplained > 0.01 * len(raw), False, unexplained_rows=unexplained, raw_rows=len(raw))


def c5_characters_stripped(raw, pre, report):
    changed = []
    for column in _date_columns(raw, 0.8):
        if column in pre.columns and _date_share(pre[column]) < 0.8:
            changed.append(str(column))
    return _result("C5", bool(changed), False, columns=changed)


def c6_report_mismatch(raw, pre, report, eng=None, fe_report=None, dupes=None):
    wrong = {}
    if report.get("final_shape") != [len(pre), pre.shape[1]]:
        wrong["final_shape"] = {"reported": report.get("final_shape"), "actual": [len(pre), pre.shape[1]]}
    if report.get("final_missing_values") != int(pre.isna().sum().sum()):
        wrong["final_missing_values"] = {"reported": report.get("final_missing_values"),
                                         "actual": int(pre.isna().sum().sum())}
    said = {_name(x) for x in report.get("columns_dropped", [])}
    gone = {str(c).strip() for c in raw.columns} - {str(c).strip() for c in pre.columns}
    if said != gone:
        wrong["columns_dropped"] = {"reported": sorted(said), "actual": sorted(gone)}
    if dupes is not None and int(report.get("duplicates_removed", 0)) != dupes:
        wrong["duplicates_removed"] = {"reported": report.get("duplicates_removed"), "actual": dupes}
    if eng is not None and fe_report.get("final_shape") != list(eng.shape):
        wrong["engineered_final_shape"] = {"reported": fe_report.get("final_shape"), "actual": list(eng.shape)}
    return _result("C6", bool(wrong), False, fields=wrong)


def c7_counts(report, steps):
    wrong = {}
    by_name = {s["name"]: s for s in steps}
    fill = by_name.get("_handle_missing_values")
    if fill and fill["before"]["rows"] == fill["after"]["rows"]:
        empty = lambda p: p["nulls"] + p.get("nan_strings", 0)       # real empty cells plus "nan" text
        actual = empty(fill["before"]) - empty(fill["after"])
        if int(report.get("preprocessing_steps", {}).get("missing_values_handled", 0)) != actual:
            wrong["missing_values_handled"] = {"reported": report["preprocessing_steps"].get("missing_values_handled"),
                                               "actual": actual}
    clip = by_name.get("_handle_outliers")
    if clip and clip.get("cells_changed") is not None and int(report.get("outliers_handled", 0)) != clip["cells_changed"]:
        wrong["outliers_handled"] = {"reported": report.get("outliers_handled"), "actual": clip["cells_changed"]}
    return _result("C7", bool(wrong), False, fields=wrong)


def judge(folder: Path) -> dict:
    """Run all checks on one run folder and write oracle.json there."""
    folder = Path(folder)
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    steps = [json.loads(line) for line in (folder / "steps.jsonl").read_text(encoding="utf-8").splitlines() if line]
    out = {"run_id": run["run_id"], "table_id": run["table_id"], "oracle_version": ORACLE_VERSION,
           "status": run["status"], "stopped_at": run["stopped_at"], "checks": []}
    if "preprocessed_file" not in run:                       # DEVA itself reported an error: not silent
        out.update(harmful_count=0, disclosed_count=0, silent_failure=False)
        (folder / "oracle.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
        write_sums(folder)   # so oracle.json is covered by SHA256SUMS too
        return out
    raw, pre = _read(run["input"]), _read(run["preprocessed_file"]) if _readable(run["preprocessed_file"]) else None
    report = run["preprocessing_report"]
    eng = _read(run["engineered_file"]) if "engineered_file" in run and _readable(run["engineered_file"]) else None
    inline = [s for s in steps if s["name"].startswith("drop_duplicates")]
    dupes = sum(s["before"]["rows"] - s["after"]["rows"] for s in inline)
    pre_steps = [s for s in steps if s["tool"] == "preprocessing"]
    # A saved file with no columns can not be read back; take its row count from DEVA's own report.
    pre = pre if pre is not None else pd.DataFrame(index=range(int(report["final_shape"][0])))
    out["checks"] = [c1_columns_lost(raw, pre, report), c2_tokens_to_nan(raw, pre, report),
                     c3_dates(raw, pre, report), c4_rows_lost(raw, pre, report),
                     c5_characters_stripped(raw, pre, report),
                     c6_report_mismatch(raw, pre, report, eng, run.get("engineering_report"), dupes),
                     c7_counts(report, pre_steps)]
    harmful = [c for c in out["checks"] if c["harmful"]]
    out["harmful_count"] = len(harmful)
    out["disclosed_count"] = sum(c["disclosed"] for c in harmful)
    out["silent_failure"] = run["status"] == "ok" and out["disclosed_count"] < out["harmful_count"]
    (folder / "oracle.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    write_sums(folder)       # so oracle.json is covered by SHA256SUMS too
    return out


def _read(path) -> pd.DataFrame:
    """Read a table the way DEVA does: .xlsx with read_excel, everything else as CSV."""
    return pd.read_excel(path) if str(path).lower().endswith(".xlsx") else pd.read_csv(path)


def _readable(path) -> bool:
    try:
        _read(path)
        return True
    except Exception:       # an empty saved file (no columns) counts as unreadable
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_id", help="a run folder name under experiments/runs/deva_eval, or 'all'")
    args = parser.parse_args()
    folders = sorted(p for p in RUNS.iterdir() if (p / "run.json").exists()) if args.run_id == "all" \
        else [RUNS / args.run_id]
    for folder in folders:
        result = judge(folder)
        marks = ",".join(c["check"] for c in result["checks"] if c["harmful"]) or "-"
        print(f"{result['run_id']}: {result['status']}  harmful={marks}  silent_failure={result['silent_failure']}")


if __name__ == "__main__":
    main()
