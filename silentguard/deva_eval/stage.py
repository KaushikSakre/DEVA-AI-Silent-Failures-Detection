"""Step 1 of the plan: choose the base tables and write experiments/deva/manifest.csv.

    python -m silentguard.deva_eval.stage

The manifest keeps only names, sizes, hashes and the split. No table data goes into git.
Tables that DEVA's own reader cannot open are listed but not used. Nothing here calls DEVA's cleaning.
"""
from __future__ import annotations

import csv
import hashlib
import random
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DABENCH = ROOT / "raw" / "InfiAgent_DABench" / "da-dev-tables"
PAYMENTS = ROOT / "raw" / "DABStep" / "context" / "payments.csv"
RETAIL = ROOT / "raw" / "_extracted" / "UCI_OnlineRetail" / "Online Retail.xlsx"   # the only .xlsx input
LOCAL = ROOT / "experiments" / "runs" / "deva_eval" / "base"   # sampled copies (local only, not in git)
MANIFEST = ROOT / "experiments" / "deva" / "manifest.csv"

SEED = 42
TARGET = 40            # how many base tables the plan asks for
ROW_CAP = 20_000       # bigger tables are sampled down to this many rows
COLUMNS = ["table_id", "base_table", "source", "split", "rows", "cols", "numeric_cols", "text_cols",
           "fault", "rate", "seed", "file_sha256", "expected_label", "negative_control",
           "sample_rule", "licence_note", "local_path"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def profile(path: Path, source: str, note: str) -> dict:
    """Read a table the way DEVA does (plain pd.read_csv). Report why it cannot be used, if so."""
    row = {"base_table": path.name, "source": source, "licence_note": note, "path": path, "usable": False}
    try:
        table = pd.read_excel(path) if path.suffix == ".xlsx" else pd.read_csv(path)
    except Exception as exc:
        row["reason"] = f"DEVA's reader fails: {type(exc).__name__}"
        return row
    numeric = int(sum(pd.api.types.is_numeric_dtype(t) for t in table.dtypes))
    row.update(rows=len(table), cols=table.shape[1], numeric_cols=numeric,
               text_cols=table.shape[1] - numeric, usable=len(table) > 0 and table.shape[1] > 0)
    if not row["usable"]:
        row["reason"] = "empty table"
    return row


def choose(candidates: list) -> list:
    """Pick TARGET tables. Payments and Online Retail are always kept (different sources); the rest are DABench,
    spread across small / medium / large by seeded random choice."""
    usable = [c for c in candidates if c["usable"]]
    other = ("DABStep payments", "UCI Online Retail")
    fixed = [c for c in usable if c["source"] in other]
    bench = sorted((c for c in usable if c["source"] not in other), key=lambda c: c["rows"])
    need = TARGET - len(fixed)
    if len(bench) <= need:
        return fixed + bench
    rng, picked = random.Random(SEED), []
    third = len(bench) / 3
    for part in range(3):
        group = bench[round(part * third):round((part + 1) * third)]
        picked += rng.sample(group, round(need / 3) if part < 2 else need - 2 * round(need / 3))
    return fixed + picked


def split(chosen: list) -> None:
    """Half validation, half held-out, balanced inside each size band. Done BEFORE any fault is injected."""
    rng = random.Random(SEED)
    # Sort by size, then take neighbours in pairs: one of each pair goes to each split.
    order = sorted(chosen, key=lambda c: c["rows"])
    for start in range(0, len(order), 2):
        pair = order[start:start + 2]
        rng.shuffle(pair)
        pair[0]["split"] = "validation"
        for other in pair[1:]:
            other["split"] = "held_out"


def materialise(item: dict) -> None:
    """Sample big tables (seeded) into a local copy; otherwise point at the original file."""
    if item["rows"] <= ROW_CAP and item["source"] not in ("DABStep payments", "UCI Online Retail"):
        item.update(local_path=str(item["path"]), sample_rule="whole table")
        return
    LOCAL.mkdir(parents=True, exist_ok=True)
    is_excel = item["path"].suffix == ".xlsx"
    table = (pd.read_excel(item["path"]) if is_excel else pd.read_csv(item["path"])).sample(
        n=min(ROW_CAP, item["rows"]), random_state=SEED)
    out = LOCAL / item["base_table"]
    table.to_excel(out, index=False) if is_excel else table.to_csv(out, index=False)
    item.update(rows=len(table), local_path=str(out),
                sample_rule=f"random {len(table)} rows, seed {SEED}")


def main() -> None:
    candidates = [profile(p, "InfiAgent-DABench", "Apache-2.0") for p in sorted(DABENCH.glob("*.csv"))]
    if PAYMENTS.exists():
        # Only the first 200,000 lines are read: the full file is very large and we sample 20,000 anyway.
        head = LOCAL / "payments_head.csv"
        LOCAL.mkdir(parents=True, exist_ok=True)
        pd.read_csv(PAYMENTS, nrows=200_000).to_csv(head, index=False)
        item = profile(head, "DABStep payments", "CC BY 4.0")
        item["base_table"] = "payments.csv"
        candidates.append(item)
    if RETAIL.exists():
        # Excel input (DEVA reads .xlsx too). Read once; materialise() samples it to 20,000 rows.
        candidates.append(profile(RETAIL, "UCI Online Retail", "CC BY 4.0"))
    for bad in (c for c in candidates if not c["usable"]):
        print("not used:", bad["base_table"], "-", bad.get("reason"))

    chosen = choose(candidates)
    split(chosen)
    for item in chosen:
        materialise(item)
    chosen.sort(key=lambda c: c["base_table"].lower())

    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, COLUMNS, lineterminator="\n")
        writer.writeheader()
        for number, item in enumerate(chosen, 1):
            path = Path(item["local_path"])
            writer.writerow({
                "table_id": f"base-{number:02d}", "base_table": item["base_table"], "source": item["source"],
                "split": item["split"], "rows": item["rows"], "cols": item["cols"],
                "numeric_cols": item["numeric_cols"], "text_cols": item["text_cols"],
                "fault": "", "rate": "", "seed": SEED, "file_sha256": sha256(path),
                "expected_label": "none", "negative_control": "true",
                "sample_rule": item["sample_rule"], "licence_note": item["licence_note"],
                "local_path": path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)})
    counts = pd.Series([c["split"] for c in chosen]).value_counts().to_dict()
    print(f"{len(chosen)} base tables of {len(candidates)} candidates; split {counts}; wrote {MANIFEST}")


if __name__ == "__main__":
    main()
