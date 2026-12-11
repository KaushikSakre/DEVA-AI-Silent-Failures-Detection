"""UCI Online Retail (D. Chen, 2015; also AutoVal's retail dataset). Time-aware split by InvoiceDate. No row removal."""
import os
from common import *
NAME = "UCI_OnlineRetail"
d, lg = start(NAME)
src = os.path.join(RAW, "_extracted", "UCI_OnlineRetail", "Online Retail.xlsx")
df = pd.read_excel(src, dtype={"InvoiceNo": str, "StockCode": str, "Description": str, "Country": str})
lg.info("read %s rows", len(df)); before = inspect(df, "raw xlsx")
# ---- type / schema validation
exp = ["InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country"]
assert list(df.columns) == exp, list(df.columns)
assert pd.api.types.is_datetime64_any_dtype(df.InvoiceDate)
df["CustomerID"] = df.CustomerID.map(lambda v: None if pd.isna(v) else str(int(v)))   # identifier, not a number
df["InvoiceNo"] = df.InvoiceNo.str.strip(); df["StockCode"] = df.StockCode.str.strip()
# ---- flags (information-preserving; no rows dropped, no clipping)
df["is_cancellation"] = df.InvoiceNo.str.startswith("C")
df["is_adjustment_invoice"] = df.InvoiceNo.str.startswith("A")
df["customer_missing"] = df.CustomerID.isna(); df["description_missing"] = df.Description.isna()
df["qty_nonpositive"] = df.Quantity <= 0; df["price_nonpositive"] = df.UnitPrice <= 0
df["stockcode_nonproduct"] = ~df.StockCode.str.match(r"^\d{5}")   # POST, DOT, M, BANK CHARGES ...
df["line_total"] = df.Quantity * df.UnitPrice
dup_size = df.groupby(exp, dropna=False)["Quantity"].transform("size"); df["exact_duplicate_group_size"] = dup_size; df["is_exact_duplicate_extra"] = df.duplicated(exp, keep="first")
lg.info("cancellations=%d customer_missing=%d qty<=0=%d price<=0=%d exact-duplicate extra rows=%d (all retained)", int(df.is_cancellation.sum()), int(df.customer_missing.sum()), int(df.qty_nonpositive.sum()), int(df.price_nonpositive.sum()), int(df.is_exact_duplicate_extra.sum()))
df["year_month"] = df.InvoiceDate.dt.strftime("%Y-%m"); df["hour"] = df.InvoiceDate.dt.hour; df["dow"] = df.InvoiceDate.dt.dayofweek
# ---- time-aware split (rank by time, then 70/15/15; ties stay together via date boundary)
t = df.InvoiceDate.sort_values(); n = len(df); b1, b2 = t.iloc[int(0.70 * n)], t.iloc[int(0.85 * n)]
tr, va, te = df.index[df.InvoiceDate < b1], df.index[(df.InvoiceDate >= b1) & (df.InvoiceDate < b2)], df.index[df.InvoiceDate >= b2]
assert df.loc[tr].InvoiceDate.max() < df.loc[va].InvoiceDate.min() and df.loc[va].InvoiceDate.max() < df.loc[te].InvoiceDate.min()
# invoices must not straddle the boundary: a given InvoiceNo shares one timestamp, so this is guaranteed; verify
assert not (set(df.loc[tr].InvoiceNo) & set(df.loc[te].InvoiceNo))
# ---- train-fitted robust scaling (median/IQR) -- heavy tails and returns are kept, scaling only
sc = {}
for c in ["Quantity", "UnitPrice", "line_total"]:
    med = float(df.loc[tr, c].median()); q1, q3 = df.loc[tr, c].quantile([.25, .75]); iqr = float(q3 - q1) or 1.0
    sc[c] = {"median": med, "iqr": iqr}; df[c + "_robust"] = (df[c] - med) / iqr
cm = {v: i for i, v in enumerate(sorted(df.loc[tr, "Country"].dropna().unique()))}
df["country_code"] = df.Country.map(cm).fillna(-1).astype(int)
freq = df.loc[tr, "Country"].value_counts(normalize=True); df["country_freq_train"] = df.Country.map(freq).fillna(0.0)
df["split"] = ""
for k, ix in (("train", tr), ("validation", va), ("test", te)): df.loc[ix, "split"] = k
save_split(d, lg, NAME, df, tr, va, te, {"strategy": "time-aware by InvoiceDate quantiles 70/15/15", "boundaries": [str(b1), str(b2)]}, before,
           {"scalers_fit_on_train": sc, "country_codes_fit_on_train": len(cm), "rows_removed": 0,
            "note": "Cancellations, negative quantities, zero prices, missing CustomerID and exact duplicates are retained and flagged (they are real data-quality phenomena).",
            "raw_files": raw_manifest([os.path.join(RAW, "UCI_OnlineRetail", "online_retail.zip")])})
