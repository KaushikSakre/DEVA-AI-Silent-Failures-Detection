"""What a data step changed, as counts. No table values are stored, only column names and counts.

Row-by-row comparisons need to know which row became which. That is known when the row count is
unchanged, or when the only rows removed are exact duplicates. Otherwise they are left out (None).
"""
from __future__ import annotations

import pandas as pd

DATE = (r"^\s*(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}"
        r"|\d{1,2} [A-Za-z]+ \d{4}|[A-Za-z]+ \d{1,2}, \d{4})")
LEADING_ZERO = r"^0\d+$"


def _kind(series: pd.Series) -> str:
    if pd.api.types.is_datetime64_any_dtype(series):
        return "date"
    return "number" if pd.api.types.is_numeric_dtype(series) else "text"


def _text(series: pd.Series) -> pd.Series:
    return series.dropna().astype(str).str.strip()


def _date_share(series: pd.Series) -> float:
    if _kind(series) == "date":
        return 1.0
    if _kind(series) != "text":
        return 0.0
    values = _text(series)
    return float(values.str.match(DATE).mean()) if len(values) else 0.0


def _aligned(before: pd.DataFrame, after: pd.DataFrame):
    if len(before) == len(after):
        return before.reset_index(drop=True)
    unique = before.drop_duplicates()
    return unique.reset_index(drop=True) if len(unique) == len(after) else None


def _row_facts(old: pd.Series, new: pd.Series, before: str, after: str) -> dict:
    new = new.reset_index(drop=True)
    facts = {"filled": int((old.isna() & new.notna()).sum()),
             "became_missing": int((old.notna() & new.isna()).sum()),
             "text_changed": 0, "merged": 0, "order_broken": False}
    both = old.notna() & new.notna()
    old, new = old[both], new[both]
    if before == "text" and after == "text":
        old, new = old.astype(str).str.strip(), new.astype(str)
        facts["text_changed"] = int((old != new).sum())
    elif before == "text" and after == "number":
        old = pd.to_numeric(old, errors="coerce")  # "1" and "1.0" are the same number
        old, new = old[old.notna()], new[old.notna()]
    if len(old):
        pairs = pd.DataFrame({"old": old.astype(str), "new": new.astype(str)})
        facts["merged"] = int((pairs.groupby("new")["old"].nunique() > 1).sum())
    if after == "number" and before in ("number", "text") and len(old):
        numbers = pd.to_numeric(old, errors="coerce")
        if numbers.notna().all():  # text that is not numbers has no order to keep
            order = numbers.astype(float).sort_values(kind="stable").index
            facts["order_broken"] = bool((new.astype(float).loc[order].diff() < -1e-9).any())
    return facts


def observe(before: pd.DataFrame, after: pd.DataFrame) -> dict:
    """Compare the table a step received with the table it returned."""
    aligned = _aligned(before, after)
    columns = {}
    for name in before.columns:
        if name not in after.columns:
            continue
        old, new = before[name], after[name]
        kinds = [_kind(old), _kind(new)]
        zeros_old = _text(old) if kinds[0] == "text" else pd.Series(dtype=str)
        zeros_new = _text(new) if kinds[1] == "text" else pd.Series(dtype=str)
        facts = {
            "type": kinds,
            "missing": [int(old.isna().sum()), int(new.isna().sum())],
            "present": int(old.notna().sum()),
            "not_numbers": int((pd.to_numeric(_text(old), errors="coerce").isna()).sum())
                           if kinds == ["text", "number"] else 0,
            "leading_zero": [int(zeros_old.str.match(LEADING_ZERO).sum()),
                             int(zeros_new.str.match(LEADING_ZERO).sum())],
            "date_share": [_date_share(old), _date_share(new)],
            "rows": None,
        }
        if aligned is not None:
            facts["rows"] = _row_facts(aligned[name], new, *kinds)
        columns[str(name)] = facts
    return {"rows": [len(before), len(after)],
            "columns_removed": [str(c) for c in before.columns if c not in after.columns],
            "columns": columns}
