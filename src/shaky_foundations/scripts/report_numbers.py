"""Numbers quoted in the 2026-12-12 taxonomy report that the factor and figure scripts do not print.

From a saved factor run (factors_dir: loadings.csv, spearman.csv) and its measure table:
  promax_phi.csv      factor correlations under promax (power 4), aligned to the varimax factors
  forced_k.csv        varimax loadings when one more factor than retained is forced
  hits_by_decile.csv  share of papers in the year's top tenth by citations to 2025, by within-year decile of each factor
  summary.txt         prescience-surprise Spearman; share closing a gap / loop; highly-cited share for gap closers vs
                      not; landmark and notable-paper factor medians and convergence thirds
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.scripts.analyze_factors import add_derived, varimax
from src.shaky_foundations.scripts.factor_robustness import pct, promax
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "factors_dir", "factor_names", "landmark_scores_path", "notable_scores_path"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    config = load_config(args.config)
    for k in REQUIRED:
        if k not in config:
            raise ValueError(f"FATAL: '{k}' is required in config")
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    fdir = Path(config["factors_dir"])
    load = pl.read_csv(fdir / "loadings.csv")
    cols = load["measure"].to_list()
    rot = load.drop("measure").to_numpy()
    names = config["factor_names"]
    k = rot.shape[1]
    lines = []

    raw = add_derived(pl.read_parquet(config["measures_path"]))
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()).drop_nulls(cols)
    x = pct(df, cols)
    corr = np.corrcoef(x, rowvar=False)
    if not np.allclose(corr, pl.read_csv(fdir / "spearman.csv").drop("measure").to_numpy(), atol=1e-6):
        raise ValueError("FATAL: rebuilt correlation matrix differs from the saved factor run")
    lines.append(f"n = {df.height:,}")

    # Promax, aligned to varimax by congruence (sign and order).
    pat, phi = promax(rot)
    c = (rot.T @ pat) / np.outer(np.linalg.norm(rot, axis=0), np.linalg.norm(pat, axis=0))
    order = np.abs(c).argmax(axis=1)
    sign = np.sign(c[np.arange(k), order])
    phi = phi[np.ix_(order, order)] * np.outer(sign, sign)
    pl.DataFrame({"factor": names, **{n: phi[:, j] for j, n in enumerate(names)}}).write_csv(out / "promax_phi.csv")
    off = [(names[i], names[j], phi[i, j]) for i in range(k) for j in range(i + 1, k)]
    lines.append("promax phi: " + ", ".join(f"{a}-{b} {v:.2f}" for a, b, v in off))

    # One more factor than retained.
    w, v = np.linalg.eigh(corr)
    idx = np.argsort(w)[::-1][:k + 1]
    rk = varimax(v[:, idx] * np.sqrt(w[idx]))
    rk = rk * np.sign(rk[np.abs(rk).argmax(axis=0), np.arange(k + 1)])
    pl.DataFrame({"measure": cols, **{f"F{j + 1}": rk[:, j] for j in range(k + 1)}}).write_csv(out / "forced_k.csv")

    # Factor-score percentiles, as in factor_case_studies.
    s = ((x - x.mean(0)) / x.std(0)) @ np.linalg.solve(corr, rot)
    s_pct = (np.argsort(np.argsort(s, axis=0), axis=0) + 0.5) / len(s)
    df = df.with_columns([pl.Series(n, s_pct[:, j]) for j, n in enumerate(names)])
    df = df.with_columns(hit=(pl.col("cites_total_2025").rank("average", descending=True).over("year")
                              <= pl.len().over("year") * 0.1))
    dec = []
    for n in names:
        d = (df.with_columns(decile=((pl.col(n).rank("average").over("year") - 0.5) / pl.len().over("year") * 10)
                             .floor().cast(pl.Int32) + 1)
             .group_by("decile").agg(share_hit=pl.col("hit").mean(), n=pl.len()).sort("decile")
             .with_columns(factor=pl.lit(n)))
        dec.append(d)
    dec = pl.concat(dec)
    dec.write_csv(out / "hits_by_decile.csv")
    for n in names:
        d = dec.filter(pl.col("factor") == n)["share_hit"].to_list()
        lines.append(f"hits by {n} decile: " + " ".join(f"{v:.3f}" for v in d) + f"  (top/bottom {d[-1] / d[0]:.2f})")
    for m in ["size_H0", "size_H1"]:
        f = df[m] > 0
        lines.append(f"{m}: closes {f.mean():.3f}; hit rate closers {df.filter(f)['hit'].mean():.3f} "
                     f"vs others {df.filter(~f)['hit'].mean():.3f}")
    lines.append(f"rho(prescience, surprise) = {df.select(pl.corr('l_prescience', 'l_surprise', method='spearman')).item():.2f}")

    # Landmarks and notable papers.
    land = pl.read_csv(config["landmark_scores_path"])
    pcols = [f"F{j + 1}_pct" for j in range(k)]
    lines.append(f"landmarks in sample: {land.height}")
    for j, n in enumerate(names):
        c_ = land[pcols[j]]
        lines.append(f"  {n}: median {c_.median():.2f}, above median {(c_ > 0.5).sum()}, top third {(c_ >= 2 / 3).sum()}, "
                     f"bottom third {(c_ <= 1 / 3).sum()}")
    nt = pl.read_parquet(config["notable_scores_path"])
    lines.append(f"notable (top 1% cited in sample): {nt.height:,}; medians " +
                 ", ".join(f"{n} {nt[n].median():.2f}" for n in names))

    (out / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    with pl.Config(tbl_rows=20, float_precision=2):
        print(pl.read_csv(out / "forced_k.csv"))
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
