"""Paper and team correlates of award winning (Evans house style), from award_correlates.py outputs.

  a  odds ratios from the conditional logit with the Big Four and the correlates together (winners against 20
     papers from the same field and year): per 10 percentile points for the dimensions and continuous correlates,
     yes against no for top institution and open access; 95% intervals, log scale.
  b  how often the winner has the highest predicted score among its 21 papers, for the Big Four alone, the
     correlates alone and both; dashed line = chance.
  c  by discipline: winners' median percentile on team size, off-field references and age of cited work (within field
     and year; 95% bootstrap intervals), and how many times more often they have an author at a top-100 institution
     than papers of the same field-years.

    uv run python src/shaky_foundations/scripts/evans_fig_correlates.py configs/shaky_foundations/evans_fig_correlates.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

import matplotlib.pyplot as plt

from src.shaky_foundations.evans_style import (DIM_COLORS, DIM_ORDER, FIELD_LABELS, GREY_LINE, INK, MM, evans_style,
                                               panel_letter, save_camera_ready)
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "correlates_dir", "forest", "disciplines", "min_n"]
LABELS = {"authors_count": "Team size", "n_institutions": "Institutions", "n_countries": "Countries",
          "career_age_first": "Career age", "ref_age_median": "Age of cited work",
          "ref_offfield_share": "Off-field references", "top_inst": "Top institution", "is_oa": "Open access",
          "funded": "Grant"}
TITLES = {"authors_count": "Team\nsize", "ref_offfield_share": "Off-field\nreferences",
          "ref_age_median": "Age of\ncited work", "top_inst": "Top\ninstitution"}
MODEL_LABELS = {"big_four": "Big Four", "correlates": "Correlates", "big_four_plus_correlates": "Both"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    cfg = load_config(args.config)
    missing = [k for k in REQUIRED if k not in cfg]
    if missing:
        raise ValueError(f"FATAL: config missing {missing}")
    src = Path(cfg["correlates_dir"])
    out = Path(cfg["output_dir"])
    init_directory(out, overwrite=args.overwrite)
    shutil.copy(args.config, out / "config.yaml")

    co = pl.read_csv(src / "clogit.csv").filter(pl.col("model") == "big_four_plus_correlates")
    fit = pl.read_csv(src / "fit.csv")
    by = pl.read_csv(src / "by_discipline.csv")
    n = by.filter(pl.col("correlate") == "Impact").select("field", "n").filter(pl.col("n") >= cfg["min_n"]) \
        .sort("n", descending=True)
    fields = n["field"].to_list()

    evans_style(cfg.get("font", "Gill Sans"))
    fig = plt.figure(figsize=(183 * MM, cfg.get("height_mm", 95) * MM))

    # a: odds ratios
    rows = DIM_ORDER + cfg["forest"]
    ax = fig.add_axes([0.19, 0.45, 0.23, 0.47])
    y = np.arange(len(rows))[::-1]
    ax.axvline(1, color=GREY_LINE, lw=0.8, zorder=1)
    for yi, p in zip(y, rows):
        r = co.filter(pl.col("predictor") == p).row(0, named=True)
        c = DIM_COLORS.get(p, INK)
        ax.hlines(yi, r["ci_lo"], r["ci_hi"], color=c, lw=1.0, alpha=0.5, zorder=2)
        ax.scatter(r["odds_ratio"], yi, s=14, color=c, lw=0, zorder=3)
    ax.set_xscale("log")
    ax.set_xlim(0.5, 5)
    ax.set_xticks([0.5, 1, 2, 4])
    ax.set_xticklabels(["½", "1", "2", "4"])
    ax.minorticks_off()
    ax.set_yticks(y)
    ax.set_yticklabels([p if p in DIM_COLORS else LABELS[p] for p in rows])
    for lab, p in zip(ax.get_yticklabels(), rows):
        lab.set_color(DIM_COLORS.get(p, INK))
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlabel("Odds ratio for winning", labelpad=3)

    # b: winner ranked first
    ax = fig.add_axes([0.19, 0.13, 0.23, 0.15])
    order = ["big_four", "correlates", "big_four_plus_correlates"]
    f = fit.with_columns(pl.col("model").replace_strict({m: i for i, m in enumerate(order)}).alias("o")).sort("o")
    yb = np.arange(len(order))[::-1]
    ax.barh(yb, f["winner_top_share"], height=0.55, color=INK, lw=0)
    for yi, v in zip(yb, f["winner_top_share"]):
        ax.text(v + 1, yi, f"{v:.0f}%", va="center", fontsize=6.5)
    ax.axvline(float(f["chance"].mean()), color=GREY_LINE, lw=0.8, ls="--")
    ax.set_yticks(yb)
    ax.set_yticklabels([MODEL_LABELS[m] for m in order])
    ax.set_xlim(0, 45)
    ax.set_xticks([0, 20, 40])
    ax.set_ylim(-0.6, len(order) - 0.4)
    ax.set_xlabel("Winner ranked first (%)", labelpad=3)

    # c: by discipline
    cols = cfg["disciplines"]
    left, right, bottom, top = 0.59, 0.955, 0.13, 0.88
    gap = 0.05
    w = (right - left - gap * (len(cols) - 1)) / len(cols)
    yd = np.arange(len(fields))[::-1]
    short = {"computer_science": "Computer sci."}
    labels = [f"{short.get(fd, FIELD_LABELS.get(fd, fd))} ({k})" for fd, k in zip(n["field"], n["n"])]
    axes = []
    for i, c in enumerate(cols):
        ax = fig.add_axes([left + i * (w + gap), bottom, w, top - bottom])
        axes.append(ax)
        t = by.filter(pl.col("correlate") == c)
        v = [t.filter(pl.col("field") == fd).row(0, named=True) for fd in fields]
        ratio = v[0]["kind"] == "share_ratio"
        ax.axvline(1 if ratio else 50, color=GREY_LINE, lw=0.8, zorder=1)
        ax.hlines(yd, [r["ci_lo"] for r in v], [r["ci_hi"] for r in v], color=INK, lw=1.0, alpha=0.4, zorder=2)
        ax.scatter([r["value"] for r in v], yd, s=14, color=INK, lw=0, zorder=3, clip_on=False)
        if ratio:
            ax.set_xscale("log")
            ax.set_xlim(0.5, 4)
            ax.set_xticks([0.5, 1, 2, 4])
            ax.set_xticklabels(["½", "1", "2", "4"])
            ax.minorticks_off()
            ax.set_xlabel("× expected", labelpad=3)
        else:
            ax.set_xlim(0, 100)
            ax.set_xticks([0, 50, 100])
        ax.set_title(TITLES[c], pad=4, fontsize=7.2)
        ax.set_ylim(-0.6, len(fields) - 0.4)
        ax.set_yticks(yd)
        ax.set_yticklabels(labels if i == 0 else [])
        if i:
            ax.tick_params(axis="y", length=0)
            ax.spines["left"].set_visible(ratio)
    axes[1].set_xlabel("Median percentile", labelpad=3)
    axes[1].xaxis.set_label_coords(1.0 + gap / w / 2, -0.09)

    panel_letter(fig, 0.01, 0.99, "a")
    panel_letter(fig, 0.01, 0.34, "b")
    panel_letter(fig, 0.45, 0.99, "c")
    save_camera_ready(fig, out, "correlates", font_scale=cfg.get("font_scale", 1.0), paper_figure=cfg.get("paper_figure"))
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
