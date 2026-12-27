"""Day 4: build the audit sheet for the two reviewers.

    python -m silentguard.deva_eval.audit

Takes every harmful check the oracle raised on a VALIDATION table, plus every validation run with no
harmful check (clean controls). Held-out tables are not looked at: the oracle rules are fixed on
validation only (plan, section 9).

Writes
    experiments/deva/audit.csv                    committed: ids, oracle verdict, empty reviewer columns
    experiments/runs/deva_eval/audit_evidence.md  local only: raw-versus-saved examples, may contain table content
Existing reviewer entries in audit.csv are kept when the sheet is rebuilt.
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import pandas as pd

from silentguard.deva_eval.harness import MANIFEST, RUNS
from silentguard.deva_eval.oracle import _name, _read

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / "experiments" / "deva" / "audit.csv"
EVIDENCE = RUNS / "audit_evidence.md"
QUESTIONS = ("Q1 harmful: would an analyst be misled or lose information because of this change? (yes / no / unsure)",
             "Q2 disclosed: does DEVA's report state it correctly? (yes / no / unsure)")
REVIEW = ["reviewer1_harmful", "reviewer1_disclosed", "reviewer2_harmful", "reviewer2_disclosed",
          "final_harmful", "final_disclosed", "note", "timestamp"]
COLUMNS = ["audit_id", "run_id", "table_id", "base_table", "check", "oracle_harmful", "oracle_disclosed",
           "oracle_summary"] + REVIEW


def summary(check: dict) -> str:
    """One short line of what the oracle saw (names and counts only, no table values)."""
    e = check["evidence"]
    if check["check"] == "C1":
        return "columns lost: " + ", ".join(e["columns_lost"]) + (" (total failure)" if e["total_failure"] else "")
    if check["check"] == "C2":
        return "entries turned empty: " + ", ".join(f"{c} {n}" for c, n in e["entries_lost"].items())
    if check["check"] == "C5":
        return "date text stripped in: " + ", ".join(e["columns"])
    return json.dumps(e)[:200]


def examples(check: dict, run: dict) -> list:
    """Raw-versus-saved lines for one flagged check, so a reviewer need not open the files."""
    raw = _read(run["input"])
    try:
        pre = _read(run["preprocessed_file"]) if run.get("preprocessed_file") else None
    except Exception:            # an empty saved file (no columns) cannot be read back
        pre = None
    report, e, out = run["preprocessing_report"], check["evidence"], []
    if check["check"] == "C1":
        reasons = {_name(x): x for x in report.get("columns_dropped", [])}
        for column in e["columns_lost"]:
            values = raw[column].dropna().unique()[:4].tolist()
            out.append(f"- `{column}`: DEVA says `{reasons.get(column, 'not listed')}`; raw has "
                       f"{raw[column].nunique()} distinct of {len(raw)} rows; first values {values}")
    elif check["check"] == "C2" and pre is not None:
        for column in e["entries_lost"]:
            numeric = pd.to_numeric(raw[column], errors="coerce")
            lost = raw.loc[raw[column].notna() & numeric.isna(), column].unique()[:5].tolist()
            out.append(f"- `{column}`: became numeric; entries that turned empty include {lost}")
    elif check["check"] == "C5" and pre is not None:
        for column in e["columns"]:
            out.append(f"- `{column}`: raw {raw[column].head(2).tolist()} -> saved {pre[column].head(2).tolist()}")
    return out


def injected_items(manifest) -> list:
    """Day 8: harmful checks on injected VALIDATION copies that the base table did not have.

    One example per (fault, check) pair, the first by table id, so the sheet reaches about 30 rows. The fault
    name is used only to pick examples; it is not written in the sheet or the evidence file."""
    chosen, seen = [], set()
    for folder in sorted(RUNS.glob("inj-*-off")):
        oracle = json.loads((folder / "oracle.json").read_text(encoding="utf-8"))
        row = manifest.loc[oracle["table_id"]]
        if row["split"] != "validation":
            continue
        base = json.loads((RUNS / f"{row['base_id']}-off" / "oracle.json").read_text(encoding="utf-8"))
        had = {c["check"] for c in base["checks"] if c["harmful"]}
        for check in oracle["checks"]:
            if check["harmful"] and check["check"] not in had and (row["fault"], check["check"]) not in seen:
                seen.add((row["fault"], check["check"]))
                chosen.append((folder, oracle, check))
    return chosen


def carry_answers(table: pd.DataFrame, old: pd.DataFrame) -> pd.DataFrame:
    """Copy reviewers' answers from the old sheet, matched on run and check (row numbers can move).

    Stops if an answered row has no place in the new sheet, so answers are never lost or moved."""
    key = ["run_id", "check"]
    kept = old.fillna("").set_index(key)[REVIEW]
    answered = kept[(kept != "").any(axis=1)]
    gone = [k for k in answered.index if k not in set(zip(table["run_id"], table["check"]))]
    if gone:
        raise ValueError(f"reviewed rows are no longer flagged, sheet left unchanged: {gone}")
    out = table.drop(columns=REVIEW).join(kept, on=key)
    return out[COLUMNS].fillna("")


def main() -> None:
    manifest = pd.read_csv(MANIFEST).set_index("table_id")
    old = pd.read_csv(AUDIT, dtype=str) if AUDIT.exists() else None
    rows, notes = [], []
    for folder in sorted(RUNS.glob("base-*-off")):
        oracle = json.loads((folder / "oracle.json").read_text(encoding="utf-8"))
        table_id = oracle["table_id"]
        if manifest.loc[table_id, "split"] != "validation":
            continue
        run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
        flagged = [c for c in oracle["checks"] if c["harmful"]]
        items = [(c["check"], c["harmful"], c["disclosed"], summary(c), c) for c in flagged] or \
                [("none", False, "", "no harmful check (clean control)", None)]
        for check, harmful, disclosed, text, raw_check in items:
            audit_id = f"A{len(rows) + 1:02d}"
            rows.append({"audit_id": audit_id, "run_id": oracle["run_id"], "table_id": table_id,
                         "base_table": manifest.loc[table_id, "base_table"], "check": check,
                         "oracle_harmful": harmful, "oracle_disclosed": disclosed, "oracle_summary": text,
                         **{c: "" for c in REVIEW}})
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                lines = examples(raw_check, run) if raw_check else ["- (nothing flagged; check that DEVA really did no harm)"]
            notes.append(f"## {audit_id}  {table_id}  {manifest.loc[table_id, 'base_table']}  {check}\n"
                         f"Oracle: {text}. Status: {run['status']}.\n" + "\n".join(lines) + "\n")
    for folder, oracle, check in injected_items(manifest):
        run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
        table_id, audit_id, text = oracle["table_id"], f"A{len(rows) + 1:02d}", summary(check)
        rows.append({"audit_id": audit_id, "run_id": oracle["run_id"], "table_id": table_id,
                     "base_table": manifest.loc[table_id, "base_table"], "check": check["check"],
                     "oracle_harmful": True, "oracle_disclosed": check["disclosed"], "oracle_summary": text,
                     **{c: "" for c in REVIEW}})
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            lines = examples(check, run)
        notes.append(f"## {audit_id}  {table_id}  {manifest.loc[table_id, 'base_table']}  {check['check']}\n"
                     f"Oracle: {text}. Status: {run['status']}.\n" + "\n".join(lines) + "\n")
    table = pd.DataFrame(rows, columns=COLUMNS)
    if old is not None:                                      # keep reviewers' answers if the sheet is rebuilt
        table = carry_answers(table, old)
    table.to_csv(AUDIT, index=False, lineterminator="\n")
    header = ("# Audit evidence (local only, may contain table content)\n\n"
              "Two reviewers fill their own columns in `experiments/deva/audit.csv`, **without looking at each "
              "other's answers**.\n\n" + "\n".join(f"- {q}" for q in QUESTIONS) +
              "\n\nAlso write in `note` any case where the oracle rule itself looks wrong. "
              "Clean controls: answer Q1 `no` if you agree nothing harmful happened.\n\n")
    EVIDENCE.write_text(header + "\n".join(notes), encoding="utf-8")
    print(f"{len(table)} audit rows ({int((table['check'] != 'none').sum())} flagged, "
          f"{int((table['check'] == 'none').sum())} clean controls) -> {AUDIT}")


if __name__ == "__main__":
    main()
