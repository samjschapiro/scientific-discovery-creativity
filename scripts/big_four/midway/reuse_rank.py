"""Step 3 of the reuse effective-rank pipeline (Midway3, CPU): effective rank per work and direction.

For each focal work and direction (f = how citers use it, b = how it uses its references), take its first m units
(a random sample, see build_oa_cs_reuse_units.py), centre the embeddings, and compute the singular values s of the
m x d matrix. Effective rank (Roy & Vetterli 2007) = exp(entropy of s / sum(s)); it runs from 1 (all units differ
along one direction) to m - 1 (after centring). Computed for m = 10 (works with >= 10 units) and m = 20 (>= 20).
Also: mean pairwise cosine of the m = 10 uncentred embeddings (how similar the uses are), and, for works with both
directions, alignment = share of the centred forward variance (m = 10) lying in the span of the top K principal
directions of the centred backward units (m = 10); align_null pairs the work's forward units with the next work's
backward units in the shard, as a baseline.

Output: /scratch/midway3/$USER/sdc_reuse/reuse_rank.parquet with wid (OpenAlex), corpusid, n_f, n_b, er_f10,
er_f20, er_b10, er_b20, cos_f10, cos_b10, align, align_null; and ~/sdc_tmp/oa_cs/reuse_rank.parquet (copy).
"""
import glob, os, shutil, time
from multiprocessing import Pool
import numpy as np
import polars as pl

OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_reuse"
MAP = f"/scratch/midway3/{os.environ['USER']}/sdc_oa_cs_contexts/s2_map.parquet"
HOME = os.path.expanduser("~/sdc_tmp/oa_cs")
K = 3
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)


def erank(x):
    s = np.linalg.svd(x - x.mean(0), compute_uv=False)
    p = s / s.sum()
    p = p[p > 0]
    return float(np.exp(-(p * np.log(p)).sum()))


def mean_cos(x):
    g = x @ x.T
    n = len(x)
    return float((g.sum() - np.trace(g)) / (n * (n - 1)))


def align(xf, xb):
    xf = xf - xf.mean(0); xb = xb - xb.mean(0)
    v = np.linalg.svd(xb, full_matrices=False)[2][:K]
    return float((xf @ v.T).__pow__(2).sum() / (xf ** 2).sum())


def shard(path):
    emb_path = path.replace("/units/units_", "/emb/emb_").replace(".parquet", ".npy")
    u = pl.read_parquet(path, columns=["dir", "focal", "r", "n_units"])
    e = np.load(emb_path).astype(np.float32)
    assert len(e) == len(u), path
    u = u.with_row_index("i")
    rows, firstb = {}, {}
    for (d, f), g in u.group_by(["dir", "focal"], maintain_order=True):
        idx = g.sort("r")["i"].to_numpy()
        x = e[idx]
        rec = rows.setdefault(f, {"corpusid": f})
        rec[f"n_{d}"] = int(g["n_units"][0])
        rec[f"er_{d}10"] = erank(x[:10])
        rec[f"er_{d}20"] = erank(x[:20]) if len(x) >= 20 else None
        rec[f"cos_{d}10"] = mean_cos(x[:10])
        if d == "b":
            firstb[f] = x[:10]
        else:
            rec["_f"] = x[:10]
    keys = [f for f in rows if "_f" in rows[f] and f in firstb]
    for a, b in zip(keys, keys[1:] + keys[:1]):
        rows[a]["align"] = align(rows[a]["_f"], firstb[a])
        rows[a]["align_null"] = align(rows[a]["_f"], firstb[b])
    for r in rows.values():
        r.pop("_f", None)
    return list(rows.values())


if __name__ == "__main__":
    paths = sorted(glob.glob(f"{OUT}/units/units_*.parquet"))
    missing = [p for p in paths if not os.path.exists(p.replace("/units/units_", "/emb/emb_").replace(".parquet", ".npy"))]
    assert not missing, f"embeddings missing for {missing}"
    with Pool(16) as pool:
        recs = [r for part in pool.imap_unordered(shard, paths) for r in part]
    cols = ["corpusid", "n_f", "n_b", "er_f10", "er_f20", "er_b10", "er_b20", "cos_f10", "cos_b10", "align", "align_null"]
    df = pl.DataFrame([{c: r.get(c) for c in cols} for r in recs], schema={c: (pl.Int64 if c in ("corpusid", "n_f", "n_b") else pl.Float64) for c in cols})
    df = pl.read_parquet(MAP).select("wid", "corpusid").join(df, on="corpusid", how="inner")
    df.write_parquet(f"{OUT}/reuse_rank.parquet")
    shutil.copy(f"{OUT}/reuse_rank.parquet", f"{HOME}/reuse_rank.parquet")
    log("works:", len(df), "| forward m10:", df["er_f10"].drop_nulls().len(), "m20:", df["er_f20"].drop_nulls().len(),
        "| backward m10:", df["er_b10"].drop_nulls().len(), "m20:", df["er_b20"].drop_nulls().len(),
        "| both:", df["align"].drop_nulls().len())
    for c in ["er_f10", "er_f20", "er_b10", "er_b20", "cos_f10", "cos_b10", "align", "align_null"]:
        s = df[c].drop_nulls()
        log(f"{c}: median {s.median():.3f}, p10 {s.quantile(0.1):.3f}, p90 {s.quantile(0.9):.3f}")
    log("corr(er_f10, er_b10):", df.select(pl.corr("er_f10", "er_b10")).item())
    log("done")
