"""Drug Reviews (Drugs.com; Graesser et al. 2018; AutoVal 'Drug Reviews'). Uses the OFFICIAL train/test files; validation carved from train."""
import html, os, re
from common import *
NAME = "AutoVal_DrugReviews"
d, lg = start(NAME)
B = os.path.join(RAW, "_extracted", "AutoVal_DrugReviews")
tr_raw = pd.read_csv(os.path.join(B, "drugsComTrain_raw.tsv"), sep="\t", encoding="utf8"); te_raw = pd.read_csv(os.path.join(B, "drugsComTest_raw.tsv"), sep="\t", encoding="utf8")
tr_raw["official_split"] = "train"; te_raw["official_split"] = "test"
df = pd.concat([tr_raw, te_raw], ignore_index=True).rename(columns={"Unnamed: 0": "review_id"})
before = {"train": inspect(tr_raw, "official train"), "test": inspect(te_raw, "official test")}
lg.info("official train=%d test=%d ; review_id unique=%s", len(tr_raw), len(te_raw), df.review_id.is_unique)
# ---- schema validation
assert set(["review_id", "drugName", "condition", "review", "rating", "date", "usefulCount"]) <= set(df.columns)
assert df.rating.between(1, 10).all()
# ---- text normalisation (non-destructive: raw text kept)
df["review_raw"] = df.review
df["review_clean"] = df.review.map(lambda s: re.sub(r"\s+", " ", html.unescape(str(s)).strip().strip('"').strip()))
df["had_html_entity"] = df.review.str.contains(r"&#?\w+;", regex=True)
df["review_chars"] = df.review_clean.str.len(); df["review_tokens"] = df.review_clean.str.lower().str.findall(r"[a-z']+").map(len)
# ---- 'condition' contains scraped HTML residue ("</span> users found this comment helpful.") -> flag, do not impute
df["condition_raw"] = df.condition
df["condition_corrupt_html"] = df.condition.str.contains("</span>", na=False)
df["condition_missing"] = df.condition.isna()
df["condition_clean"] = df.condition.where(~df.condition_corrupt_html & ~df.condition_missing)
df["date_parsed"] = pd.to_datetime(df.date, format="%B %d, %Y", errors="coerce"); df["date_parse_failed"] = df.date_parsed.isna()
df["sentiment_label"] = np.where(df.rating >= 7, "positive", np.where(df.rating <= 4, "negative", "neutral"))   # DERIVED from rating (rule stated in report)
dup = df.duplicated(["drugName", "condition", "review", "rating", "date", "usefulCount"], keep="first"); df["is_duplicate_content_extra"] = dup
lg.info("missing condition=%d corrupt condition=%d html-entity reviews=%d content-duplicates (kept)=%d", int(df.condition_missing.sum()), int(df.condition_corrupt_html.sum()), int(df.had_html_entity.sum()), int(dup.sum()))
# ---- validation = 15% of OFFICIAL train, random, stratified by rating (seeded); official test untouched
rng = np.random.default_rng(SEED); trix = df.index[df.official_split == "train"]; va = []
for r, ix in df.loc[trix].groupby("rating").groups.items():
    ix = list(ix); rng.shuffle(ix); va += ix[: int(round(0.15 * len(ix)))]
va = pd.Index(sorted(va)); tr = trix.difference(va); te = df.index[df.official_split == "test"]
# ---- train-fitted transforms
df["useful_log1p"] = np.log1p(df.usefulCount); m, s = fit_standard(df.loc[tr, "useful_log1p"]); df["useful_log1p_z"] = (df.useful_log1p - m) / s
mc, sc_ = fit_standard(df.loc[tr, "review_chars"]); df["review_chars_z"] = (df.review_chars - mc) / sc_
dn = {v: i for i, v in enumerate(sorted(df.loc[tr, "drugName"].unique()))}; df["drug_code"] = df.drugName.map(dn).fillna(-1).astype(int)
cn = {v: i for i, v in enumerate(sorted(df.loc[tr, "condition_clean"].dropna().unique()))}; df["condition_code"] = df.condition_clean.map(cn).fillna(-1).astype(int)
df["split"] = ""
for k, ix in (("train", tr), ("validation", va), ("test", te)): df.loc[ix, "split"] = k
out = df.drop(columns=["review"])
save_split(d, lg, NAME, out, tr, va, te, {"strategy": "OFFICIAL train/test files kept; validation = 15% of official train (random, stratified by rating, seed 42)"}, before,
           {"scalers_fit_on_train": {"useful_log1p": {"mean": m, "std": s}, "review_chars": {"mean": mc, "std": sc_}}, "drug_codes_fit_on_train": len(dn), "condition_codes_fit_on_train": len(cn), "rows_removed": 0,
            "sentiment_rule": "rating>=7 positive; <=4 negative; else neutral (derived, not an official label)",
            "raw_files": raw_manifest([os.path.join(RAW, "AutoVal_DrugReviews", "drugsCom_raw.zip")])})
