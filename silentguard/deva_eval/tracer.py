"""Watch DEVA's tool steps without changing them.

Each step of DEVA's two tools is wrapped on the tool *object*. The wrapper takes a profile of the
table before and after the step and keeps it in a list. The files under deva_ai/ are not edited.
"""
from __future__ import annotations

import math
import time
from contextlib import contextmanager

import numpy as np
import pandas as pd

# Steps of each tool, in the order DEVA runs them (all return (table, info)).
PREPROCESS_STEPS = ("_convert_numeric_columns", "_drop_irrelevant_columns", "_clean_categorical_columns",
                    "_infer_datetime_columns", "_handle_missing_values", "_handle_outliers")
ENGINEER_STEPS = ("_scale_numerical_features", "_encode_categorical_features")
BINS = 10  # numeric columns are cut into this many equal-count bins before measuring entropy


def profile(table: pd.DataFrame) -> dict:
    """Small summary of a table: sizes, empty cells and column types. No cell values are kept."""
    # DEVA turns empty text cells into the text "nan" and fills them later, so count those as empty too.
    text = table.select_dtypes(include="object")
    nan_text = int(text.isin(["nan", "Nan", "NaN"]).sum().sum()) if text.shape[1] else 0
    return {"rows": int(len(table)), "cols": int(table.shape[1]), "nulls": int(table.isna().sum().sum()),
            "nan_strings": nan_text,
            "columns": [str(c) for c in table.columns],
            "dtypes": {str(c): str(t) for c, t in table.dtypes.items()}}


def column_entropy(series: pd.Series) -> float:
    """Shannon entropy of one column, in bits. Numbers are binned; empty cells count as one value."""
    if len(series) == 0:
        return 0.0
    if pd.api.types.is_numeric_dtype(series) and series.nunique() > BINS:
        values = pd.qcut(series, BINS, duplicates="drop").astype(str).where(series.notna(), "missing")
    else:
        values = series.astype(str).where(series.notna(), "missing")
    share = values.value_counts(normalize=True).to_numpy()
    return float(-(share * np.log2(share)).sum())


def info_loss(before: pd.DataFrame, after: pd.DataFrame) -> float:
    """Average share of information lost per original column in one step (0 = none, 1 = everything).

    A removed column counts as a full loss (1.0). A kept column loses (H_before - H_after) / H_before
    when its entropy fell; a column with no entropy to lose counts 0. Our own heuristic.
    """
    if before.shape[1] == 0:
        return 0.0
    losses = []
    for name in before.columns:
        if name not in after.columns:
            losses.append(1.0)
            continue
        h_before, h_after = column_entropy(before[name]), column_entropy(after[name])
        losses.append(max(0.0, (h_before - h_after) / h_before) if h_before > 0 else 0.0)
    return float(np.mean(losses))


def cells_changed(before: pd.DataFrame, after: pd.DataFrame):
    """How many cells differ between two tables of the same shape (empty cells compare equal).
    None when the shape or column names differ, so cells cannot be matched."""
    if before.shape != after.shape or list(before.columns) != list(after.columns):
        return None
    same = (before.reset_index(drop=True) == after.reset_index(drop=True)) | (
        before.reset_index(drop=True).isna() & after.reset_index(drop=True).isna())
    return int((~same).to_numpy().sum())


class Trace:
    """Collects one record per step. `cumulative_trust` starts at 1 and falls as information is lost."""

    def __init__(self, tool: str, trust: float = 1.0, first_step: int = 1, on_step=None):
        # Pass the previous tool's trust and last step number so they carry over from tool to tool.
        self.tool, self.steps, self.trust, self.first_step = tool, [], trust, first_step
        self.on_step = on_step    # optional hook(tool, step, name, before, after); a detector or breaker plugs in here
        self.last_output = None   # table the previous step returned (to spot the hidden duplicate step)

    def add(self, name: str, before: pd.DataFrame, after: pd.DataFrame, seconds: float) -> None:
        loss = info_loss(before, after)
        self.trust = max(0.0, self.trust - loss)
        self.steps.append({"tool": self.tool, "step": self.first_step + len(self.steps), "name": name,
                           "before": profile(before), "after": profile(after),
                           "columns_lost": [str(c) for c in before.columns if c not in after.columns],
                           "cells_changed": cells_changed(before, after), "info_loss": round(loss, 6), "cumulative_trust": round(self.trust, 6),
                           "seconds": round(seconds, 4)})
        if self.on_step is not None:
            self.on_step(self.tool, self.steps[-1]["step"], name, before, after)


@contextmanager
def traced(tool, steps: tuple, trace: Trace):
    """Wrap the named steps of `tool` while the block runs, then put everything back."""
    def wrap(name):
        original = getattr(tool, name)

        def wrapper(table, *args, **kwargs):
            # DEVA removes exact duplicates between two steps, inline. Record that as its own step.
            if trace.last_output is not None and len(trace.last_output) != len(table) and name == "_drop_irrelevant_columns":
                trace.add("drop_duplicates (inline)", trace.last_output, table, 0.0)
            before = table.copy()
            started = time.perf_counter()
            result = original(table, *args, **kwargs)
            trace.add(name, before, result[0], time.perf_counter() - started)
            trace.last_output = result[0]
            return result
        return wrapper

    try:
        for name in steps:
            object.__setattr__(tool, name, wrap(name))   # instance attribute; the class is untouched
        yield trace
    finally:
        for name in steps:
            tool.__dict__.pop(name, None)
