"""Low-impact papers that score high on the other three dimensions, and Surprise x Convergence interactions.

Factor scores: the published CS solution (factors_v9) applied as in factor_case_studies.py (within-year percentile
ranks of the eleven measures, regression scores, then percentiles across the sample).

1. Profile "low Impact, high on the rest": Impact percentile <= lo and Disruption, Surprise, Convergence >= hi.
   Observed count vs the count expected if the four scores were independent (lo * (1-hi)^3 * N; each score is a
   uniform percentile). The group is described against all papers and against other low-Impact papers: five-year
   citers, references, the raw measures, and long-run citations (2025 total, percentile within year), the share
   later reaching the top 10% / 1% of 2025 citations within year. Top papers listed by long-run citations.
   Caveat recorded in the output: CD5 and the generalization share are computed from few citers when impact is low.
2. Interaction: does being high on Surprise and Convergence together carry more than the sum of each?
   Outcomes: notable (top 1% of 2025 citations within year), landmark (top 0.01%), and the long-run citation
   percentile. Logistic / linear models on standardized factor scores with and without Impact as a control:
   outcome ~ D + S + C (+ I) + S x C. Plus the outcome rate in every Surprise decile x Convergence decile cell and the
   ratio of the observed rate to the additive (no-interaction) prediction from the main-effects model.

Outputs (output_dir): profile_summary.csv, profile_examples.csv, interaction_models.csv, interaction_grid.csv, surprise_by_hole_filling.csv,
summary.txt. Figure: <run>_interaction.{png,pdf}.

    uv run python src/shaky_foundations/scripts/factor_interactions.py configs/shaky_foundations/factor_interactions.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import matplotlib
import numpy as np
import polars as pl
from scipy.optimize import minimize

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.figures import figure_path
from src.shaky_foundations.scripts.analyze_factors import add_derived
from src.shaky_foundations.scripts.factor_robustness import pct
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "factors_dir", "factor_names", "lo", "hi", "n_examples", "notable_pct",
            "landmark_pct", "n_bins"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for f in ["loadings.csv", "spearman.csv"]:
        if not (Path(config["factors_dir"]) / f).exists():
            raise FileNotFoundError(f"FATAL: {config['factors_dir']}/{f} missing")


def logit_fit(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Logistic regression by Newton-type optimisation; returns coefficients and standard errors."""
    X1 = np.column_stack([np.ones(len(X)), X])

    def f(b):
        z = X1 @ b
        ll = np.sum(y * z - np.logaddexp(0, z))
        p = 1 / (1 + np.exp(-z))
        return -ll, -(X1.T @ (y - p))
    b0 = np.zeros(X1.shape[1])
    b0[0] = np.log(y.mean() / (1 - y.mean()))
    b = minimize(f, b0, jac=True, method="L-BFGS-B", options={"maxiter": 2000, "gtol": 1e-10}).x
    p = 1 / (1 + np.exp(-(X1 @ b)))
    cov = np.linalg.inv((X1 * (p * (1 - p))[:, None]).T @ X1)
    return b, np.sqrt(np.diag(cov))


