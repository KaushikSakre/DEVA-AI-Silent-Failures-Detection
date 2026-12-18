"""Day 1 probes F8 and F9 from the final plan. Deterministic, no LLM, no edit to deva_ai/.

    python -m silentguard.deva_eval.probes

F8: does feature engineering's reported final_shape[1] equal the number of columns in the saved file when
    a real datetime column survives? (Only an .xlsx file keeps datetime across the two tools; the earlier
    CSV probe P10b did not reproduce it.)
F9: do the keys DEVA's tools return match the keys tasks.yaml tells the LLM to return, and does DEVA's own
    regex parser (used when JSON parsing fails) recover the numbers from the tool's JSON?

Results go to experiments/deva/probe_f8_f9.json. They are confirmations of code readings on small
controlled inputs, not failure rates.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import tempfile
import types
from pathlib import Path

import numpy as np
import pandas as pd

from silentguard.operators.deva import tools

ROOT = Path(__file__).resolve().parents[2]
DEVA = ROOT / "deva_ai" / "src" / "deva_ai"
OUT = ROOT / "experiments" / "deva" / "probe_f8_f9.json"


def _app_utils():
    """Load deva_ai/utils.py (the app's parser). It only imports streamlit for its UI calls, which these
    functions do not use, so a stand-in module is enough."""
    saved = sys.modules.get("streamlit")
    sys.modules["streamlit"] = types.ModuleType("streamlit")
    try:
        spec = importlib.util.spec_from_file_location("deva_original_utils", DEVA / "utils.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        if saved is None:
            sys.modules.pop("streamlit", None)
        else:
            sys.modules["streamlit"] = saved


def probe_f8(folder: Path) -> dict:
    """An .xlsx table with a datetime column, run through both tools."""
    pre, fe = tools()
    rng = np.random.default_rng(0)
    n = 60
    table = pd.DataFrame({
        # Dates repeat (20 days x 3) so DEVA does not drop the column as all-distinct (that is F1, not F8).
        "order_date": np.repeat(pd.date_range("2021-01-01", periods=20, freq="D"), 3),
        "amount": rng.normal(100, 20, n).round(0),
        "qty": rng.integers(1, 6, n),
        "region": rng.choice(["north", "south", "east"], n),
    })
    path = folder / "f8_table.xlsx"
    table.to_excel(path, index=False)
    pre_report = json.loads(pre._run(str(path), path.name))
    fe_report = json.loads(fe._run(pre_report["preprocessed_file_path"], pre_report["preprocessed_file_name"]))
    if "error" in fe_report:
        return {"id": "F8", "status": "tool_error", "error": fe_report["error"]}
    saved = pd.read_excel(fe_report["engineered_file_path"])
    reported_cols = fe_report["final_shape"][1]
    datetime_cols = [c for c in saved.columns if pd.api.types.is_datetime64_any_dtype(saved[c])]
    return {"id": "F8", "status": "ok", "input": "synthetic 60 x 4 xlsx with one datetime column",
            "reported_final_shape": fe_report["final_shape"], "saved_shape": list(saved.shape),
            "saved_columns": list(saved.columns), "datetime_columns_in_saved_file": datetime_cols,
            "reported_numerical": fe_report["numerical_features"],
            "reported_categorical": fe_report["categorical_features"],
            "confirmed": reported_cols != saved.shape[1]}


def required_keys(task_name: str, tasks_yaml: str) -> list:
    """The keys tasks.yaml lists under `task_name`'s expected_output (lines like  - "key": ...)."""
    block = re.search(rf"^{task_name}:.*?(?=^[A-Za-z]|\Z)", tasks_yaml, re.S | re.M)
    return re.findall(r'^\s*-\s*"([a-z_]+)"', block.group(0), re.M) if block else []


def probe_f9(folder: Path) -> dict:
    """Compare tool JSON keys with the keys the task prompt requires, then run DEVA's regex parser on the tool JSON."""
    pre, fe = tools()
    rng = np.random.default_rng(1)
    table = pd.DataFrame({"a": rng.normal(size=80), "b": rng.integers(0, 50, 80), "c": rng.choice(list("xyz"), 80)})
    path = folder / "f9_table.csv"
    table.to_csv(path, index=False)
    pre_json = pre._run(str(path), path.name)
    pre_report = json.loads(pre_json)
    fe_json = fe._run(pre_report["preprocessed_file_path"], pre_report["preprocessed_file_name"])
    fe_report = json.loads(fe_json)

    yaml_text = (DEVA / "config" / "tasks.yaml").read_text(encoding="utf-8")
    task_names = re.findall(r"^([A-Za-z_]+):\s*$", yaml_text, re.M)
    utils = _app_utils()
    result = {"id": "F9", "tasks_in_yaml": task_names, "tools": {}}
    for task, report, raw, parser in (("PreprocessingTask", pre_report, pre_json, utils.extract_preprocessing_info),
                                      ("FeatureEngineeringTask", fe_report, fe_json, utils.extract_feature_engineering_info)):
        needed = required_keys(task, yaml_text)
        produced = set(report)
        parsed = parser(raw)
        agree = {k: parsed.get(k) == report.get(k) for k in ("original_shape", "final_shape") if k in parsed}
        result["tools"][task] = {
            "keys_required_by_task": needed,
            "required_but_not_returned_by_tool": [k for k in needed if k not in produced],
            "returned_by_tool_but_not_required": sorted(produced - set(needed)),
            "regex_parser_keys": sorted(parsed),
            "regex_parser_shape_matches_tool": agree,
            "note": "tool JSON parsed directly by regex; this shows the best case (no LLM rewrite)",
        }
    # Worst case the app can meet: the LLM drops or renames a field. Show what the parser then gives.
    broken = re.sub(r'"final_shape":\s*\[[^\]]*\],?', "", pre_json)
    result["rewrite_example"] = {
        "change": "final_shape removed from the preprocessing text",
        "parser_output": utils.extract_preprocessing_info(broken),
        "raises_error": False}
    return result


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        results = {"f8": probe_f8(folder), "f9": probe_f9(folder)}
    OUT.write_text(json.dumps(results, indent=1, default=str), encoding="utf-8")
    print(json.dumps(results, indent=1, default=str))


if __name__ == "__main__":
    main()
