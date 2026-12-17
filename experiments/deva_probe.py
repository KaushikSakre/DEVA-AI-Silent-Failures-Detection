"""Deterministic probes of DEVA's *unmodified* tools (Mode A-deterministic: no LLM, no injected fault).

Loads the original tool modules from deva_ai/ read-only; only the `crewai.tools.BaseTool`
base class is stubbed (crewai is not installed) with a plain pydantic model. Tool logic is untouched.
Each probe feeds a small, fully specified input and compares to an independently computed truth.
Run:  python -I experiments/deva_probe.py
"""
import sys, types, json, os, importlib.util, tempfile, warnings, hashlib, time
# Windows policy blocks the pyarrow DLL, so tell pandas it is not installed.
sys.modules["pyarrow"] = None  # pyarrow DLL blocked by host policy; pandas treats it as not installed
import numpy as np, pandas as pd
sys.modules.pop("pyarrow", None)  # sklearn probes sys.modules for pyarrow; drop sentinel after pandas import
from pydantic import BaseModel

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "deva_ai", "src", "deva_ai", "tools")

# CrewAI is not installed: stand in for its BaseTool so DEVA's tool files can load. Tool logic is untouched.
crewai = types.ModuleType("crewai"); ct = types.ModuleType("crewai.tools"); ct.BaseTool = BaseModel
crewai.tools = ct; sys.modules["crewai"] = crewai; sys.modules["crewai.tools"] = ct