def ols_fit(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    X1 = np.column_stack([np.ones(len(X)), X])
    b, *_ = np.linalg.lstsq(X1, y, rcond=None)
    resid = y - X1 @ b
    cov = np.linalg.inv(X1.T @ X1) * resid.var(ddof=X1.shape[1])
    return b, np.sqrt(np.diag(cov))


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

    fdir = Path(config["factors_dir"])
    load = pl.read_csv(fdir / "loadings.csv")
    cols = load["measure"].to_list()
    rot = load.drop("measure").to_numpy()
    names = [config["factor_names"][f"F{i + 1}"] for i in range(rot.shape[1])]
    D, S, I, C = names
    raw = add_derived(pl.read_parquet(config["measures_path"]))
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()).drop_nulls(cols)
    x = pct(df, cols)
    corr = np.corrcoef(x, rowvar=False)
    if not np.allclose(corr, pl.read_csv(fdir / "spearman.csv").drop("measure").to_numpy(), atol=1e-6):
        raise ValueError("FATAL: rebuilt correlation matrix differs from the saved factor run")
    s = ((x - x.mean(0)) / x.std(0)) @ np.linalg.solve(corr, rot)
    s_pct = (np.argsort(np.argsort(s, axis=0), axis=0) + 0.5) / len(s)
    df = df.with_columns([pl.Series(n, s_pct[:, j]) for j, n in enumerate(names)]
                         + [pl.Series(f"z_{n}", (s[:, j] - s[:, j].mean()) / s[:, j].std()) for j, n in enumerate(names)])
    df = df.with_columns(cite_pct=(pl.col("cites_total_2025").rank("average").over("year") - 0.5)
                         / pl.col("cites_total_2025").count().over("year"),
                         citers5=pl.col("log_citers5").exp() - 1, refs=pl.col("log_refs").exp() - 1)
    df = df.with_columns(notable=(pl.col("cite_pct") >= 1 - config["notable_pct"]).cast(pl.Int8),
                         landmark=(pl.col("cite_pct") >= 1 - config["landmark_pct"]).cast(pl.Int8),
                         top10=(pl.col("cite_pct") >= 0.9).cast(pl.Int8))
    if args.debug:
        df = df.sample(200_000, seed=0)
    N = df.height
    lo, hi = config["lo"], config["hi"]
    lines = [f"papers: {N:,}; factor percentiles: low <= {lo}, high >= {hi}"]

    # ---------- 1: low Impact, high on the rest ----------
    low_i = pl.col(I) <= lo
    prof = low_i & (pl.col(D) >= hi) & (pl.col(S) >= hi) & (pl.col(C) >= hi)
    df = df.with_columns(group=pl.when(prof).then(pl.lit("low impact, high D+S+C"))
                         .when(low_i).then(pl.lit("other low impact")).otherwise(pl.lit("rest")))
    n_obs = df.filter(prof).height
    n_exp = lo * (1 - hi) ** 3 * N
    lines.append(f"low Impact & high Disruption, Surprise, Convergence: {n_obs:,} observed vs {n_exp:,.0f} if independent "
                 f"(ratio {n_obs / n_exp:.2f})")
    for other in [D, S, C]:   # pairwise: low Impact & high on one other
        o = df.filter(low_i & (pl.col(other) >= hi)).height
        lines.append(f"  low Impact & high {other}: {o:,} vs {lo * (1 - hi) * N:,.0f} expected (ratio {o / (lo * (1 - hi) * N):.2f})")
    desc = ["citers5", "refs", "cd5", "fang_g", "fang_f", "l_surprise", "novel_pair_frac", "size_H0", "size_H1",
            "cites_total_2025", "cite_pct"]
    summ = (df.group_by("group").agg(pl.len().alias("n"), *[pl.col(c).median().alias(f"median_{c}") for c in desc],
                                     (pl.col("size_H0") > 0).mean().alias("share_fills_H0"),
                                     (pl.col("citers5") <= 2).mean().alias("share_citers5_le2"),
                                     pl.col("top10").mean().alias("share_top10_2025"),
                                     pl.col("notable").mean().alias("share_top1_2025"))
            .sort("group"))
    summ.write_csv(out / "profile_summary.csv")
    ex = (df.filter(prof).sort("cites_total_2025", descending=True).head(config["n_examples"])
          .select("title", "year", "cites_total_2025", "cite_pct", "citers5", "refs", *names))
    ex.write_csv(out / "profile_examples.csv")
    # does the D+S+C profile matter for long-run citations among low-impact papers? (within the low-Impact stratum)
    li = df.filter(low_i)
    by_count = (li.with_columns(n_high=((pl.col(D) >= hi).cast(pl.Int8) + (pl.col(S) >= hi).cast(pl.Int8)
                                        + (pl.col(C) >= hi).cast(pl.Int8)))
                .group_by("n_high").agg(pl.len(), pl.col("cite_pct").mean().alias("mean_cite_pct"),
                                        pl.col("top10").mean().alias("share_top10_2025")).sort("n_high"))
    by_count.write_csv(out / "profile_by_number_high.csv")

    # ---------- 2: Surprise x Convergence ----------
    mrows = []
    zD, zS, zI, zC = (df[f"z_{n}"].to_numpy() for n in names)
    for outcome, kind in [("notable", "logit"), ("landmark", "logit"), ("cite_pct", "ols")]:
        y = df[outcome].to_numpy().astype(float)
        for ctrl in [False, True]:
            X = np.column_stack([zD, zS, zC] + ([zI] if ctrl else []) + [zS * zC])
            terms = [D, S, C] + ([I] if ctrl else []) + [f"{S} x {C}"]
            b, se = (logit_fit if kind == "logit" else ols_fit)(X, y)
            for t, bb, ss in zip(["intercept"] + terms, b, se):
                mrows.append({"outcome": outcome, "model": kind, "controls_impact": ctrl, "term": t, "coef": bb,
                              "se": ss, "z": bb / ss, **({"odds_ratio": float(np.exp(bb))} if kind == "logit" else {})})
    # 2b: the score-based Convergence is defined mostly by small weights on other measures for the ~88% of papers that
    # fill no hole, so also test Surprise x hole filling directly (fills = size_H0 > 0 or size_H1 > 0; and the
    # within-year percentile of the hole size among fillers).
    fills = ((df["size_H0"] > 0) | (df["size_H1"] > 0)).to_numpy().astype(float)
    for outcome, kind in [("notable", "logit"), ("landmark", "logit"), ("cite_pct", "ols")]:
        y = df[outcome].to_numpy().astype(float)
        X = np.column_stack([zD, zS, zI, fills, zS * fills])
        b, se = (logit_fit if kind == "logit" else ols_fit)(X, y)
        for t, bb, ss in zip(["intercept", D, S, I, "fills a hole", f"{S} x fills a hole"], b, se):
            mrows.append({"outcome": outcome, "model": kind + " (hole filling)", "controls_impact": True, "term": t,
                          "coef": bb, "se": ss, "z": bb / ss, **({"odds_ratio": float(np.exp(bb))} if kind == "logit" else {})})
    M = pl.DataFrame(mrows)
    M.write_csv(out / "interaction_models.csv")

    nb = config["n_bins"]
    df = df.with_columns(sbin=(pl.col(S) * nb).floor().clip(0, nb - 1).cast(pl.Int8),
                         cbin=(pl.col(C) * nb).floor().clip(0, nb - 1).cast(pl.Int8))
    # additive prediction: main-effects-only logistic model (D, S, C, I), averaged within cell
    y = df["notable"].to_numpy().astype(float)
    Xm = np.column_stack([zD, zS, zC, zI])
    bm, _ = logit_fit(Xm, y)
    pred = 1 / (1 + np.exp(-(np.column_stack([np.ones(N), Xm]) @ bm)))
    grid = (df.with_columns(pred=pl.Series(pred))
            .group_by("sbin", "cbin").agg(pl.len().alias("n"), pl.col("notable").mean().alias("notable_rate"),
                                          pl.col("pred").mean().alias("additive_pred"),
                                          pl.col("cite_pct").mean().alias("mean_cite_pct"),
                                          pl.col(I).mean().alias("mean_impact_pct"))
            .with_columns(ratio=pl.col("notable_rate") / pl.col("additive_pred")).sort("sbin", "cbin"))
    grid.write_csv(out / "interaction_grid.csv")
    hole = (df.with_columns(fills=pl.Series(fills).cast(pl.Int8), pred=pl.Series(pred))
            .group_by("sbin", "fills").agg(pl.len().alias("n"), pl.col("notable").mean().alias("notable_rate"),
                                           pl.col("pred").mean().alias("additive_pred"),
                                           pl.col("landmark").sum().alias("landmarks"))
            .sort("fills", "sbin"))
    hole.write_csv(out / "surprise_by_hole_filling.csv")

    with pl.Config(tbl_rows=60, tbl_cols=30, tbl_width_chars=260, fmt_str_lengths=80, float_precision=3):
        text = "\n".join(lines) + f"\n\n{summ}\n\nlow-Impact papers by number of the other three factors high\n{by_count}\n\n" \
               f"notable rate by Surprise decile and hole filling\n{hole}\n\nexamples (most cited by 2025)\n{ex}\n\n{M.filter(pl.col('term') != 'intercept')}\n\n" \
               "caveat: in the low-Impact group CD5 and the generalization share rest on few citers (see share_citers5_le2)\n"
    (out / "summary.txt").write_text(text)
    print(text)

    # ---------- figure: notable rate and observed / additive ratio by Surprise x Convergence decile ----------
    plt.rcParams.update({"font.family": "Arial", "font.size": 6, "pdf.fonttype": 42, "axes.linewidth": 0.5})
    fig, axes = plt.subplots(1, 2, figsize=(150 / 25.4, 62 / 25.4))
    R = np.full((nb, nb), np.nan)
    Q = np.full((nb, nb), np.nan)
    for r in grid.iter_rows(named=True):
        R[r["cbin"], r["sbin"]] = r["notable_rate"] * 100
        Q[r["cbin"], r["sbin"]] = r["ratio"]
    seq = LinearSegmentedColormap.from_list("s", ["#f7f6f3", "#b9d3f0", "#2a78d6", "#123f7a"])
    div = LinearSegmentedColormap.from_list("d", ["#2a78d6", "#f2f1ee", "#d9822b"])
    im0 = axes[0].imshow(R, origin="lower", cmap=seq, aspect="auto")
    im1 = axes[1].imshow(Q, origin="lower", cmap=div, norm=TwoSlopeNorm(1.0, vmin=min(0.5, np.nanmin(Q)),
                                                                         vmax=max(1.5, np.nanmax(Q))), aspect="auto")
    for ax, im, lab in [(axes[0], im0, "Top 1% by 2025 citations (%)"), (axes[1], im1, "Observed / additive prediction")]:
        ax.set_xlabel("Surprise decile")
        ax.set_ylabel("Convergence decile")
        ax.set_xticks(range(nb), range(1, nb + 1))
        ax.set_yticks(range(nb), range(1, nb + 1))
        ax.tick_params(length=0)
        cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.03)
        cb.set_label(lab)
        cb.outline.set_linewidth(0.5)
    fig.tight_layout()
    base = figure_path(out, "interaction")
    fig.savefig(base.with_suffix(".png"), dpi=300)
    fig.savefig(base.with_suffix(".pdf"))
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
