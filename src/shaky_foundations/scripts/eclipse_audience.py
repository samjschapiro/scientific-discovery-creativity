"""Do papers reach the audience of the work they cite, or a new one? Within-reference comparison of audience overlap.

Input: the testable paper-reference pairs of an eclipse_scan run (pairs.parquet, papers.parquet). For each pair,
`overlap` is the cosine similarity between the topic mix of the reference's citers in the five years before the
paper and of the paper's own citers in the five years after (eclipse_scan.py).

Among papers citing the SAME reference (reference fixed effects, so its field, age and former audience are held
fixed), regress overlap on the four factor percentiles, log 5-year citations, log number of later citers, the
paper's field and year. A second model adds the share of the paper's later citers who also cite the reference,
which removes the part of the overlap that follows mechanically from shared citers (and so from how the
citation-based factors are built). Standard errors are clustered by reference. The same model is fitted per field.

Outputs (output_dir): coefficients.csv, by_field.csv, deciles.csv (with reference-clustered SEs), summary.txt.
Figure (track figures folder): <run>_deciles.

    uv run python src/shaky_foundations/scripts/eclipse_audience.py configs/shaky_foundations/eclipse_audience.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import matplotlib
import numpy as np
import polars as pl

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations import nature_style as ns
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "scan_dir", "factor_names", "min_post_citers", "min_field_pairs"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for f in ["pairs.parquet", "papers.parquet"]:
        if not (Path(config["scan_dir"]) / f).exists():
            raise FileNotFoundError(f"FATAL: {config['scan_dir']}/{f} missing; run eclipse_scan first")


def within_ols(df: pl.DataFrame, xs: list[str], cats: list[str], y: str = "overlap", g: str = "r") -> pl.DataFrame:
    """OLS of y on xs + dummies(cats) with fixed effects for g (within transform); SEs clustered by g."""
    D = df.select(y, g, *xs, *cats).to_dummies(columns=cats, drop_first=True)
    cols = [c for c in D.columns if c not in (y, g)]
    dm = D.with_columns([(pl.col(c).cast(pl.Float64) - pl.col(c).cast(pl.Float64).mean().over(g)).alias(c) for c in [y] + cols])
    X, Y = dm.select(cols).to_numpy().astype(float), dm[y].to_numpy()
    keep = X.std(axis=0) > 0
    X, cols = X[:, keep], [c for c, k in zip(cols, keep) if k]
    inv = np.linalg.inv(X.T @ X)
    b = inv @ X.T @ Y
    e = Y - X @ b
    idx = np.unique(D[g].to_numpy(), return_inverse=True)[1]
    S = np.zeros((idx.max() + 1, X.shape[1]))
    np.add.at(S, idx, X * e[:, None])
    se = np.sqrt(np.diag(inv @ (S.T @ S) @ inv))
    return pl.DataFrame({"term": cols, "coef": b, "se": se}).filter(pl.col("term").is_in(xs))


def decile_means(df: pl.DataFrame, value: str, factor: str, cluster: str = "r") -> pl.DataFrame:
    """Mean of `value` by decile of `factor`, with a standard error clustered by `cluster`."""
    d = df.drop_nulls(value).with_columns(dec=(pl.col(factor) * 10).floor().clip(0, 9))
    d = d.with_columns(e=pl.col(value) - pl.col(value).mean().over("dec"))
    s = d.group_by("dec", cluster).agg(se_part=pl.col("e").sum().pow(2))
    return (d.group_by("dec").agg(mean=pl.col(value).mean(), k=pl.len())
            .join(s.group_by("dec").agg(ss=pl.col("se_part").sum()), on="dec")
            .with_columns(se=pl.col("ss").sqrt() / pl.col("k")).drop("ss").sort("dec"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"] + ("_debug" if args.debug else ""), overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    ns.apply()

    names = config["factor_names"]
    scan = Path(config["scan_dir"])
    pairs = pl.read_parquet(scan / "pairs.parquet")
    papers = pl.read_parquet(scan / "papers.parquet")
    df = (pairs.join(papers.select("pid", "field", "log_citers5", *names), on="pid")
          .filter(pl.col("n_post_citers") >= config["min_post_citers"])
          .with_columns(share_cite_r=pl.col("co") / pl.col("n_post_citers"), log_post=pl.col("n_post_citers").log())
          .filter(pl.len().over("r") > 1))   # fixed effects need at least two citing papers per reference
    if args.debug:
        df = df.filter(pl.col("r").hash(0) % 20 == 0)

    base = names + ["log_citers5", "log_post"]
    coef = pl.concat([within_ols(df, base, ["T", "field"]).with_columns(model=pl.lit("A: factors")),
                      within_ols(df, base + ["share_cite_r"], ["T", "field"]).with_columns(model=pl.lit("B: + shared citers"))])
    coef.write_csv(out / "coefficients.csv")

    rows = []
    for (f,), g in df.group_by("field"):
        g = g.filter(pl.len().over("r") > 1)
        if g.height >= config["min_field_pairs"]:
            rows.append(within_ols(g, base + ["share_cite_r"], ["T"]).with_columns(field=pl.lit(f), n=pl.lit(g.height)))
    by_field = pl.concat(rows).sort("field", "term")
    by_field.write_csv(out / "by_field.csv")

    # Deciles of each factor: overlap minus the mean overlap of the same reference's citing papers.
    dm = df.with_columns(ov_dm=pl.col("overlap") - pl.col("overlap").mean().over("r"))
    dec = pl.concat([decile_means(dm, "ov_dm", n).rename({"mean": "ov_dm", "k": "n"}).with_columns(factor=pl.lit(n))
                     for n in names]).sort("factor", "dec")
    dec.write_csv(out / "deciles.csv")

    # Figure: one panel, single column; each line labelled at its right end (marker shapes also distinguish them).
    fig, ax = plt.subplots(figsize=(ns.SINGLE, 62 * ns.MM), layout="constrained")
    ends = {}
    for n in names:
        d = dec.filter(pl.col("factor") == n).sort("dec")
        x, yv, se = d["dec"].to_numpy() + 1, d["ov_dm"].to_numpy(), d["se"].to_numpy()
        ax.fill_between(x, yv - 1.96 * se, yv + 1.96 * se, color=ns.FACTOR_COLORS[n], alpha=0.2, lw=0)
        ax.plot(x, yv, color=ns.FACTOR_COLORS[n], marker=ns.FACTOR_MARKERS[n], ms=2.8, lw=1.0, mec="white", mew=0.3)
        ends[n] = yv[-1]
    for n, y_end in ends.items():
        ax.annotate(n, (10, y_end), xytext=(4, 0), textcoords="offset points", va="center", fontsize=5.5, color=ns.INK)
    ax.axhline(0, color=ns.MUTED, lw=0.5, ls=ns.DASH, zorder=0)
    ns.decile_axis(ax, "Decile of the citing paper on each factor")
    ax.set_xlim(0.5, 12.8)
    ax.spines["bottom"].set_bounds(1, 10)
    ax.set_ylabel("Topic match with the reference's earlier\naudience, relative to its other citing papers")
    fig.get_layout_engine().set(h_pad=2 * ns.MM, w_pad=2 * ns.MM)
    ns.save(fig, out, "deciles")

    sd = dm["ov_dm"].std()
    with pl.Config(tbl_rows=80, tbl_width_chars=160, float_precision=4):
        summ = (f"pairs {df.height:,}; references {df['r'].n_unique():,}; papers {df['pid'].n_unique():,}\n"
                f"overlap mean {df['overlap'].mean():.3f}; within-reference sd {sd:.3f}\n\n"
                f"within-reference OLS (reference FE, year and field dummies; SE clustered by reference):\n{coef}\n\n"
                f"by field (model B, year dummies), fields with >= {config['min_field_pairs']:,} pairs:\n"
                f"{by_field.filter(pl.col('term').is_in(names))}\n\n"
                f"deciles:\n{dec}\n")
        (out / "summary.txt").write_text(summ)
        print(summ)
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
