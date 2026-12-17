"""Run DEVA's own data tools, unchanged, and record what each step did.

Nothing under deva_ai/ is edited. If CrewAI is not installed, only its tool base class is stood in
for while the modules load; the tool logic is DEVA's.
"""
from __future__ import annotations

import importlib.util
import io
import sys
import types
import warnings
from functools import lru_cache
from pathlib import Path

import pandas as pd
from pydantic import BaseModel

from silentguard.operators.evidence import observe

# Folder holding DEVA's original tool files (read, never edited).
TOOLS = Path(__file__).resolve().parents[2] / "deva_ai" / "src" / "deva_ai" / "tools"
# Names of the CrewAI modules we fake when CrewAI is not installed.
STAND_INS = ("crewai", "crewai.tools")


# Load one DEVA tool class straight from its file.
# It only needs CrewAI's BaseTool, so a plain pydantic model is used in its place, then removed again.
def _load(module: str, tool: str):
    saved = {name: sys.modules.get(name) for name in STAND_INS}
    base = types.ModuleType("crewai.tools")
    base.BaseTool = BaseModel
    package = types.ModuleType("crewai")
    package.tools = base
    sys.modules.update({"crewai": package, "crewai.tools": base})
    try:
        spec = importlib.util.spec_from_file_location(f"deva_original_{module}", TOOLS / f"{module}.py")
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        return getattr(loaded, tool)()
    finally:
        for name, previous in saved.items():
            if previous is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = previous


# Load the two tools once and reuse them.
@lru_cache(maxsize=None)
def tools() -> tuple:
    return (_load("data_preprocessing_tool", "DataPreprocessingTool"),
            _load("feature_engineering_tool", "FeatureEngineeringTool"))


# Step 1: DEVA's cleaning step.
def preprocess(table: pd.DataFrame) -> tuple:
    """DEVA's preprocessing. Returns (new table, evidence)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        after, _ = tools()[0]._preprocess_data(table.copy())
    return after, observe(table, after)


# Step 2: DEVA's feature engineering step.
def engineer(table: pd.DataFrame) -> tuple:
    """DEVA's feature engineering. Returns (new table, evidence)."""
    tool = tools()[1]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        numeric, categorical = tool._identify_feature_types(table)
        after, _ = tool._engineer_features(table.copy(), numeric, categorical)
    return after, observe(table, after)


# Save-and-reload through CSV, as DEVA does between its tools.
def through_csv(table: pd.DataFrame) -> pd.DataFrame:
    """DEVA passes data between its two tools as a CSV file; this does the same in memory."""
    return pd.read_csv(io.StringIO(table.to_csv(index=False)))
