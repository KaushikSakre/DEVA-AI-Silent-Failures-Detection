"""AutoVal Flights (Li et al. 2012 'Truth Finding on the Deep Web' flight data, 31 daily partitions, Dec 2011).
Source rows are kept (conflicting values between sources are the phenomenon of interest). Time-aware split by partition date."""
import glob, os, re, warnings
warnings.filterwarnings('ignore')
from common import *
NAME = "AutoVal_Flights"
d, lg = start(NAME)
COLS = ["source", "flight", "sched_dep_raw", "actual_dep_raw", "dep_gate", "sched_arr_raw", "actual_arr_raw", "arr_gate"]
TCOLS = ["flight", "sched_dep_raw", "actual_dep_raw", "dep_gate", "sched_arr_raw", "actual_arr_raw", "arr_gate"]
files = sorted(glob.glob(os.path.join(RAW, "_extracted", "AutoVal_Flights", "clean_flight", "*-data.txt")))
tfiles = {os.path.basename(f)[:10]: f for f in glob.glob(os.path.join(RAW, "_extracted", "AutoVal_Flights_truth", "flight_truth", "*-truth.txt"))}
parts = []
for f in files:
    x = pd.read_csv(f, sep="\t", header=None, names=COLS, dtype=str, keep_default_na=False, na_values=[""], quoting=3, encoding="utf8", encoding_errors="replace")
    x["partition_date"] = os.path.basename(f)[:10]; parts.append(x)
df = pd.concat(parts, ignore_index=True)
lg.info("partitions=%d rows=%d (earlier draft quoted 147,640; observed differs)", len(files), len(df))
before = inspect(df, "raw concatenated")

MON = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
R_TIME_DATE = re.compile(rf"^(\d{{1,2}}:\d{{2}})\s*([AaPp][Mm]?)?\s*({MON})\s+(\d{{1,2}})$")          # 8:56 PMDec 28 / 9:10pDec 28
R_DATE_TIME = re.compile(rf"^(?:[A-Z][a-z]{{2}},?\s*)?({MON})\s+(\d{{1,2}})\s*-?\s*(\d{{1,2}}:\d{{2}})\s*([AaPp][Mm]?)?$")  # Dec 27 - 4:21pm / Wed, Dec 28 8:23 AM
PLACEHOLDER = re.compile(r"contact airline|not available|^-+$|^n/?a$", re.I)

def norm_ts(v, pdate):
    """Return (normalised string or None, kind) ; kind in ok/placeholder/unparsed. Year inferred from partition date (Dec->Jan rolls to next year)."""
    s = re.sub(r"\([+-]\d\d:\d\d\)", "", v)
    s = s.replace("&nbsp", " "); s = re.sub(r"\((?:Estimated|Actual|Scheduled)[^)]*\)?", "", s, flags=re.I)
    s = re.sub(r"(EST|CST|MST|PST|EDT|CDT|MDT|PDT|AST|HST|AKST|UTC|GMT)", "", s).replace("*", "")
    s = re.sub(r"\s+", " ", s).strip()
    if not s: return None, "placeholder"
    if PLACEHOLDER.search(s): return None, "placeholder"
    yr = int(pdate[:4]); pm = int(pdate[5:7])
    def ampm(x): return "" if not x else ("AM" if x[0] in "aA" else "PM")
    m = R_TIME_DATE.match(s)
    if m: t, ap, mon, day = m.groups()
    else:
        m = R_DATE_TIME.match(s)
        if not m: return s, "ok"
        mon, day, t, ap = m.groups()
    mi = MON.split("|").index(mon) + 1
    y = yr + 1 if (mi == 1 and pm == 12) else yr
    return f"{mon} {day} {y} {t} {ampm(ap)}".strip(), "ok"

def parse_col(series, pdates):
    pairs = pd.DataFrame({"v": series, "p": pdates}).dropna(subset=["v"]).drop_duplicates()
    m, kind = {}, {}
    for v, p in zip(pairs.v, pairs.p):
        c, k = norm_ts(v, p)
        try: m[(v, p)] = pd.to_datetime(c, format="mixed", errors="raise") if c else pd.NaT
        except Exception: m[(v, p)] = pd.NaT
        kind[(v, p)] = "placeholder" if k == "placeholder" else ("ok" if pd.notna(m[(v, p)]) else "unparsed")
    keys = list(zip(series, pdates))
    return pd.Series([m.get(k, pd.NaT) for k in keys], index=series.index), pd.Series([kind.get(k, "empty") for k in keys], index=series.index)

for c in ["sched_dep", "actual_dep", "sched_arr", "actual_arr"]:
    df[c], kind = parse_col(df[c + "_raw"], df.partition_date); df[c + "_kind"] = kind; df[c + "_parse_failed"] = kind == "unparsed"; df[c + "_placeholder"] = kind == "placeholder"
    lg.info("%s parsed: %d, unparsed: %d, placeholder text: %d, empty: %d", c, int(df[c].notna().sum()), int(df[c + "_parse_failed"].sum()), int(df[c + "_placeholder"].sum()), int(df[c + "_raw"].isna().sum()))
    lg.info("  top unparsed patterns: %s", df.loc[df[c + "_parse_failed"], c + "_raw"].str.replace(r"\d", "9", regex=True).value_counts().head(4).to_dict())
