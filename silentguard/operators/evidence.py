"""What a data step changed, as counts. No table values are stored, only column names and counts.

Row-by-row comparisons need to know which row became which. That is known when the row count is
unchanged, or when the only rows removed are exact duplicates. Otherwise they are left out (None).
"""
from __future__ import annotations

import pandas as pd

# Patterns used to recognise values: dates in common layouts, and codes with a leading zero (02134).
DATE = (r"^\s*(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}"
        r"|\d{1,2} [A-Za-z]+ \d{4}|[A-Za-z]+ \d{1,2}, \d{4})")
LEADING_ZERO = r"^0\d+$"


# Classify a column as "date", "number" or "text".
def _kind(series: pd.Series) -> str:
    if pd.api.types.is_datetime64_any_dtype(series):
        return "date"
    return "number" if pd.api.types.is_numeric_dtype(series) else "text"


# The column's non-empty values as trimmed text.
def _text(series: pd.Series) -> pd.Series:
    return series.dropna().astype(str).str.strip()


# What fraction of the column looks like dates (0.0 to 1.0).
def _date_share(series: pd.Series) -> float:
    if _kind(series) == "date":
        return 1.0
    if _kind(series) != "text":
        return 0.0
    values = _text(series)
    return float(values.str.match(DATE).mean()) if len(values) else 0.0


# Can we tell which old row became which new row?
# Yes if the row count is unchanged, or if only exact duplicates were removed. Otherwise None.
def _aligned(before: pd.DataFrame, after: pd.DataFrame):
    if len(before) == len(after):
        return before.reset_index(drop=True)
    unique = before.drop_duplicates()
    return unique.reset_index(drop=True) if len(unique) == len(after) else None


# Compare one column cell by cell (old vs new) and count what changed.
def _row_facts(old: pd.Series, new: pd.Series, before: str, after: str) -> dict:
    new = new.reset_index(drop=True)
    # Cells that were empty and now have a value, and cells that had a value and are now empty.
    facts = {"filled": int((old.isna() & new.notna()).sum()),
             "became_missing": int((old.notna() & new.isna()).sum()),
             "text_changed": 0, "merged": 0, "order_broken": False}
    both = old.notna() & new.notna()
    old, new = old[both], new[both]
    # Text stayed text: count the cells whose text was edited.
    if before == "text" and after == "text":
        old, new = old.astype(str).str.strip(), new.astype(str)
        facts["text_changed"] = int((old != new).sum())
    elif before == "text" and after == "number":
        old = pd.to_numeric(old, errors="coerce")  # "1" and "1.0" are the same number
        old, new = old[old.notna()], new[old.notna()]
    # Count new values that came from more than one different old value (values merged).
    if len(old):
        pairs = pd.DataFrame({"old": old.astype(str), "new": new.astype(str)})
        facts["merged"] = int((pairs.groupby("new")["old"].nunique() > 1).sum())
    # Order check: sort by the old numbers; the new numbers should never go down.
    if after == "number" and before in ("number", "text") and len(old):
        numbers = pd.to_numeric(old, errors="coerce")
        if numbers.notna().all():  # text that is not numbers has no order to keep
            order = numbers.astype(float).sort_values(kind="stable").index
            facts["order_broken"] = bool((new.astype(float).loc[order].diff() < -1e-9).any())
    return facts


# Main entry point. Returns the "evidence": row counts, removed columns and facts per column.
def observe(before: pd.DataFrame, after: pd.DataFrame) -> dict:
    """Compare the table a step received with the table it returned."""
    # Cell-by-cell facts are only possible when old and new rows can be matched.
    aligned = _aligned(before, after)
    columns = {}
    # Collect facts about every column that still exists after the step.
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
