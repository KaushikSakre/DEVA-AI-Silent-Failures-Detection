"""Shared helpers for Assignment-3 preprocessing. Raw files are only ever read."""
import sys, os, json, hashlib, time, datetime, logging
sys.modules.setdefault("pyarrow", None)  # host policy blocks pyarrow DLL; pandas falls back
import numpy as np, pandas as pd
sys.modules.pop("pyarrow", None)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
OUT = os.path.join(ROOT, "processed")
SEED = 42

def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()

def start(name):
    d = os.path.join(OUT, name); os.makedirs(d, exist_ok=True)
    lg = logging.getLogger(name); lg.handlers.clear(); lg.setLevel(logging.INFO)
    fh = logging.FileHandler(os.path.join(d, "execution_log.txt"), mode="w", encoding="utf8")
    fh.setFormatter(logging.Formatter("%(asctime)s %(message)s")); lg.addHandler(fh)
    sh = logging.StreamHandler(); sh.setFormatter(logging.Formatter(name + ": %(message)s")); lg.addHandler(sh)
    lg.info("start seed=%s pandas=%s numpy=%s", SEED, pd.__version__, np.__version__)
    return d, lg

def inspect(df, label=""):
    """Schema / quality snapshot. Duplicates counted, never removed."""
    s = {"label": label, "rows": int(len(df)), "cols": int(df.shape[1]),
         "dtypes": {c: str(t) for c, t in df.dtypes.items()},
         "missing": {c: int(v) for c, v in df.isna().sum().items() if v},
         "missing_total": int(df.isna().sum().sum())}
    try:
        s["duplicate_rows"] = int(df.duplicated().sum())
    except TypeError:  # unhashable cells (lists/dicts)
        s["duplicate_rows"] = int(df.astype(str).duplicated().sum())
    num = df.select_dtypes("number")
    if num.shape[1]:
        d = num.describe().T[["mean", "std", "min", "50%", "max"]]
        s["numeric"] = {c: {k: (None if pd.isna(v) else float(v)) for k, v in r.items()} for c, r in d.iterrows()}
    cat = {}
    for c in df.columns:
        if df[c].dtype == object:
            try:
                nu = int(df[c].nunique(dropna=True))
            except TypeError:
                continue
            cat[c] = {"n_unique": nu}
            if nu <= 25:
                cat[c]["counts"] = {str(k): int(v) for k, v in df[c].value_counts(dropna=False).head(25).items()}
    s["categorical"] = cat
    return s

def save_split(d, lg, name, df, tr, va, te, split_info, before, extra=None, fmt="csv"):
    """tr/va/te: index labels into df (or boolean masks). Writes files + manifest + before/after stats."""
    parts = {"train": df.loc[tr], "validation": df.loc[va] if va is not None else df.iloc[0:0], "test": df.loc[te]}
    after = {}
    for k, p in parts.items():
        if len(p) == 0:
            continue
        fn = os.path.join(d, f"{k}.{fmt}")
        if fmt == "csv": p.to_csv(fn, index=False)
        else: p.to_json(fn, orient="records", lines=True, force_ascii=False)
        after[k] = inspect(p, k); lg.info("wrote %s rows=%d", fn, len(p))
    ids = {k: set(map(int, p.index)) for k, p in parts.items()}
    assert not (ids["train"] & ids["validation"]) and not (ids["train"] & ids["test"]) and not (ids["validation"] & ids["test"]), "split overlap"
    rep = {"dataset": name, "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "seed": SEED,
           "split": split_info, "sizes": {k: len(p) for k, p in parts.items()}, "before": before, "after": after}
    if extra: rep.update(extra)
    with open(os.path.join(d, "inspection_before_after.json"), "w", encoding="utf8") as f:
        json.dump(rep, f, indent=1, default=str)
    lg.info("split sizes %s", rep["sizes"])
    return rep

def stratified_split(df, strata, fracs=(0.7, 0.15, 0.15), seed=SEED):
    """Deterministic stratified train/val/test index split. Strata with <3 rows go wholly to train."""
    rng = np.random.default_rng(seed)
    tr, va, te = [], [], []
    key = df[strata].astype(str).agg("|".join, axis=1) if isinstance(strata, list) else df[strata].astype(str)
    for _, idx in df.groupby(key, sort=True).groups.items():
        idx = list(idx); rng.shuffle(idx); n = len(idx)
        if n < 3:
            tr += idx; continue
        nv = max(1, int(round(n * fracs[1]))); nt = max(1, int(round(n * fracs[2])))
        te += idx[:nt]; va += idx[nt:nt + nv]; tr += idx[nt + nv:]
    return tr, va, te

def group_split(df, group_col, fracs=(0.7, 0.15, 0.15), seed=SEED):
    """Group-disjoint split (sklearn's GroupShuffleSplit DLL is blocked on this host). Whole groups are assigned greedily to hit target sizes."""
    rng = np.random.default_rng(seed)
    sizes = df.groupby(group_col).size(); groups = list(sizes.index); rng.shuffle(groups)
    tgt = [fracs[0] * len(df), fracs[1] * len(df), fracs[2] * len(df)]; cur = [0, 0, 0]; assign = {}
    for g in sorted(groups, key=lambda g: -sizes[g]):  # biggest groups first, to whichever bucket is furthest below target
        k = int(np.argmax([tgt[i] - cur[i] for i in range(3)])); assign[g] = k; cur[k] += sizes[g]
    a = df[group_col].map(assign)
    return list(df.index[a == 0]), list(df.index[a == 1]), list(df.index[a == 2])

def fit_standard(train_series):
    """Return (mean, std) fitted on TRAIN only."""
    m = float(train_series.mean()); s = float(train_series.std(ddof=0)); return m, (s if s > 0 else 1.0)

def raw_manifest(paths):
    return {os.path.relpath(p, ROOT).replace("\\", "/"): {"sha256": sha256(p), "bytes": os.path.getsize(p)} for p in paths if os.path.exists(p)}  # raw ZIPs may be deleted; see reports/raw_zip_sha256.txt