fl = df.flight.str.extract(r"^(?P<carrier>[A-Za-z0-9]+)-(?P<flight_no>[^-]+)-(?P<origin>[A-Za-z]{3})-(?P<dest>[A-Za-z]{3})$")
df = pd.concat([df, fl], axis=1); df["flight_key_parsed"] = fl.carrier.notna()
df["dep_delay_min"] = (df.actual_dep - df.sched_dep).dt.total_seconds() / 60
df["arr_delay_min"] = (df.actual_arr - df.sched_arr).dt.total_seconds() / 60
for c in ["sched_dep_raw", "actual_dep_raw", "dep_gate", "sched_arr_raw", "actual_arr_raw", "arr_gate"]:
    df[c.replace("_raw", "") + "_missing"] = df[c].isna()   # explicit missingness flags; nothing is imputed
# ---- ground truth join (gold standard exists only for a sample of flights; label = disagreement with truth)
T = []
for dt, f in sorted(tfiles.items()):
    t = pd.read_csv(f, sep="\t", header=None, names=TCOLS, dtype=str, keep_default_na=False, na_values=[""], quoting=3, encoding="utf8", encoding_errors="replace")
    t["partition_date"] = dt; T.append(t)
T = pd.concat(T, ignore_index=True); lg.info("truth rows=%d unique (date,flight)=%d", len(T), len(T.drop_duplicates(["partition_date", "flight"])))
for c in ["sched_dep", "actual_dep", "sched_arr", "actual_arr"]: T[c], _ = parse_col(T[c + "_raw"], T.partition_date)
Tu = T.drop_duplicates(["partition_date", "flight"]).set_index(["partition_date", "flight"])
key = pd.MultiIndex.from_frame(df[["partition_date", "flight"]])
df["truth_available"] = key.isin(Tu.index)
mism = []
for c in ["sched_dep", "actual_dep", "sched_arr", "actual_arr"]:
    tv = Tu[c].reindex(key).values
    diff = (df[c].values - tv) / np.timedelta64(1, "m")
    df["mismatch_" + c] = np.where(df.truth_available & df[c].notna() & ~pd.isna(tv), np.abs(diff) > 0, np.nan)
    mism.append("mismatch_" + c)
for c in ["dep_gate", "arr_gate"]:
    tv = Tu[c].reindex(key).values
    df["mismatch_" + c] = np.where(df.truth_available & df[c].notna() & pd.notna(tv), df[c].values != tv, np.nan); mism.append("mismatch_" + c)
df["any_mismatch_vs_truth"] = np.where(df.truth_available, df[mism].fillna(0).max(axis=1) > 0, np.nan)
lg.info("rows with truth=%d ; any mismatch=%d", int(df.truth_available.sum()), int((df.any_mismatch_vs_truth == 1).sum()))
# ---- time-aware split on partition date: first 21 days train / next 5 validation / last 5 test
dates = sorted(df.partition_date.unique()); tr_d, va_d, te_d = dates[:21], dates[21:26], dates[26:]
tr, va, te = df.index[df.partition_date.isin(tr_d)], df.index[df.partition_date.isin(va_d)], df.index[df.partition_date.isin(te_d)]
assert max(tr_d) < min(va_d) < min(te_d)
# train-fitted transforms
sc = {}
for c in ["dep_delay_min", "arr_delay_min"]:
    m, s = fit_standard(df.loc[tr, c].dropna()); sc[c] = {"mean": m, "std": s}; df[c + "_z"] = (df[c] - m) / s
sm = {v: i for i, v in enumerate(sorted(df.loc[tr, "source"].dropna().unique()))}
df["source_code"] = df.source.map(sm).fillna(-1).astype(int); df["partition_split"] = ""
for k, ix in (("train", tr), ("validation", va), ("test", te)): df.loc[ix, "partition_split"] = k
save_split(d, lg, NAME, df, tr, va, te, {"strategy": "time-aware: partition dates 1-21 train, 22-26 validation, 27-31 test (sorted by date; no shuffling)", "train_dates": [tr_d[0], tr_d[-1]], "val_dates": [va_d[0], va_d[-1]], "test_dates": [te_d[0], te_d[-1]]}, before,
           {"scalers_fit_on_train": sc, "source_codes_fit_on_train": len(sm), "n_sources": int(df.source.nunique()), "truth_rows": int(len(T)), "rows_removed": 0,
            "note": "Timestamps parsed as local time with UTC offsets/tz abbreviations stripped (published values mix formats); raw strings preserved. Duplicates/conflicts retained.",
            "raw_files": raw_manifest(files[:1] + list(tfiles.values())[:1] + [os.path.join(RAW, "AutoVal_Flights", "clean_flight.zip"), os.path.join(RAW, "AutoVal_Flights", "flight_truth.zip")])})
