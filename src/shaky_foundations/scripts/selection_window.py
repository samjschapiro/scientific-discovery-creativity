"""Does a longer selection window (10 or 20 years) change who counts as selected? (delayed uptake vs thin corpus)

Selection (F1 of a factor run) is scored twice for the same papers, with the same factor-score weights:
  - 5-year:  the published factor scores (forward measures over t+1..t+5)
  - long:    the three forward measures (prescience, adoption, emergence) replaced by their t+1..t+L versions,
             L = `long_window_years` (from a build_prescience run with future_years = L)
Only papers published up to `max_year` (complete long windows) are used. Each score is turned into a percentile
across that sample.

Delayed uptake predicts that papers whose ideas spread late (e.g. LeNet, 1998) rise with the longer window, and that
the gap between eras in the share of notable papers high on selection shrinks. A thin corpus predicts little change.

Outputs (output_dir): scores.parquet, landmarks.csv, by_decade.csv, summary.txt.
Figure (track figures folder): <run>_landmarks.

    uv run python src/shaky_foundations/scripts/selection_window.py configs/shaky_foundations/selection_window.yaml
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

from src.shaky_foundations.figures import figure_path
from src.shaky_foundations.scripts.analyze_factors import add_derived
from src.shaky_foundations.scripts.factor_robustness import pct
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "extra_measures_paths", "tenyear_path", "long_window_years", "factors_dir", "selection_factor",
            "forward_measures", "max_year", "landmarks_config", "notable_pct", "hi"]
INK, MUTED, GRID, BLUE = "#0b0b0b", "#52514e", "#e6e5e1", "#257de0"


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [config["measures_path"], config["tenyear_path"], config["landmarks_config"], *config["extra_measures_paths"]]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")

    fdir = Path(config["factors_dir"])
    load = pl.read_csv(fdir / "loadings.csv")
    cols = load["measure"].to_list()
    rot = load.drop("measure").to_numpy()
    fwd = config["forward_measures"]
    j = int(config["selection_factor"][1:]) - 1   # "F1" -> 0

    raw = add_derived(pl.read_parquet(config["measures_path"]))
    for extra in config["extra_measures_paths"]:
        raw = raw.join(pl.read_parquet(extra).drop("n_pairs"), on="pid", how="left")
    ten = pl.read_parquet(config["tenyear_path"]).select(["pid"] + [pl.col(m).alias(m + "_long") for m in fwd])   # long-window measures
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()).drop_nulls(cols)

    # Published scoring, on the full factor sample (must reproduce the factor run).
    x = pct(df, cols)
    corr = np.corrcoef(x, rowvar=False)
    if not np.allclose(corr, pl.read_csv(fdir / "spearman.csv").drop("measure").to_numpy(), atol=1e-6):
        raise ValueError("FATAL: rebuilt correlation matrix differs from the saved factor run")
    w = np.linalg.solve(corr, rot)[:, j]
    mu, sd = x.mean(0), x.std(0)

    # Same weights and standardisation; forward measures swapped for their long-window versions.
    df = df.with_columns(sel5=pl.Series((x - mu) / sd @ w)).join(ten, on="pid", how="left", maintain_order="left")
    df = df.filter(pl.col("year") <= config["max_year"]).drop_nulls([m + "_long" for m in fwd])
    x_long = pct(df.with_columns([pl.col(m + "_long").alias(m) for m in fwd]), cols)
    df = df.with_columns(sel_long=pl.Series((x_long - mu) / sd @ w))
    rank = lambda c: ((pl.col(c).rank("average") - 0.5) / pl.len())
    df = df.with_columns(sel5_pct=rank("sel5"), sel_long_pct=rank("sel_long"),
                         cite_pct=(pl.col("cites_total_2025").rank("average").over("year") - 0.5)
                         / pl.col("cites_total_2025").count().over("year"),
                         decade=(pl.col("year") // 10) * 10)
    df.select("pid", "title", "year", "sel5_pct", "sel_long_pct", "cite_pct").write_parquet(out / "scores.parquet")

    hi = config["hi"]
    notable = df.filter(pl.col("cite_pct") >= 1 - config["notable_pct"])
    by_dec = (df.group_by("decade").agg(n=pl.len(), rho=pl.corr("sel5", "sel_long", method="spearman"))
              .join(notable.group_by("decade").agg(n_notable=pl.len(), notable_high5=(pl.col("sel5_pct") >= hi).mean(),
                                                   notable_high_long=(pl.col("sel_long_pct") >= hi).mean()), on="decade")
              .sort("decade"))
    by_dec.write_csv(out / "by_decade.csv")

    lms = load_config(config["landmarks_config"])["landmarks"]
    lm = pl.DataFrame({"t": [l["title"].lower().strip() for l in lms], "label": [l["label"] for l in lms]})
    land = (df.with_columns(t=pl.col("title").str.to_lowercase().str.strip_chars()).join(lm, on="t")
            .sort("cites_total_2025", descending=True).unique("label", keep="first")
            .select("label", "year", "sel5_pct", "sel_long_pct").sort("year"))
    land.write_csv(out / "landmarks.csv")

    # Figure: landmarks, 5-year (hollow) -> long window (filled).
    fig, ax = plt.subplots(figsize=(4.6, 0.24 * land.height + 0.9), facecolor="white")
    for i, r in enumerate(land.iter_rows(named=True)):
        ax.annotate("", xy=(r["sel_long_pct"], i), xytext=(r["sel5_pct"], i),
                    arrowprops={"arrowstyle": "-|>", "color": MUTED, "lw": 0.8, "shrinkA": 3, "shrinkB": 3})
        ax.scatter(r["sel5_pct"], i, s=24, color="white", edgecolor=BLUE, linewidth=1.2, zorder=3,
                   label="5-year window" if i == 0 else None)
        ax.scatter(r["sel_long_pct"], i, s=24, color=BLUE, edgecolor="white", linewidth=0.8, zorder=3,
                   label=f"{config['long_window_years']}-year window" if i == 0 else None)
    ax.set_yticks(range(land.height), [f"{l} ({y})" for l, y in zip(land["label"], land["year"])], fontsize=7)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.02)
    ax.set_xlabel(f"Selection percentile (papers published {df['year'].min()}–{config['max_year']})", fontsize=7.5, color=INK)
    ax.tick_params(labelsize=7, colors=MUTED, length=0)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]:
        ax.spines[s].set_color(GRID)
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(fontsize=6.5, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    fig.tight_layout()
    b = figure_path(out, "landmarks")
    for ext, dpi in [("pdf", None), ("png", 300)]:
        fig.savefig(b.with_suffix(f".{ext}"), dpi=dpi, facecolor="white")
    plt.close(fig)

    with pl.Config(tbl_rows=40, float_precision=2):
        summ = (f"papers {df['year'].min()}-{config['max_year']} with long-window measures: {df.height:,}\n"
                f"long window: {config['long_window_years']} years\nSpearman(sel5, sel_long) overall: {df.select(pl.corr('sel5', 'sel_long', method='spearman')).item():.3f}\n\n"
                f"{by_dec}\n\n{land}\n")
    (out / "summary.txt").write_text(summ)
    print(summ + f"done -> {out}")


if __name__ == "__main__":
    main()
