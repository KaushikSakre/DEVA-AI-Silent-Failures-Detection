"""InfiAgent-DABench (DAEval dev): 257 questions + labels and their CSV tables. Group split by source table."""
import json, os
from common import *
NAME = "InfiAgent-DABench"
d, lg = start(NAME)
base = os.path.join(RAW, "InfiAgent_DABench")
rd = lambda p: pd.DataFrame([json.loads(l) for l in open(os.path.join(base, p), encoding="utf8")])
Q, L = rd("da-dev-questions.jsonl"), rd("da-dev-labels.jsonl")
assert Q.id.is_unique and L.id.is_unique and set(Q.id) == set(L.id)
before = inspect(Q.assign(concepts=Q.concepts.astype(str)), "questions")
df = Q.merge(L, on="id", how="inner", validate="one_to_one")
df["n_answers"] = df.common_answers.map(len)
df["answer_names"] = df.common_answers.map(lambda a: "|".join(x[0] for x in a))
df["answer_values"] = df.common_answers.map(lambda a: json.dumps([x[1] for x in a], ensure_ascii=False))
df["concepts_joined"] = df.concepts.map(lambda c: "|".join(c)); df["n_concepts"] = df.concepts.map(len)
df["question_chars"] = df.question.str.len()
df = df.drop(columns=["common_answers", "concepts"])
tabs = []
for f in sorted(os.listdir(os.path.join(base, "da-dev-tables"))):
    p = os.path.join(base, "da-dev-tables", f)
    try: t = pd.read_csv(p); enc = "utf-8"
    except UnicodeDecodeError: t = pd.read_csv(p, encoding="latin-1"); enc = "latin-1"
    except Exception as e: tabs.append(dict(file=f, error=str(e))); continue
    tabs.append(dict(file=f, rows=len(t), cols=t.shape[1], missing_cells=int(t.isna().sum().sum()), duplicate_rows=int(t.duplicated().sum()),
                     numeric_cols=int(t.select_dtypes("number").shape[1]), encoding=enc, referenced_by_questions=int((df.file_name == f).sum())))
T = pd.DataFrame(tabs); T.to_csv(os.path.join(d, "tables_inventory.csv"), index=False)
lg.info("tables=%d unreferenced=%d ; questions pointing at missing table=%d", len(T), int((T.referenced_by_questions == 0).sum()), int((~df.file_name.isin(T.file)).sum()))
tr, va, te = group_split(df, 'file_name')
assert not (set(df.loc[tr].file_name) & set(df.loc[te].file_name)) and not (set(df.loc[tr].file_name) & set(df.loc[va].file_name))
df["split"] = ""; df.loc[tr, "split"] = "train"; df.loc[va, "split"] = "validation"; df.loc[te, "split"] = "test"
save_split(d, lg, NAME, df, tr, va, te, {"strategy": "own GroupShuffleSplit by file_name (questions on one table never straddle splits); official release = da-dev validation only (257 labelled questions)", "seed": SEED}, before,
           {"level_counts": df.level.value_counts().to_dict(), "tables": {"n": len(T), "total_rows": int(T.rows.sum())},
            "raw_files": raw_manifest([os.path.join(base, "da-dev-questions.jsonl"), os.path.join(base, "da-dev-labels.jsonl")])})
