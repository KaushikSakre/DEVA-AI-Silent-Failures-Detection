"""AutoVal FBPosts: paired dirty/clean Facebook-post records over 53 weekly partitions (Redyuk et al., EDBT 2021).
Corruption is the phenomenon of interest: nothing in the dirty side is repaired. Time-aware split by week."""
import csv, os
from common import *
NAME = "AutoVal_FBPosts"
d, lg = start(NAME)
B = os.path.join(RAW, "AutoVal_FBPosts")
rd = lambda n: pd.read_csv(os.path.join(B, n), sep="\t", quoting=csv.QUOTE_NONE, dtype=str, keep_default_na=False, na_values=[""], encoding="utf8")
dirty_full, clean, dsh = rd("FBPosts_dirty.tsv"), rd("FBPosts_clean.tsv"), rd("FBPosts_dirty_shortened.tsv")
lg.info("dirty_full=%d clean=%d dirty_shortened=%d (AutoVal paper total 11,157 = %d)", len(dirty_full), len(clean), len(dsh), len(dirty_full) + len(clean))
before = {"dirty_full": inspect(dirty_full, "dirty_full"), "clean": inspect(clean, "clean"), "dirty_shortened": inspect(dsh, "dirty_shortened")}
assert clean.line.is_unique and dsh.line.is_unique and set(clean.line) == set(dsh.line)
FIELDS = ["page", "week", "num_likes", "domain", "outlet", "title", "description", "contenttype", "image", "url", "text", "id", "right_of_center"]
c = clean.set_index("line"); s = dsh.set_index("line").loc[c.index]
P = pd.DataFrame(index=c.index)
for f in FIELDS:
    P["clean_" + f] = c[f]; P["dirty_" + f] = s[f]
    P["changed_" + f] = (c[f].fillna("<NA>") != s[f].fillna("<NA>"))
chg = [x for x in P.columns if x.startswith("changed_")]
P["n_changed_fields"] = P[chg].sum(axis=1); P["is_corrupted"] = P.n_changed_fields > 0
P["week"] = pd.to_numeric(c.week).astype(int); P["page"] = c.page
P = P.reset_index().rename(columns={"index": "line"})
lg.info("pairs=%d corrupted(any field differs)=%d ; changed-field frequencies=%s", len(P), int(P.is_corrupted.sum()), P[chg].sum().to_dict())
def feats(txt, pfx, df):
    df[pfx + "_text_chars"] = txt.fillna("").str.len()
    df[pfx + "_mojibake"] = txt.fillna("").str.contains("Ã|â€|â\x80", regex=True)
feats(P.clean_text, "clean", P); feats(P.dirty_text, "dirty", P)
# partition-equality check against the published weekly partition files
pc = sum(len(rd(f"partitions/clean/FBPosts_clean_{i}.tsv")) for i in range(1, 54)); pdr = sum(len(rd(f"partitions/dirty/FBPosts_dirty_{i}.tsv")) for i in range(1, 54))
lg.info("weekly partition rows: clean=%d dirty=%d (pairs=%d)", pc, pdr, len(P)); assert pc == pdr == len(P)
wk = sorted(P.week.unique()); tr_w, va_w, te_w = [w for w in wk if w <= 37], [w for w in wk if 38 <= w <= 45], [w for w in wk if w >= 46]
tr, va, te = P.index[P.week.isin(tr_w)], P.index[P.week.isin(va_w)], P.index[P.week.isin(te_w)]
nl = {}
for side in ("clean", "dirty"):
    v = pd.to_numeric(P[side + "_num_likes"], errors="coerce"); P[side + "_num_likes_num"] = v; P[side + "_num_likes_parse_failed"] = P[side + "_num_likes"].notna() & v.isna()
m, s_ = fit_standard(np.log1p(P.loc[tr, "clean_num_likes_num"].dropna())); nl = {"log1p_mean": m, "log1p_std": s_}
for side in ("clean", "dirty"): P[side + "_num_likes_logz"] = (np.log1p(P[side + "_num_likes_num"]) - m) / s_   # fit on clean TRAIN only
pg = {v: i for i, v in enumerate(sorted(P.loc[tr, "page"].dropna().unique()))}; P["page_code"] = P.page.map(pg).fillna(-1).astype(int)
# stacked long view for detector experiments (label 0=clean, 1=dirty), same split as its pair
stk = pd.concat([P[["line", "week", "page"]].assign(variant="clean", label=0, text=P.clean_text, num_likes=P.clean_num_likes, mojibake=P.clean_mojibake),
                 P[["line", "week", "page"]].assign(variant="dirty", label=1, text=P.dirty_text, num_likes=P.dirty_num_likes, mojibake=P.dirty_mojibake)], ignore_index=True)
stk["split"] = np.where(stk.week <= 37, "train", np.where(stk.week <= 45, "validation", "test")); stk.to_csv(os.path.join(d, "stacked_clean_dirty.csv"), index=False)
un = dirty_full[~dirty_full.line.isin(P.line)].copy(); un["week_int"] = pd.to_numeric(un.week, errors="coerce")
un["split"] = np.where(un.week_int <= 37, "train", np.where(un.week_int <= 45, "validation", "test")); un.to_csv(os.path.join(d, "dirty_without_clean_counterpart.csv"), index=False)
lg.info("dirty records with no clean counterpart=%d (kept; truth unknown)", len(un))
save_split(d, lg, NAME, P, tr, va, te, {"strategy": "time-aware by week: 1-37 train, 38-45 validation, 46-53 test; a clean/dirty pair never straddles splits", "train_weeks": [tr_w[0], tr_w[-1]], "val_weeks": [va_w[0], va_w[-1]], "test_weeks": [te_w[0], te_w[-1]]}, before,
           {"scalers_fit_on_train": nl, "page_codes_fit_on_train": len(pg), "unpaired_dirty_rows": len(un), "rows_removed": 0,
            "note": "Mojibake and other dirty-side corruption deliberately NOT repaired. Labels (is_corrupted) derive from field-level differences between FBPosts_dirty_shortened and FBPosts_clean, as published by the dataset authors.",
            "raw_files": raw_manifest([os.path.join(B, n) for n in ("FBPosts_dirty.tsv", "FBPosts_clean.tsv", "FBPosts_dirty_shortened.tsv", "LICENSE")])})
