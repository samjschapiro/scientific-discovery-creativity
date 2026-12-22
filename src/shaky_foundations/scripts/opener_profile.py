"""Where do Kedrick et al. (2026) problem-openers sit on the four dimensions? Readable alternatives to AUCs.

Factor scores as in analyze_factors.py (regression weights on within-year percentile ranks of the saved run's
measures), for the published sample and for every Kedrick-labelled paper. Each labelled paper's score is turned
into a percentile against the published sample. Per class (gap_opener, novel_pair_non_opener, neither) and factor:
median and mean percentile, share in the top and bottom fifth, standardized mean difference vs each other class
(Cohen's d, pooled sd), and the ratio of shares in the bottom/top fifth. Raw behaviour per class: share closing a
gap (size_H0 > 0), share closing a loop (size_H1 > 0), share with any new concept pair, median surprise
percentile within year.

Outputs (output_dir): profile.csv, contrasts.csv, raw.csv, config.yaml, summary.txt.

    uv run python src/shaky_foundations/scripts/opener_profile.py configs/shaky_foundations/opener_profile.yaml
"""
import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.scripts.analyze_factors import add_derived, year_pct
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "factors_dir", "factor_names"]
CLASSES = ["gap_opener", "novel_pair_non_opener", "neither"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config_path")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    config = load_config(args.config_path)
    missing = [k for k in REQUIRED if k not in config]
    if missing:
        raise ValueError(f"FATAL: config missing {missing}")
    fdir = Path(config["factors_dir"])
    for p in [Path(config["measures_path"]), fdir / "loadings.csv", fdir / "spearman.csv"]:
        if not p.exists():
            raise FileNotFoundError(f"FATAL: {p} missing")
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")

    load = pl.read_csv(fdir / "loadings.csv")
    cols = load["measure"].to_list()
    rot = load.drop("measure").to_numpy()
    names = config["factor_names"]
    raw = add_derived(pl.read_parquet(config["measures_path"]))
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()).drop_nulls(cols)
    x = year_pct(df, cols).select(cols).to_numpy()
    corr = np.corrcoef(x, rowvar=False)
    saved = pl.read_csv(fdir / "spearman.csv").drop("measure").to_numpy()
    if np.abs(corr - saved).max() > 1e-6:
        raise ValueError("FATAL: rebuilt correlation matrix does not match the saved run")
    weights = np.linalg.solve(corr, rot)
    mu, sd = x.mean(axis=0), x.std(axis=0)
    ref = np.sort(((x - mu) / sd) @ weights, axis=0)

    lab = raw.filter(pl.col("kedrick_class").is_not_null()).drop_nulls(cols)
    lp = year_pct(lab, cols)
    s = ((lp.select(cols).to_numpy() - mu) / sd) @ weights
    pct = np.column_stack([np.searchsorted(ref[:, j], s[:, j]) / len(ref) for j in range(len(names))])
    cls = lab["kedrick_class"].to_numpy()

    prof, con = [], []
    for c in CLASSES:
        m = cls == c
        for j, nm in enumerate(names):
            p = pct[m, j]
            prof.append({"class": c, "factor": nm, "n": int(m.sum()), "median_pct": float(np.median(p)),
                         "mean_pct": float(p.mean()), "share_top_fifth": float((p >= 0.8).mean()),
                         "share_bottom_fifth": float((p < 0.2).mean())})
    for other in CLASSES[1:]:
        a, b = cls == "gap_opener", cls == other
        for j, nm in enumerate(names):
            sa, sb = s[a, j], s[b, j]
            pooled = np.sqrt(((len(sa) - 1) * sa.var(ddof=1) + (len(sb) - 1) * sb.var(ddof=1)) / (len(sa) + len(sb) - 2))
            pa, pb = pct[a, j], pct[b, j]
            con.append({"comparison": f"gap_opener vs {other}", "factor": nm, "d": float((sa.mean() - sb.mean()) / pooled),
                        "bottom_fifth_ratio": float((pa < 0.2).mean() / (pb < 0.2).mean()),
                        "top_fifth_ratio": float((pa >= 0.8).mean() / (pb >= 0.8).mean())})
    rw = (lab.with_columns(lp["l_surprise"].alias("surprise_pct"))
          .group_by("kedrick_class").agg(pl.len().alias("n"), (pl.col("size_H0") > 0).mean().alias("share_closes_gap"),
                                         (pl.col("size_H1") > 0).mean().alias("share_closes_loop"),
                                         (pl.col("novel_pair_frac") > 0).mean().alias("share_new_pair"),
                                         pl.col("surprise_pct").median().alias("median_surprise_pct"))
          .sort("kedrick_class"))
    pl.DataFrame(prof).write_csv(out / "profile.csv")
    pl.DataFrame(con).write_csv(out / "contrasts.csv")
    rw.write_csv(out / "raw.csv")
    with pl.Config(tbl_rows=40, tbl_width_chars=200, float_precision=3):
        txt = "\n".join(str(t) for t in [pl.DataFrame(prof), pl.DataFrame(con), rw])
    (out / "summary.txt").write_text(f"published sample {len(df):,}; labelled papers {len(lab):,}\n{txt}\n")
    print((out / "summary.txt").read_text())
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
