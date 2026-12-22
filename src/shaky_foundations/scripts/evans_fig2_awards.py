"""Paper Figure 2 (Evans house style): award-winning papers on the four dimensions.

  a  signed bars: each prize's median percentile minus 50 on disruption, surprise and impact (bootstrap 95% CI),
     and for convergence the gap-closing share minus the share of all papers in the same fields and years
     (percentage points; Wilson CI on the prize share, base treated as fixed)
  b  odds ratios of winning per standard deviation (gap closing: yes vs no) among the papers each winner competed
     with in the same venue and year (award_pool's fixed-effects logit, venue-clustered 95% CI), log scale
  c  distributions of award papers' percentiles on disruption, surprise and impact (reflected kernel density);
     the grey line at 1 is the average paper (uniform by construction)

Inputs: award_profile's award_papers.parquet, the 19-field fields.parquet (gap base rates), award_pool's model.csv.
Output: data/shaky_foundations/figures/camera_ready/.

    uv run python src/shaky_foundations/scripts/evans_fig2_awards.py configs/shaky_foundations/evans_fig2_awards.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from src.shaky_foundations.evans_style import (DIM_COLORS, GREY_LINE, GREY_TEXT, INK, MM, evans_style, panel_letter,
                                               save_camera_ready)
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "award_papers_path", "fields_path", "model_path", "sets", "n_boot", "seed", "bandwidth"]
DIMS3 = ["Disruption", "Surprise", "Impact"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for k in ["award_papers_path", "fields_path", "model_path"]:
        if not Path(config[k]).exists():
            raise FileNotFoundError(f"FATAL: {config[k]} missing")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def kde01(x: np.ndarray, grid: np.ndarray, bw: float) -> np.ndarray:
    """Gaussian KDE on [0, 1] with reflection at both ends."""
    xs = np.concatenate([x, -x, 2 - x])
    d = np.exp(-0.5 * ((grid[:, None] - xs[None, :]) / bw) ** 2).sum(1) / (len(x) * bw * np.sqrt(2 * np.pi))
    return d


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config)
    validate_config(config)
    out = Path(config["output_dir"])
    init_directory(out, overwrite=args.overwrite)
    shutil.copy(args.config, out / "config.yaml")
    rng = np.random.default_rng(config["seed"])
    sets = config["sets"]

    a = (pl.read_parquet(config["award_papers_path"]).drop_nulls(["Disruption", "field"])
         .with_columns(pl.concat_str(["set", "award_type"], separator="/").alias("key"))
         .filter(pl.col("key").is_in([s["key"] for s in sets])))
    fy = a.select("field", "yr").unique()
    base = (pl.scan_parquet(config["fields_path"]).filter(pl.col("size_H0").is_not_null())
            .join(fy.lazy(), on=["field", "yr"], how="semi")
            .group_by("field", "yr").agg((pl.col("size_H0") > 0).mean().alias("gap_base")).collect())
    a = a.join(base, on=["field", "yr"], how="left")

    rows = []
    for s in sets:
        g = a.filter(pl.col("key") == s["key"])
        n = len(g)
        r = {"key": s["key"], "n": n}
        for d in DIMS3:
            v = g[d].to_numpy() * 100
            boot = np.median(v[rng.integers(0, n, (config["n_boot"], n))], axis=1)
            r[d] = float(np.median(v)) - 50
            r[f"{d}_lo"], r[f"{d}_hi"] = (np.percentile(boot, [2.5, 97.5]) - 50).tolist()
        k, b = int(g["gap"].sum()), float(g["gap_base"].mean())
        lo, hi = wilson(k, n)
        r["Convergence"], r["Convergence_lo"], r["Convergence_hi"] = 100 * (k / n - b), 100 * (lo - b), 100 * (hi - b)
        r["gap_share"], r["gap_base"] = 100 * k / n, 100 * b
        rows.append(r)
    summ = pl.DataFrame(rows)
    summ.write_csv(out / "summary.csv")
    print(summ.select("key", "n", *[pl.col(c).round(1) for c in DIMS3 + ["Convergence", "gap_share", "gap_base"]]))

    model = pl.read_csv(config["model_path"]).filter(pl.col("model") == "main")

    evans_style(config.get("font", "Gill Sans"))
    fig = plt.figure(figsize=(183 * MM, 132 * MM))
    # a: signed bars
    panel_letter(fig, 0.005, 0.995, "a")
    axa = fig.add_axes([0.075, 0.57, 0.5, 0.36])
    groups = ["Disruption", "Surprise", "Impact", "Convergence"]
    wbar = 0.8 / len(sets)
    for j, s in enumerate(sets):
        r = summ.filter(pl.col("key") == s["key"]).to_dicts()[0]
        xs = np.arange(len(groups)) + (j - (len(sets) - 1) / 2) * wbar
        ys = [r[gname] for gname in groups]
        axa.bar(xs, ys, width=wbar * 0.9, color=s["color"], lw=0, label=f'{s["label"]} ({r["n"]})')
        axa.vlines(xs, [r[f"{gname}_lo"] for gname in groups], [r[f"{gname}_hi"] for gname in groups], color=INK,
                   lw=0.5)
    axa.axhline(0, color=INK, lw=0.6)
    axa.axvline(2.5, color=GREY_LINE, lw=0.5, ls=(0, (2, 2)))
    axa.set_xticks(range(len(groups)), ["Disruption", "Surprise", "Impact", "Convergence\n(gap closing)"])
    axa.tick_params(axis="x", length=0)
    for t, gname in zip(axa.get_xticklabels(), groups):
        t.set_color(DIM_COLORS[gname])
    axa.spines["bottom"].set_visible(False)
    axa.set_ylim(-45, 52)
    axa.set_ylabel("Median percentile − 50\n(convergence: percentage points above field)", fontsize=6.8)
    axa.set_title("Award-winning papers against the average paper", pad=6)
    axa.legend(loc="upper left", ncol=2, fontsize=6, handlelength=1.2, columnspacing=1.2, bbox_to_anchor=(0, 1.02))
    # b: within-venue odds ratios
    panel_letter(fig, 0.63, 0.995, "b")
    axb = fig.add_axes([0.72, 0.57, 0.265, 0.36])
    terms = [("z_Disruption", "Disruption"), ("z_Surprise", "Surprise"), ("z_Impact", "Impact"),
             ("gap", "Convergence")]
    pools = config["pool_sets"]
    cap = config.get("or_cap", 10)
    for j, p in enumerate(pools):
        m = model.filter(pl.col("pool") == p["pool"])
        for i, (t, nm) in enumerate(terms):
            r = m.filter(pl.col("term") == t).to_dicts()[0]
            y = i + (j - (len(pools) - 1) / 2) * 0.22
            o, lo, hi = r["odds_ratio"], r["ci_lo"], r["ci_hi"]
            axb.plot([max(lo, 1 / cap), min(hi, cap)], [y, y], color=p["color"], lw=0.9, ls=p.get("ls", "-"))
            axb.plot([min(o, cap)], [y], marker="o", ms=3.2, color=p["color"], mec="white", mew=0.4)
            if hi > cap:
                axb.annotate("", xy=(cap * 1.12, y), xytext=(cap, y),
                             arrowprops=dict(arrowstyle="-|>", color=p["color"], lw=0.8, mutation_scale=5))
            if o > cap:
                axb.text(cap * 0.8, y, f"{o:.0f}", fontsize=5.5, color=p["color"], ha="right", va="center")
    axb.axvline(1, color=GREY_LINE, lw=0.8)
    axb.set_xscale("log")
    axb.set_xlim(0.3, cap * 1.3)
    axb.set_xticks([0.5, 1, 2, 5, 10], ["0.5", "1", "2", "5", "10"])
    axb.minorticks_off()
    axb.set_yticks(range(len(terms)), [nm if nm != "Convergence" else "Convergence\n(closes a gap)"
                                       for _, nm in terms])
    for t, (_, nm) in zip(axb.get_yticklabels(), terms):
        t.set_color(DIM_COLORS[nm])
    axb.tick_params(axis="y", length=0)
    axb.spines["left"].set_visible(False)
    axb.invert_yaxis()
    axb.set_xlabel("Odds of winning, per s.d.", fontsize=7)
    axb.set_title("Within the same venue and year", pad=6)
    axb.legend([Line2D([], [], color=p["color"], lw=0.9, ls=p.get("ls", "-"), marker="o", ms=3, mec="white")
                for p in pools], [p["label"] for p in pools], loc="lower right", fontsize=5.8, handlelength=1.4)
    # c: distributions
    panel_letter(fig, 0.005, 0.44, "c")
    grid = np.linspace(0, 1, 201)
    for i, d in enumerate(DIMS3):
        ax = fig.add_axes([0.075 + i * 0.315, 0.09, 0.27, 0.27])
        for s in sets:
            v = a.filter(pl.col("key") == s["key"])[d].to_numpy()
            ax.plot(grid * 100, kde01(v, grid, config["bandwidth"]), color=s["color"], lw=1.3, ls=s.get("ls", "-"))
        ax.axhline(1, color=GREY_LINE, lw=0.8)
        ax.set_xlim(0, 100)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_ylim(0, None)
        ax.set_title(d, pad=4, color=DIM_COLORS[d])
        ax.set_xlabel("Percentile within field and year", fontsize=7)
        if i == 0:
            ax.set_ylabel("Density")
    fig.text(0.985, 0.012, "Colours as in a. Grey: all papers (uniform by construction).", ha="right", fontsize=6,
             color=GREY_TEXT)
    save_camera_ready(fig, out, "awards")
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
