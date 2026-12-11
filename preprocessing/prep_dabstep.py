"""DABStep: 450 tasks (answers hidden except 10 dev) + payments.csv context table (chronological split)."""
import json, os
from common import *
NAME = "DABStep"
d, lg = start(NAME)
rd = lambda p: pd.DataFrame([json.loads(l) for l in open(os.path.join(RAW, "DABStep", "tasks", p), encoding="utf8")])
A, D = rd("all.jsonl"), rd("dev.jsonl")
assert A.task_id.is_unique and D.task_id.is_unique
extra = D[~D.task_id.isin(A.task_id)]
lg.info("DATA ISSUE (handled): %d of %d dev task_ids are absent from all.jsonl: %s -> appended to task table with source_file=dev.jsonl", len(extra), len(D), extra.task_id.tolist())
A["source_file"] = "all.jsonl"
A = pd.concat([A, extra.assign(source_file="dev.jsonl")], ignore_index=True)
before = inspect(A, "all.jsonl + dev-only tasks")
lg.info("all=%d with-answer=%d ; dev=%d with-answer=%d", len(A), int((A.answer != "").sum()), len(D), int((D.answer != "").sum()))
def atype(g):
    g = g.lower()
    if "comma separated list" in g: return "list"
    if "rounded to" in g and "number" in g: return "number"
    if "country code" in g: return "country_code"
    return "text_other"
A["answer_type"] = A.guidelines.map(atype)
A["question_chars"] = A.question.str.len(); A["question_tokens"] = A.question.str.split().map(len)
A["has_public_answer"] = A.task_id.isin(D.task_id)
A = A.drop(columns=["answer"]).merge(D[["task_id", "answer"]], on="task_id", how="left")
A["official_partition"] = np.where(A.has_public_answer, "dev", "test")
tr = A.index[:0]; va = A.index[A.official_partition == "dev"]; te = A.index[A.official_partition == "test"]
save_split(d, lg, NAME, A, tr, va, te, {"strategy": "OFFICIAL: dev (10 public answers) vs test (answers withheld by benchmark); no train split exists", "seed": SEED}, before,
           {"level_counts": A.level.value_counts().to_dict(), "answer_type_counts": A.answer_type.value_counts().to_dict(),
            "raw_files": raw_manifest([os.path.join(RAW, "DABStep", "tasks", "all.jsonl"), os.path.join(RAW, "DABStep", "tasks", "dev.jsonl")])})
# ---- context table: payments.csv
d2, lg2 = start(NAME + "_payments")
P = pd.read_csv(os.path.join(RAW, "DABStep", "context", "payments.csv"))
b2 = inspect(P, "payments.csv raw"); lg2.info("payments %s cols=%s", P.shape, list(P.columns))
order = (P.year * 1000 + P.day_of_year).rank(method="first"); n = len(P)
tr = P.index[order <= 0.70 * n]; va = P.index[(order > 0.70 * n) & (order <= 0.85 * n)]; te = P.index[order > 0.85 * n]
sc = {}
for c in [c for c in ["eur_amount"] if c in P.columns]:
    m, s = fit_standard(P.loc[tr, c]); sc[c] = {"mean": m, "std": s}; P[c + "_z"] = (P[c] - m) / s
for c in [c for c in P.columns if P[c].isna().any()]:
    P[c + "_missing"] = P[c].isna()   # explicit missingness flags; no imputation of values
codes = {}
for c in [x for x in P.columns if P[x].dtype == object and P[x].nunique() < 200]:
    cm = {v: i for i, v in enumerate(sorted(P.loc[tr, c].dropna().astype(str).unique()))}   # fit on TRAIN only; unseen -> -1
    codes[c] = len(cm); P[c + "_code"] = P[c].astype(str).map(cm).fillna(-1).astype(int)
save_split(d2, lg2, NAME + "_payments", P, tr, va, te, {"strategy": "time-aware chronological split on (year, day_of_year): 70/15/15", "seed": SEED}, b2,
           {"scalers_fit_on_train": sc, "category_code_sizes": codes, "no_rows_removed": True, "raw_files": raw_manifest([os.path.join(RAW, "DABStep", "context", "payments.csv")])})
