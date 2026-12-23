"""Award winners by discipline (Evans house style).

One row per discipline (the OpenAlex field each award paper is scored in), pooling every prize; winners only
(runners-up left out), each paper counted once per discipline. Disciplines with fewer than `min_n` winners are left out.

  a  median percentile of winners on disruption, surprise, impact and convergence (within field and year; 50 = typical),
     with 95% bootstrap intervals.
  b  how many times more often winners close a gap than all papers of the same field and year (log scale), 95%
     bootstrap interval.
  c  share of winners with an opener-like profile (top third on surprise, bottom third on convergence; gold) and a
     closer-like profile (top third on both; green); dashed line = 1/9, the share expected by chance.

    uv run python src/shaky_foundations/scripts/evans_fig_disciplines.py configs/shaky_foundations/evans_fig_disciplines.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

import matplotlib.pyplot as plt

from src.shaky_foundations.evans_style import (DIM_COLORS, DIM_ORDER, FIELD_LABELS, GOLD, GREEN, GREY_LINE, GREY_TEXT,
                                               INK, MM, evans_style, panel_letter, save_camera_ready)
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "award_papers_path", "metrics_path", "years", "min_n", "n_boot", "seed"]
METRICS = ["novel_pair_frac", "l_surprise", "l_emergence", "cd5", "fang_g", "log_refs", "fang_f", "log_citers5",
           "size_H0", "size_H1", "context_surprise", "uzzi_novelty", "expert_coverage", "delayed_recognition"]


def boot_ci(v: np.ndarray, f, n_boot: int, rng) -> tuple[float, float]:
    idx = rng.integers(0, len(v), (n_boot, len(v)))
    return tuple(np.percentile(f(v[idx]), [2.5, 97.5]).tolist())


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    cfg = load_config(args.config)
    missing = [k for k in REQUIRED if k not in cfg]
    if missing:
        raise ValueError(f"FATAL: config missing {missing}")
    out = Path(cfg["output_dir"])
    init_directory(out, overwrite=args.overwrite)
    shutil.copy(args.config, out / "config.yaml")
    rng = np.random.default_rng(cfg["seed"])
    y0, y1 = cfg["years"]

    a = (pl.read_parquet(cfg["award_papers_path"]).drop_nulls(["wid", "Disruption"])
         .filter(~pl.col("award_type").str.contains("runnerup")).unique(["field", "wid"]))
    base = (pl.scan_parquet(cfg["metrics_path"]).filter(pl.col("yr").is_between(y0, y1)).drop_nulls(METRICS)
            .group_by("field", "yr").agg(pl.col("gap").cast(pl.Float64).mean().alias("gap_base")).collect())
    a = a.join(base, on=["field", "yr"], how="left")
    counts = a.group_by("field").len().filter(pl.col("len") >= cfg["min_n"]).sort("len", descending=True)
    fields = counts["field"].to_list()

    rows = []
    for f in fields:
        g = a.filter(pl.col("field") == f)
        n = len(g)
        r = {"field": f, "n": n}
        for d in DIM_ORDER:
            v = g[d].to_numpy() * 100
            r[d] = float(np.median(v))
            r[f"{d}_lo"], r[f"{d}_hi"] = boot_ci(v, lambda x: np.median(x, axis=1), cfg["n_boot"], rng)
        gap, gb = g["gap"].cast(pl.Float64).to_numpy(), g["gap_base"].to_numpy()
        r["gap_ratio"] = gap.mean() / gb.mean()
        idx = rng.integers(0, n, (cfg["n_boot"], n))
        rat = gap[idx].mean(1) / gb[idx].mean(1)
        r["gap_ratio_lo"], r["gap_ratio_hi"] = np.percentile(rat, [2.5, 97.5]).tolist()
        s, c = g["Surprise"].to_numpy(), g["Convergence"].to_numpy()
        for k, m in [("opener", (s > 2 / 3) & (c < 1 / 3)), ("closer", (s > 2 / 3) & (c > 2 / 3))]:
            r[k] = 100 * m.mean()
            lo, hi = wilson(int(m.sum()), n)
            r[f"{k}_lo"], r[f"{k}_hi"] = 100 * lo, 100 * hi
        rows.append(r)
    t = pl.DataFrame(rows)
    t.write_csv(out / "by_discipline.csv")
    pl.Config.set_tbl_cols(30)
    print(t.select("field", "n", *DIM_ORDER, "gap_ratio", "opener", "closer"))

    # figure
    evans_style(cfg.get("font", "Gill Sans"))
    nf = len(fields)
    fig = plt.figure(figsize=(183 * MM, cfg.get("height_mm", 80) * MM))
    left, right, bottom, top = 0.2, 0.965, 0.17, 0.86
    widths = [1, 1, 1, 1, 1.1, 1.3]
    gaps = [0.03, 0.03, 0.03, 0.05, 0.05]
    tot = right - left - sum(gaps)
    xs, x = [], left
    for i, w in enumerate(widths):
        xs.append((x, tot * w / sum(widths)))
        x += tot * w / sum(widths) + (gaps[i] if i < len(gaps) else 0)
    axes = [fig.add_axes([x0, bottom, w, top - bottom]) for x0, w in xs]
    y = np.arange(nf)[::-1]
    short = {"computer_science": "Computer sci."}
    labels = [f"{short.get(f, FIELD_LABELS.get(f, f))} ({n})" for f, n in zip(t["field"], t["n"])]

    for i, d in enumerate(DIM_ORDER):
        ax = axes[i]
        ax.axvline(50, color=GREY_LINE, lw=0.8, zorder=1)
        ax.hlines(y, t[f"{d}_lo"], t[f"{d}_hi"], color=DIM_COLORS[d], lw=1.0, alpha=0.5, zorder=2)
        ax.scatter(t[d], y, s=14, color=DIM_COLORS[d], zorder=3, lw=0, clip_on=False)
        ax.set_xlim(0, 100)
        ax.set_xticks([0, 50, 100])
        ax.set_xticklabels(["0", "50", "100"])
        ax.set_title(d, pad=4)
    axes[1].set_xlabel("Median percentile", labelpad=3)
    axes[1].xaxis.set_label_coords(1.0 + gaps[1] / xs[1][1] / 2, -0.09)

    ax = axes[4]
    ax.axvline(1, color=GREY_LINE, lw=0.8, zorder=1)
    ax.hlines(y, t["gap_ratio_lo"], t["gap_ratio_hi"], color=GREEN, lw=1.0, alpha=0.5, zorder=2)
    ax.scatter(t["gap_ratio"], y, s=14, color=GREEN, zorder=3, lw=0)
    ax.set_xlim(0.25, 8)
    ax.set_xscale("log")
    ax.set_xlim(0.25, 8)
    ax.set_xticks([0.25, 1, 4])
    ax.set_xticklabels(["¼", "1", "4"])
    ax.minorticks_off()
    ax.set_title("Gap closing", pad=4)
    ax.set_xlabel("× all papers", labelpad=3)

    ax = axes[5]
    ax.axvline(100 / 9, color=GREY_LINE, lw=0.8, ls="--", zorder=1)
    for k, c, dy in [("opener", GOLD, 0.15), ("closer", GREEN, -0.15)]:
        ax.hlines(y + dy, t[f"{k}_lo"], t[f"{k}_hi"], color=c, lw=1.0, alpha=0.5, zorder=2)
        ax.scatter(t[k], y + dy, s=14, color=c, zorder=3, lw=0)
    ax.set_xlim(0, 60)
    ax.set_xticks([0, 20, 40, 60])
    ax.set_title("Profile", pad=4)
    ax.set_xlabel("% of winners", labelpad=3)
    ax.text(60, nf + 0.35, "opener-like", color=GOLD, ha="right", va="center", fontsize=6)
    ax.text(60, nf - 0.15, "closer-like", color=GREEN, ha="right", va="center", fontsize=6)

    for i, ax in enumerate(axes):
        ax.set_ylim(-0.6, nf + 0.6)
        ax.set_yticks(y)
        ax.set_yticklabels(labels if i == 0 else [])
        if i:
            ax.tick_params(axis="y", length=0)
            ax.spines["left"].set_visible(i in (4, 5))
    for letter, i in [("a", 0), ("b", 4), ("c", 5)]:
        panel_letter(fig, xs[i][0] - (0.13 if i == 0 else 0.03), 0.99, letter)
    save_camera_ready(fig, out, "disciplines", font_scale=cfg.get("font_scale", 1.0), paper_figure=cfg.get("paper_figure"))
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
