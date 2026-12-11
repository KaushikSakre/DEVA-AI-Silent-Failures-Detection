"""KramaBench: flatten 104 tasks (+ subtasks), stratified split by domain x level. No official split exists (test-only benchmark)."""
import glob, json, os, re
from common import *
NAME = "KramaBench"
d, lg = start(NAME)
files = sorted(f for f in glob.glob(os.path.join(RAW, "KramaBench", "workload", "*.json")) if not re.search(r"tiny|quick", f))
rows, subs = [], []
for f in files:
    dom = os.path.basename(f)[:-5]
    for t in json.load(open(f, encoding="utf8")):
        lvl = "hard" if "-hard-" in t["id"] else ("easy" if "-easy-" in t["id"] else "unknown")
        rows.append(dict(task_id=t["id"], domain=dom, level=lvl, query=t["query"], answer=json.dumps(t["answer"], ensure_ascii=False),
                         answer_type=t["answer_type"], runtime_s=t.get("runtime"), n_data_sources=len(t.get("data_sources", [])),
                         data_sources=json.dumps(t.get("data_sources", [])), n_subtasks=len(t.get("subtasks", [])),
                         deepresearch_subset=t.get("deepresearch_subset"), query_chars=len(t["query"]), query_tokens=len(t["query"].split())))
        for s in t.get("subtasks", []):
            subs.append(dict(subtask_id=s["id"], task_id=t["id"], step=s.get("step"), query=s["query"], answer=json.dumps(s["answer"], ensure_ascii=False), answer_type=s["answer_type"]))
df = pd.DataFrame(rows); sub = pd.DataFrame(subs)
lg.info("tasks=%d subtasks=%d (README claims 104/633)", len(df), len(sub))
before = inspect(df, "raw flattened")
assert df.task_id.is_unique and set(sub.task_id) <= set(df.task_id)
dups = sub[sub.duplicated("subtask_id", keep=False)]
lg.info("DATA ISSUE (kept, flagged): duplicate subtask_id values in source: %s", dups.subtask_id.unique().tolist())
sub["subtask_id_duplicated_in_source"] = sub.duplicated("subtask_id", keep=False)
sub["subtask_ordinal"] = sub.groupby("task_id").cumcount() + 1
tr, va, te = stratified_split(df, ["domain", "level"])
df["split"] = ""; df.loc[tr, "split"] = "train"; df.loc[va, "split"] = "validation"; df.loc[te, "split"] = "test"
sub["split"] = sub.task_id.map(df.set_index("task_id").split)  # subtasks follow their parent task -> no leakage
sub.to_csv(os.path.join(d, "subtasks_all.csv"), index=False)
inv = []
for dom in ("archeology", "legal", "environment"):
    p = os.path.join(RAW, "KramaBench", "data", dom, "input")
    fl = [os.path.join(a, b) for a, _, c in os.walk(p) for b in c]
    inv.append(dict(domain=dom, files=len(fl), bytes=sum(os.path.getsize(x) for x in fl)))
pd.DataFrame(inv).to_csv(os.path.join(d, "data_subset_inventory.csv"), index=False)
save_split(d, lg, NAME, df, tr, va, te, {"strategy": "own stratified split by domain x level (no official split; benchmark is test-only)", "seed": SEED}, before,
           {"subtask_counts": sub.split.value_counts().to_dict(), "n_subtasks": len(sub), "data_subset": inv,
            "note": "Data files downloaded only for archeology, legal, environment; astronomy, biomedical, wildfire data skipped; workloads for all six domains kept.",
            "raw_files": raw_manifest(files)})
