"""DA-Code: merge task + evaluator configs (500 tasks), inventory gold outputs, stratified split by type x hardness."""
import json, os
from common import *
NAME = "DA-Code"
d, lg = start(NAME)
base = os.path.join(RAW, "DA_Code", "da_code", "configs")
T = pd.DataFrame([json.loads(l) for l in open(os.path.join(base, "task", "all.jsonl"), encoding="utf8")])
E = pd.DataFrame([json.loads(l) for l in open(os.path.join(base, "eval", "eval_all.jsonl"), encoding="utf8")])
assert T.id.is_unique and E.id.is_unique and set(T.id) == set(E.id)
before = inspect(T.assign(post_process=T.post_process.astype(str)), "task config")
df = T.merge(E, on="id", how="inner", validate="one_to_one")
assert len(df) == 500
df["eval_func"] = df.func.map(lambda x: x[0] if isinstance(x, list) and x else str(x))
df["eval_task"] = df.config.map(lambda c: c.get("task")); df["eval_output_type"] = df.config.map(lambda c: c.get("type"))
df["n_post_process"] = df.post_process.map(len)
df["result_spec"] = df.result.map(json.dumps); df["options"] = df.options.map(json.dumps)
df["instruction_chars"] = df.instruction.str.len(); df["instruction_tokens"] = df.instruction.str.split().map(len)
df["category_prefix"] = df.id.str.rsplit("-", n=1).str[0]
gold = os.path.join(RAW, "_extracted", "DA_Code_gold", "gold")
inv = [dict(id=i, n_files=len(os.listdir(os.path.join(gold, i))), bytes=sum(os.path.getsize(os.path.join(gold, i, f)) for f in os.listdir(os.path.join(gold, i)))) for i in os.listdir(gold) if os.path.isdir(os.path.join(gold, i))]
G = pd.DataFrame(inv); G.to_csv(os.path.join(d, "gold_inventory.csv"), index=False)
lg.info("gold folders=%d (matching task ids: %d)", len(G), int(df.id.isin(G.id).sum()))
df = df.drop(columns=["func", "result", "config", "post_process"])
df["has_gold_folder"] = df.id.isin(G.id)
tr, va, te = stratified_split(df, ["type", "hardness"])
df["split"] = ""; df.loc[tr, "split"] = "train"; df.loc[va, "split"] = "validation"; df.loc[te, "split"] = "test"
save_split(d, lg, NAME, df, tr, va, te, {"strategy": "own stratified split by type x hardness (no official split; all 500 tasks are benchmark test tasks)", "seed": SEED}, before,
           {"note": "gold.zip downloaded; source-data zip (needed to execute tasks) NOT downloaded.", "type_counts": df.type.value_counts().to_dict(), "hardness_counts": df.hardness.value_counts().to_dict(),
            "raw_files": raw_manifest([os.path.join(base, "task", "all.jsonl"), os.path.join(base, "eval", "eval_all.jsonl"), os.path.join(RAW, "DA_Code", "drive", "gold.zip")])})