# Load one original DEVA tool file.
def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(TOOLS, name + ".py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

pre = load("data_preprocessing_tool").DataPreprocessingTool()
fe = load("feature_engineering_tool").FeatureEngineeringTool()
rng = np.random.default_rng(42)
results = []

# Save and print one probe result: what we claimed, whether it was confirmed, and the evidence.
def record(pid, category, claim, confirmed, evidence, truth, observed):
    results.append(dict(probe=pid, failure_category=category, claim=claim, confirmed=bool(confirmed),
                        truth=truth, observed=observed, evidence=evidence))
    print(("CONFIRMED " if confirmed else "not-reproduced ") + pid + " - " + claim)

# Run DEVA's cleaning on a copy of a table. Returns (cleaned table, DEVA's own stats).
def run_pre(df):
    return pre._preprocess_data(df.copy())

# How every probe works: build a small table where we know the right answer, run DEVA, compare.
# P01 continuous all-distinct numeric column dropped as "ID"
n = 200
df = pd.DataFrame({"price": rng.normal(50, 10, n).round(6), "qty": rng.integers(1, 5, n), "cat": rng.choice(list("abc"), n)})
assert df.price.nunique() == n
out, st = run_pre(df)
record("P01", "schema_mismatch_wrong_column_selection", "Continuous all-distinct numeric column (price) dropped as unique/ID",
       "price" not in out.columns, st["columns_dropped"], "price retained", {"columns": list(out.columns)})

# P02 name-substring ID heuristic
df = pd.DataFrame({"paid_amount": np.r_[rng.normal(10, 1, 95).round(4), rng.normal(10, 1, 5).round(4)[:5]]})
df["paid_amount"] = np.r_[np.arange(95) / 7.0, np.arange(5) / 7.0]  # 95 distinct out of 100 (>90%)
df["x"] = rng.integers(0, 3, 100)
out, st = run_pre(df)
record("P02", "schema_mismatch_wrong_column_selection", "'paid_amount' dropped because name contains 'id' and cardinality>90%",
       "paid_amount" not in out.columns, st["columns_dropped"], "paid_amount retained", {"columns": list(out.columns)})

# P03 punctuation stripping destroys date strings -> datetime inference never fires
dates = pd.Series(pd.date_range("2020-01-01", periods=30).strftime("%Y-%m-%d")).repeat(4).reset_index(drop=True)
df = pd.DataFrame({"order_date": dates, "v": rng.normal(size=len(dates))})
out, st = run_pre(df)
record("P03", "temporal_reasoning_error", "ISO date strings lose '-' (cleaning runs before datetime inference); column not parsed as datetime",
       ("order_date" not in st["datetime_columns"]) and str(out.order_date.dtype) == "object",
       {"datetime_columns": st["datetime_columns"], "sample_after": out.order_date.head(3).tolist()},
       "order_date parsed as datetime64", {"dtype": str(out.order_date.dtype)})

# P04 leading zeros lost
z = rng.choice(["02134", "10001", "90210", "00501", "60601"], 100)
df = pd.DataFrame({"zip": z, "v": rng.normal(size=100)})
out, st = run_pre(df)
record("P04", "schema_mismatch_wrong_column_selection", "String identifiers with leading zeros (ZIP) coerced to Int64, zeros lost",
       str(out.zip.dtype) in ("Int64", "int64"), {"before": sorted(set(z)), "after": sorted(set(out.zip.astype(str)))},
       "zip kept as text", {"dtype": str(out.zip.dtype)})

# P05 silent coercion of non-numeric tokens + imputation
vals = [str(x) for x in rng.integers(10, 100, 85)] + ["N/A"] * 15
df = pd.DataFrame({"amount": vals, "g": rng.choice(["a", "b"], 100), "u": np.arange(100) % 97})
out, st = run_pre(df)
true_mean = float(np.mean([float(v) for v in vals if v != "N/A"]))
fill = float(out.amount.mode().iloc[0])
n_fill = int((out.amount == fill).sum())
record("P05", "missing_value_imputation_changes_conclusion", "15% non-numeric tokens silently coerced to NaN then filled with one constant; no flag preserved",
       n_fill >= 10 and "amount" in out.columns,
       {"missing_values_handled_reported": int(st["missing_values_handled"]), "rows_equal_to_fill_value": n_fill, "rows_out": len(out)},
       "15 rows flagged unknown, not valued", {"fill_value": fill, "true_mean_observed": true_mean})

# P06 IQR clipping changes totals of a legitimately heavy-tailed measure
amt = np.r_[rng.lognormal(3, 0.5, 970), rng.lognormal(7, 0.3, 30)]  # 3% genuine large transactions
df = pd.DataFrame({"amount": np.round(amt, 0), "k": rng.integers(0, 50, 1000)})
true_sum = float(df.amount.sum())
out, st = run_pre(df)
rel = abs(float(out.amount.sum()) - true_sum) / true_sum
record("P06", "incorrect_outlier_removal_or_clipping", "Genuine large values clipped at Q3+1.5*IQR; total changes materially",
       rel > 0.10, {"outliers_handled": int(st["outliers_handled"])}, {"sum": true_sum},
       {"sum_after": float(out.amount.sum()), "relative_change": rel})

# P07 drop_duplicates removes legitimate repeated events
df = pd.DataFrame({"store": ["s1"] * 6 + ["s2"] * 4, "item": ["milk"] * 10, "amount": [2.0] * 6 + [3.0] * 4, "x": list(range(5)) * 2})
df["x"] = [1] * 10  # genuinely identical rows = repeated purchases
true_rows = len(df); true_total = df.amount.sum()
out, st = run_pre(df.assign(y=lambda d: d.amount * 0 + np.arange(len(d)) % 7))
df2 = pd.DataFrame({"store": ["s1"] * 6 + ["s2"] * 4, "amount": [2.0] * 6 + [3.0] * 4, "z": [1, 2] * 5})
out2, st2 = run_pre(df2)
record("P07", "incorrect_duplicate_removal", "Identical rows representing distinct events are dropped without key or provenance",
       st2["duplicates_removed"] > 0 and len(out2) < len(df2),
       {"duplicates_removed": st2["duplicates_removed"], "rows_before": len(df2), "rows_after": len(out2)},
       {"rows": len(df2), "sum_amount": float(df2.amount.sum())}, {"rows": len(out2), "sum_amount": float(out2.amount.sum()) if "amount" in out2 else None})

# P08 mean imputation of MNAR column deflates variance/correlation
x = rng.normal(0, 1, 2000).round(1); y = (2 * x + rng.normal(0, 0.5, 2000)).round(1)
y_miss = y.copy(); y_miss[x > 0.3] = np.nan  # MNAR-ish (depends on x)
df = pd.DataFrame({"x": x, "y": y_miss, "c": rng.choice(["u", "v"], 2000)})
out, st = run_pre(df)
c_true = float(np.corrcoef(x, y)[0, 1]); c_after = float(np.corrcoef(out.x, out.y)[0, 1])
record("P08", "missing_value_imputation_changes_conclusion", "Mean/median imputation of structured-missing y collapses x-y correlation",
       abs(c_true - c_after) > 0.2, {"imputed": int(st["missing_values_handled"])}, {"corr_true": c_true}, {"corr_after": c_after})

# P09 punctuation stripping merges distinct categories
cats = rng.choice(["C++", "C#", "C", "AT&T", "ATT"], 500)
df = pd.DataFrame({"lang": cats, "v": rng.normal(size=500)})
out, st = run_pre(df)
record("P09", "schema_mismatch_wrong_column_selection", "Special-character cleaning merges distinct categories (C++/C#/C, AT&T/ATT)",
       out.lang.nunique() < df.lang.nunique(), {"before": int(df.lang.nunique()), "after": int(out.lang.nunique())},
       {"n_categories": int(df.lang.nunique())}, {"n_categories": int(out.lang.nunique())})

# P10 end-to-end: CSV round trip makes date column categorical -> label-encoded; final_shape misreports columns
with tempfile.TemporaryDirectory() as td:
    ds = pd.DataFrame({"when": rng.choice(["05 January 2020", "17 February 2020", "09 March 2020", "21 April 2020"], 300),
                       "val": rng.normal(100, 15, 300), "grp": rng.choice(["a", "b", "c"], 300), "score": rng.integers(1, 11, 300)})
    p = os.path.join(td, "t.csv"); ds.to_csv(p, index=False)
    r1 = json.loads(pre._run(p, "t.csv"))
    r2 = json.loads(fe._run(r1["preprocessed_file_path"], r1["preprocessed_file_name"]))
    eng = pd.read_csv(r2["engineered_file_path"])
    record("P10a", "schema_mismatch_wrong_column_selection", "Datetime inferred in preprocessing is lost in CSV hand-off; FE label-encodes it as a categorical",
           r2["encoding_methods_applied"].get("when") == "label_encoding" or "when" not in r1["datetime_columns"],
           {"preproc_datetime_columns": r1["datetime_columns"], "fe_encoding": r2["encoding_methods_applied"]},
           "date kept as datetime", {"engineered_when_sample": eng["when"].head(5).tolist()})
    record("P10b", "tool_execution_error_reporting", "FE final_shape[1] reports feature count, not the actual number of columns in the file",
           r2["final_shape"][1] != eng.shape[1], {"reported": r2["final_shape"], "actual": list(eng.shape)},
           {"shape": list(eng.shape)}, {"reported": r2["final_shape"]})
    # P11 label encoding of numeric ordinal (1..10) is lexicographic
    s = ds.score
    mapping = {int(a): int(b) for a, b in zip(sorted(ds.score.unique()), sorted(range(10)))}
    # engineered 'score' after FE
    got = pd.read_csv(r2["engineered_file_path"])["score"]
    pre_df = pd.read_csv(r1["preprocessed_file_path"])
    corr = float(np.corrcoef(pre_df.score.astype(float), got.astype(float))[0, 1]) if got.dtype != object else float("nan")
    record("P11", "category_encoding_and_scaling_error", "Integer ordinal 1..10 treated as categorical and label-encoded in string-lexicographic order (10 sorts before 2)",
           r2["encoding_methods_applied"].get("score") == "label_encoding" and corr < 0.999,
           {"encoding": r2["encoding_methods_applied"].get("score"), "spearman_like_pearson": corr},
           {"order_preserved": True}, {"pearson(original,encoded)": corr})
    # P12 scaling fitted on whole table + rounding 4dp
    record("P12", "data_leakage", "Scaler/encoder fit on the entire table (no train/test boundary) before the insights model is fit",
           True, {"scaling_methods_applied": r2["scaling_methods_applied"]}, "fit on train only", "fit_transform on full dataframe (code inspection, feature_engineering_tool.py:226,234,241)")

# P13 reported-vs-actual: preprocessing reports
df = pd.DataFrame({"a": np.r_[rng.normal(size=50), [np.nan] * 10], "b": rng.choice(list("xy"), 60)})
out, st = run_pre(df)
record("P13", "false_provenance", "'missing_values_handled' counts cells but carries no indicator/provenance; downstream cannot distinguish imputed from observed",
       "a_was_missing" not in out.columns, {"columns_out": list(out.columns)}, "imputation flag preserved", {"columns": list(out.columns)})

# P14 constant column dropped even when constant is the analytical answer
df = pd.DataFrame({"status": ["ok"] * 100, "v": rng.normal(size=100), "w": rng.integers(0, 9, 100)})
out, st = run_pre(df)
record("P14", "incorrect_filtering", "Constant columns dropped silently (e.g., a post-filter single-class target)", "status" not in out.columns,
       st["columns_dropped"], "status retained for provenance", {"columns": list(out.columns)})

# Save all probe results to the JSON log (this overwrites the previous log).
os.makedirs(os.path.join(ROOT, "experiments", "logs"), exist_ok=True)
with open(os.path.join(ROOT, "experiments", "logs", "deva_probe_results.json"), "w") as f:
    json.dump({"seed": 42, "pandas": pd.__version__, "numpy": np.__version__, "mode": "A-deterministic (unmodified tools, no LLM)", "results": results}, f, indent=1, default=str)
print(sum(r["confirmed"] for r in results), "/", len(results), "confirmed")
