"""Step 3, v2, of the reuse effective-rank pipeline (Midway3, CPU). Fixes after v1 (reuse_rank.py), whose
singular-value effective rank sat near its ceiling (median 8.6 of 9 at m = 10) and whose backward values were
pulled down by identical texts (one sentence citing several references).

Per focal work and direction (f = how citers use it, b = how it uses its references):
  1. Drop duplicate texts within the work (exact match after whitespace/case normalisation), then units whose
     embedding has cosine >= DUP_COS with an earlier kept unit. n_distinct = units left (of the <= 20 sampled).
  2. On the first m distinct units (m = 10 needs n_distinct >= 10; m = 20 needs >= 20):
     - clusters_t: number of distinct uses = clusters from average-linkage clustering of cosine distance, cut at
       similarity t (t in CUTS): two groups merge only if their units are on average at least t similar.
     - er_sv: v1 measure, exp entropy of normalised singular values of the centred m x d matrix.
     - er_sq: same with squared singular values (eigenvalues of the centred Gram matrix); weights the main uses.
     - er_sim: exp entropy of the normalised eigenvalues of the uncentred m x m cosine-similarity matrix (the
       collaborator's original proposal).
     - cos: mean pairwise cosine.
  3. Works with both directions (m = 10): align = share of the centred forward variance in the top K principal
     directions of the centred backward units; align_null uses another work's backward units.

Output: /scratch/midway3/$USER/sdc_reuse/reuse_rank_v2.parquet and ~/sdc_tmp/oa_cs/reuse_rank_v2.parquet.
"""
import glob, os, re, shutil, time
from multiprocessing import Pool
import numpy as np
import polars as pl
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_reuse"
MAP = f"/scratch/midway3/{os.environ['USER']}/sdc_oa_cs_contexts/s2_map.parquet"
HOME = os.path.expanduser("~/sdc_tmp/oa_cs")
K, DUP_COS, CUTS, MS = 3, 0.95, (0.5, 0.6), (10, 20)
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)


def ent_rank(w):
    w = np.clip(w, 0, None)
    if w.sum() <= 0:
        return np.nan
    p = w / w.sum()
    p = p[p > 0]
    return float(np.exp(-(p * np.log(p)).sum()))


def measures(x):
    out = {}
    g = np.clip(x @ x.T, -1, 1)
    n = len(x)
    out["cos"] = float((g.sum() - n) / (n * (n - 1)))
    d = squareform(1 - g, checks=False)
    z = linkage(np.clip(d, 0, None), method="average")
    for t in CUTS:
        out[f"clusters{int(t * 100)}"] = int(fcluster(z, 1 - t, criterion="distance").max())
    s = np.linalg.svd(x - x.mean(0), compute_uv=False)
    out["er_sv"] = ent_rank(s)
    out["er_sq"] = ent_rank(s ** 2)
    out["er_sim"] = ent_rank(np.linalg.eigvalsh(g))
    return out


def align(xf, xb):
    xf = xf - xf.mean(0); xb = xb - xb.mean(0)
    tot = (xf ** 2).sum()
    if tot <= 1e-9 or (xb ** 2).sum() <= 1e-9:
        return np.nan
    v = np.linalg.svd(xb, full_matrices=False)[2][:K]
    return float(((xf @ v.T) ** 2).sum() / tot)


def dedupe(texts, x):
    keep, seen = [], set()
    for i, t in enumerate(texts):
        key = re.sub(r"\s+", " ", t.lower()).strip()
        if key in seen:
            continue
        if keep and (x[keep] @ x[i]).max() >= DUP_COS:
            continue
        seen.add(key); keep.append(i)
    return keep


def shard(path):
    e = np.load(path.replace("/units/units_", "/emb/emb_").replace(".parquet", ".npy")).astype(np.float32)
    u = pl.read_parquet(path, columns=["dir", "focal", "r", "n_units", "text"])
    assert len(e) == len(u), path
    u = u.with_row_index("i")
    rows, first = {}, {"f": {}, "b": {}}
    for (d, f), g in u.group_by(["dir", "focal"], maintain_order=True):
        g = g.sort("r")
        idx = g["i"].to_numpy()
        x = e[idx]
        keep = dedupe(g["text"].to_list(), x)
        x = x[keep]
        rec = rows.setdefault(f, {"corpusid": f})
        rec[f"n_{d}"] = int(g["n_units"][0]); rec[f"nd_{d}"] = len(keep)
        for m in MS:
            if len(x) >= m:
                for k, v in measures(x[:m]).items():
                    rec[f"{k}_{d}{m}"] = v
        if len(x) >= 10:
            first[d][f] = x[:10]
    keys = [f for f in first["f"] if f in first["b"]]
    for a, b in zip(keys, keys[1:] + keys[:1]):
        rows[a]["align"] = align(first["f"][a], first["b"][a])
        rows[a]["align_null"] = align(first["f"][a], first["b"][b])
    return list(rows.values())


if __name__ == "__main__":
    paths = sorted(glob.glob(f"{OUT}/units/units_*.parquet"))
    with Pool(16) as pool:
        recs = [r for part in pool.imap_unordered(shard, paths) for r in part]
    df = pl.DataFrame(recs, infer_schema_length=None)
    df = pl.read_parquet(MAP).select("wid", "corpusid").join(df, on="corpusid", how="inner")
    df.write_parquet(f"{OUT}/reuse_rank_v2.parquet")
    shutil.copy(f"{OUT}/reuse_rank_v2.parquet", f"{HOME}/reuse_rank_v2.parquet")
    log("works:", len(df))
    for d in "fb":
        log(f"{d}: works with >=10 units {df[f'n_{d}'].drop_nulls().len()}, distinct >=10 {df.filter(pl.col(f'nd_{d}') >= 10).height}, distinct >=20 {df.filter(pl.col(f'nd_{d}') >= 20).height}; median distinct of 20 sampled {df.filter(pl.col(f'n_{d}') >= 20)[f'nd_{d}'].median()}")
        for m in MS:
            for k in ["clusters50", "clusters60", "er_sv", "er_sq", "er_sim", "cos"]:
                s = df[f"{k}_{d}{m}"].drop_nulls() if f"{k}_{d}{m}" in df.columns else pl.Series([])
                if len(s):
                    log(f"  {k}_{d}{m}: median {s.median():.2f}  p10 {s.quantile(0.1):.2f}  p90 {s.quantile(0.9):.2f}  sd {s.std():.2f}")
        c = df.select([f"{k}_{d}10" for k in ["clusters50", "clusters60", "er_sv", "er_sq", "er_sim", "cos"]]).drop_nulls()
        log(f"  {d} spearman (m=10):\n{c.select(pl.all().rank()).corr().with_columns(pl.all().round(2))}")
    for k in ["align", "align_null"]:
        s = df[k].drop_nulls()
        log(f"{k}: median {s.median():.3f}  p10 {s.quantile(0.1):.3f}  p90 {s.quantile(0.9):.3f}  n {len(s)}")
    log("spearman forward vs backward clusters60 (m=10):", df.select(pl.corr("clusters60_f10", "clusters60_b10", method="spearman")).item())
    log("done")
