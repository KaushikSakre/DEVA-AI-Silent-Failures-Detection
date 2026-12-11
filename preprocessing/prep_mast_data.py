"""MAST-Data (MAD): 1,642 multi-agent execution traces with 14 binary failure-mode labels (supplementary trace-level silent-failure dataset)."""
import ast, json, os
from common import *
NAME = "MAST_Data"
d, lg = start(NAME)
f = os.path.join(RAW, "MAST_Data", "MAD_full_dataset.json")
df = pd.DataFrame(json.load(open(f, encoding="utf8")))
lg.info("traces=%d cols=%s", len(df), list(df.columns))
before = inspect(df.drop(columns=["trace"]).assign(mast_annotation=df.mast_annotation.astype(str).str[:40]), "raw (trace text omitted)")
assert len(df) == 1642
ann = df.mast_annotation.map(lambda x: x if isinstance(x, dict) else ast.literal_eval(x))
A = pd.DataFrame(ann.tolist()); A.columns = ["fm_" + c for c in A.columns]
assert A.shape[1] == 14 and set(A.stack().unique()) <= {0.0, 1.0}, "unexpected annotation schema"
annotated = A.notna().all(axis=1)
lg.info("DATA ISSUE (kept, flagged): %d traces have null annotations in all 14 modes -> labels left NaN, annotated=False", int((~annotated).sum()))
df = pd.concat([df.drop(columns=["mast_annotation"]), A], axis=1)
df["trace_id_unique"] = df.mas_name + "|" + df.benchmark_name + "|" + df.llm_name + "|" + df.trace_id.astype(str)
dupkeys = df.trace_id_unique[df.trace_id_unique.duplicated(keep=False)]
lg.info("DATA ISSUE (handled): %d rows share a (mas|benchmark|llm|trace_id) key across %d keys -> kept; rows of one key are assigned to the same split (possible repeated runs of one task)", len(dupkeys), dupkeys.nunique())
df["annotated"] = annotated; df["n_failure_modes"] = A.sum(axis=1).where(annotated); df["any_failure"] = (df.n_failure_modes > 0).where(annotated)
df["trace_chars"] = df.trace.str.len(); df["trace_lines"] = df.trace.str.count("\n") + 1
lg.info("any_failure=%d ; per-mode prevalence=%s", int((df.any_failure == True).sum()), A.sum().to_dict())
# split by independent run/task key: rows sharing a key never straddle splits
tr, va, te = group_split(df, "trace_id_unique")
assert not (set(df.loc[tr].trace_id_unique) & set(df.loc[te].trace_id_unique)) and not (set(df.loc[tr].trace_id_unique) & set(df.loc[va].trace_id_unique))
lg.info("frameworks per split: %s", {k: sorted(df.loc[ix].mas_name.unique().tolist()) for k, ix in (("train", tr), ("validation", va), ("test", te))})
df["split"] = ""; df.loc[tr, "split"] = "train"; df.loc[va, "split"] = "validation"; df.loc[te, "split"] = "test"
m, s = fit_standard(np.log1p(df.loc[tr, "trace_chars"])); df["trace_chars_logz"] = (np.log1p(df.trace_chars) - m) / s
mm = {v: i for i, v in enumerate(sorted(df.loc[tr, "mas_name"].unique()))}; df["mas_code"] = df.mas_name.map(mm).fillna(-1).astype(int)
df.drop(columns=["trace"]).to_csv(os.path.join(d, "metadata_all.csv"), index=False)   # light table without raw trace text
save_split(d, lg, NAME, df, tr, va, te, {"strategy": "own split, one trace = one independent run, group-disjoint on (mas|benchmark|llm|trace_id) (no official split; dataset ships as a single train file)", "seed": SEED}, before,
           {"scalers_fit_on_train": {"log1p_trace_chars": {"mean": m, "std": s}}, "failure_prevalence": A.sum().to_dict(), "rows_removed": 0,
            "note": "Annotations are LLM-assisted MAST labels, not exhaustive ground truth; trace/task identity across frameworks is not provided, so independence of tasks across splits cannot be verified.",
            "raw_files": raw_manifest([f])}, fmt="jsonl")
