"""Day 5: make fault-injected copies of the base tables and add them to the manifest.

    python -m silentguard.deva_eval.inject

Each copy changes one thing in one base table, by a fixed recipe and a fixed seed (plan, section 3.2).
Injected copies inherit the split of their base table. The base tables are never changed.
The detector and the breaker never see the fault labels; they live only in the manifest.
Injected files are local (experiments/runs/deva_eval/injected/); the manifest holds names, hashes and labels.

A recipe that does not fit a table (no date column, no numeric column) is skipped and counted, not forced.
Rerunning rewrites the injected rows only; base rows stay as `stage.py` wrote them.
"""
from __future__ import annotations

import random
import warnings
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

from silentguard.deva_eval.stage import COLUMNS, MANIFEST, ROOT, SEED, sha256
from silentguard.operators.evidence import _date_share

OUT = ROOT / "experiments" / "runs" / "deva_eval" / "injected"
PER_TABLE = 4                       # variants per base table (plan: 4-6)
RARE = ("date_swap", "date_strip")       # few tables have dates, so these are always made when they fit
# fault -> (rates to choose from, expected label, negative control?)
RECIPES = {
    "date_swap":         ([0.5],                     "C3 day and month order mixed",             False),
    "numeric_tokens":    ([0.05, 0.15, 0.30],        "C2 text entries lost in numeric column",   False),
    "all_unique_floats": ([1.0],                     "C1 all-different measurement dropped as ID", False),
    "date_strip":        ([1.0],                     "C5 dates lose their dashes",               False),
    "heavy_tail":        ([0.02],                    "large real values clipped",                False),
    "missing_rate":      ([0.1, 0.3, 0.6, 0.8],      "gaps filled with a made-up value",         False),
    "constant_col":      ([1.0],                     "none: a constant column may be dropped",   True),
    "duplicates":        ([0.05],                    "none: exact duplicate rows may be removed", True),
}
TOKENS = ["unknown", "1,200", "$12"]      # text pandas keeps as text (decision D29)


def read(path: Path) -> pd.DataFrame:
    return pd.read_excel(path) if path.suffix.lower() == ".xlsx" else pd.read_csv(path)


def write(table: pd.DataFrame, path: Path) -> None:
    table.to_excel(path, index=False) if path.suffix.lower() == ".xlsx" else table.to_csv(path, index=False)


def numeric_columns(table: pd.DataFrame, distinct: int = 6) -> list:
    return [c for c in table.columns if pd.api.types.is_numeric_dtype(table[c])
            and not pd.api.types.is_bool_dtype(table[c]) and table[c].nunique() >= distinct]


def date_columns(table: pd.DataFrame) -> list:
    return [c for c in table.columns if table[c].dtype == object and _date_share(table[c]) >= 0.8]


def applicable(table: pd.DataFrame, fault: str) -> bool:
    if fault in ("date_swap", "date_strip"):
        return bool(date_columns(table))
    if fault in ("numeric_tokens", "heavy_tail", "missing_rate"):
        return bool(numeric_columns(table))
    return True


def inject(table: pd.DataFrame, fault: str, rate: float, rng: np.random.Generator) -> tuple:
    """Return (changed copy, what was changed). Never edits `table`."""
    out = table.copy()
    n = len(out)
    pick = lambda cols: cols[int(rng.integers(len(cols)))]
    rows = lambda: rng.choice(n, size=max(1, round(rate * n)), replace=False)
    if fault in ("date_swap", "date_strip"):
        column = pick(date_columns(out))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            parsed = pd.to_datetime(out[column], errors="coerce")
        if fault == "date_strip":
            text = parsed.dt.strftime("%Y-%m-%d")
        else:                                           # half the rows month first, half day first
            first = np.arange(n) % 2 == 0
            text = parsed.dt.strftime("%d/%m/%Y").where(first, parsed.dt.strftime("%m/%d/%Y"))
        out[column] = text.where(parsed.notna(), out[column])
    elif fault == "numeric_tokens":
        column = pick(numeric_columns(out))
        out[column] = out[column].astype(object)
        chosen = [i for i in rows() if pd.notna(out[column].iat[i])]
        for k, i in enumerate(chosen):
            out.iat[i, out.columns.get_loc(column)] = TOKENS[k % len(TOKENS)]
    elif fault == "heavy_tail":
        column = pick(numeric_columns(out))
        out[column] = out[column].astype(float)
        out.iloc[rows(), out.columns.get_loc(column)] *= 50
    elif fault == "missing_rate":
        column = pick(numeric_columns(out))
        out[column] = out[column].astype(float)
        out.iloc[rows(), out.columns.get_loc(column)] = np.nan
    elif fault == "all_unique_floats":
        column = "inj_measure"
        out[column] = rng.normal(100, 15, n).round(6) + np.arange(n) * 1e-6    # all different
    elif fault == "constant_col":
        column = "inj_constant"
        out[column] = 1
    elif fault == "duplicates":
        column = "(rows)"
        out = pd.concat([out, out.iloc[rng.choice(n, size=max(1, round(rate * n)), replace=False)]],
                        ignore_index=True)
    else:
        raise ValueError(fault)
    return out, str(column)


def main() -> None:
    manifest = pd.read_csv(MANIFEST, dtype=str, keep_default_na=False)
    manifest = manifest[~manifest["table_id"].str.startswith("inj-")]
    if "base_id" not in manifest:
        manifest.insert(1, "base_id", manifest["table_id"])
    OUT.mkdir(parents=True, exist_ok=True)
    rng_pick = random.Random(SEED)
    new_rows, skipped = [], 0
    for _, base in manifest.iterrows():
        path = ROOT / base["local_path"]
        table = read(path)
        fits = [f for f in RECIPES if applicable(table, f)]
        skipped += len(RECIPES) - len(fits)
        must = [f for f in RARE if f in fits]
        rest = [f for f in fits if f not in must]
        for fault in must + rng_pick.sample(rest, min(max(0, PER_TABLE - len(must)), len(rest))):
            rates, label, negative = RECIPES[fault]
            rate = rates[rng_pick.randrange(len(rates))]
            seed = zlib.crc32(f"{base['table_id']}|{fault}|{rate}".encode()) ^ SEED
            changed, column = inject(table, fault, rate, np.random.default_rng(seed))
            table_id = f"inj-{len(new_rows) + 1:03d}"
            target = OUT / f"{table_id}_{fault}{path.suffix}"
            write(changed, target)
            new_rows.append({**base.to_dict(), "table_id": table_id, "base_id": base["table_id"],
                             "rows": len(changed), "cols": changed.shape[1], "fault": fault, "rate": rate,
                             "seed": seed, "file_sha256": sha256(target), "expected_label": f"{label} [{column}]",
                             "negative_control": str(negative).lower(), "sample_rule": base["sample_rule"],
                             "local_path": target.relative_to(ROOT).as_posix()})
    result = pd.concat([manifest, pd.DataFrame(new_rows)], ignore_index=True)[["table_id", "base_id"] + COLUMNS[1:]]
    result.to_csv(MANIFEST, index=False, lineterminator="\n")
    counts = pd.DataFrame(new_rows).groupby(["fault"]).size().to_dict()
    print(f"{len(new_rows)} injected copies of {len(manifest)} base tables; recipe not applicable {skipped} times")
    print(counts)


if __name__ == "__main__":
    main()
