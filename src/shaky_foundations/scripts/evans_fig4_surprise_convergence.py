"""Paper Figure 4 (Evans house style): award-winning papers on surprise and convergence.

  a  surprise against convergence percentile (within field and year). Grey: density of all papers in the fields the
     award papers come from (`background_per_field` random papers per field, scored exactly as award_profile scores
     the award papers: within-field-year percentile ranks, regression scores on the pooled loadings with the field's
     own correlation matrix, then percentile of the score within field and year). Points: award papers by prize;
     a few labelled.
  b  histograms (deciles) of all award papers' convergence and surprise percentiles; the average paper is 10% per
     decile by construction. thirds.csv keeps the per-prize top/bottom-third shares with Wilson CIs.

    uv run python src/shaky_foundations/scripts/evans_fig4_surprise_convergence.py \
        configs/shaky_foundations/evans_fig4_surprise_convergence.yaml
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

from src.shaky_foundations.evans_style import (DIM_COLORS, DIM_ORDER, GREY_LINE, GREY_TEXT, INK, MM, evans_style,
                                               panel_letter, save_camera_ready)
from src.shaky_foundations.scripts.award_profile import COLS, rank_within
from src.shaky_foundations import metrics14 as m14
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "fields_path", "loadings_path", "award_papers_path", "years", "sets",
            "background_per_field", "seed", "labels"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for k in ["measures_path", "fields_path", "loadings_path", "award_papers_path", "metrics_path"]:
        if k not in config:
            continue
        if not Path(config[k]).exists():
            raise FileNotFoundError(f"FATAL: {config[k]} missing")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def background(config: dict, fields: list[str]) -> pl.DataFrame:
    if "metrics_path" in config:   # 14-metric, five-dimension model; reference-list method factor dropped
        mets, all_dims, L = m14.read_loadings(config["loadings_path"])
        parts = []
        for f in fields:
            d = m14.load_field(config["metrics_path"], f, config["years"], mets)
            sc = m14.score(d, mets, all_dims, L).select("yr", *DIM_ORDER)
            parts.append(sc.sample(min(sc.height, config["background_per_field"]), seed=config["seed"])
                         .with_columns(pl.lit(f).alias("field")))
            print(f"  {f}: {d.height:,} papers scored", flush=True)
        return pl.concat(parts)
    load = pl.read_csv(config["loadings_path"])
    rot = load.select(DIM_ORDER).to_numpy()
    y0, y1 = config["years"]
    meas = (pl.scan_parquet(config["measures_path"])
            .select("wid", "cd5", "fang_f", "fang_g", "l_surprise", "l_emergence", "novel_pair_frac",
                    log_citers5=(pl.col("cites5").fill_null(0) + 1).log(), log_refs=(pl.col("nrefs") + 1).log()))
    parts = []
    for f in fields:
        d = (pl.scan_parquet(config["fields_path"]).filter((pl.col("field") == f) & pl.col("yr").is_between(y0, y1))
             .select("wid", "yr", "size_H0", "size_H1").join(meas, on="wid", how="inner").drop_nulls(COLS).collect())
        r = rank_within(d, COLS, ["yr"])
        x = r.select(COLS).to_numpy()
        s = ((x - x.mean(0)) / x.std(0)) @ np.linalg.solve(np.corrcoef(x, rowvar=False), rot)
        sc = pl.DataFrame({"yr": r["yr"], **{k: s[:, j] for j, k in enumerate(DIM_ORDER)}}) \
            .with_columns([((pl.col(k).rank("average").over("yr") - 0.5) / pl.len().over("yr")).alias(k)
                           for k in DIM_ORDER])
        parts.append(sc.sample(min(sc.height, config["background_per_field"]), seed=config["seed"])
                     .with_columns(pl.lit(f).alias("field")))
        print(f"  {f}: {d.height:,} papers scored", flush=True)
    return pl.concat(parts)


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
    sets = config["sets"]

    a = (pl.read_parquet(config["award_papers_path"]).drop_nulls(["Disruption", "field"])
         .with_columns(pl.concat_str(["set", "award_type"], separator="/").alias("key"))
         .filter(pl.col("key").is_in([s["key"] for s in sets])))
    # background fields: those of the plotted sets, or every field with an award paper (config background_all_award_fields)
    src = pl.read_parquet(config["award_papers_path"]).drop_nulls(["Disruption", "field"]) if config.get("background_all_award_fields") else a
    bg = background(config, sorted(src["field"].unique().to_list()))
    bg.write_parquet(out / "background.parquet")

    rows = []
    for s in sets:
        g = a.filter(pl.col("key") == s["key"])
        n = len(g)
        for d in ["Convergence", "Surprise"]:
            for side, cond in [("top", pl.col(d) > 2 / 3), ("bottom", pl.col(d) < 1 / 3)]:
                k = g.filter(cond).height
                lo, hi = wilson(k, n)
                rows.append({"key": s["key"], "dim": d, "side": side, "n": n, "share": k / n, "lo": lo, "hi": hi})
    shares = pl.DataFrame(rows)
    shares.write_csv(out / "thirds.csv")
    print(shares.with_columns(pl.col("share", "lo", "hi").round(3)))

    evans_style(config.get("font", "Gill Sans"))
    fig = plt.figure(figsize=(183 * MM, 92 * MM))
    # a: scatter over background density
    panel_letter(fig, 0.005, 0.99, "a")
    ax = fig.add_axes([0.075, 0.13, 0.4, 0.76])
    hb = ax.hexbin(bg["Convergence"] * 100, bg["Surprise"] * 100, gridsize=30, extent=(0, 100, 0, 100),
                   cmap="Greys", lw=0, mincnt=1)
    cnt = hb.get_array()
    hb.set_clim(0, np.percentile(cnt, 99) * 2.2)  # keep the background light: darkest hexes at ~45% grey
    for s in sets[::-1]:
        g = a.filter(pl.col("key") == s["key"])
        ax.scatter(g["Convergence"] * 100, g["Surprise"] * 100, s=s.get("size", 6), color=s["color"], alpha=0.85,
                   lw=0.3, ec="white", zorder=3)
    for lab in config["labels"]:
        r = a.filter(pl.col("title") == lab["title"])
        if r.is_empty():
            raise ValueError(f"FATAL: label not found: {lab['title']}")
        x, y = r["Convergence"][0] * 100, r["Surprise"][0] * 100
        dx, dy = lab.get("offset", [4, 4])
        ax.annotate(lab["text"], (x, y), (x + dx, y + dy), fontsize=6, color=INK, zorder=6,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85),
                    arrowprops=dict(arrowstyle="-", color=INK, lw=0.4, shrinkA=0, shrinkB=1.5))
        ax.scatter([x], [y], s=14, facecolor="none", ec=INK, lw=0.6, zorder=4)
    for v in [100 / 3, 200 / 3]:
        ax.axvline(v, color=GREY_LINE, lw=0.5, ls=(0, (2, 2)))
        ax.axhline(v, color=GREY_LINE, lw=0.5, ls=(0, (2, 2)))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_xticks([0, 33, 67, 100])
    ax.set_yticks([0, 33, 67, 100])
    ax.set_xlabel("Convergence, percentile", color=DIM_COLORS["Convergence"])
    ax.set_ylabel("Surprise, percentile", color=DIM_COLORS["Surprise"])
    ax.legend([Line2D([], [], marker="o", lw=0, color=s["color"], ms=3.5, mec="white", mew=0.3) for s in sets],
              [s["label"] for s in sets], loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, fontsize=6,
              handletextpad=0.2, columnspacing=1.0, borderaxespad=0.3)
    # b: histograms of all award papers vs the average paper (10% per decile by construction)
    panel_letter(fig, 0.52, 0.99, "b")
    edges = np.linspace(0, 1, 11)
    for i, d in enumerate(["Convergence", "Surprise"]):
        axb = fig.add_axes([0.6, 0.6 - i * 0.47, 0.385, 0.3])
        h = np.histogram(a[d].to_numpy(), bins=edges)[0] / len(a) * 100
        axb.bar(edges[:-1] * 100 + 5, h, width=9, color=DIM_COLORS[d], lw=0)
        axb.axhline(10, color=GREY_LINE, lw=1.0)
        axb.set_xlim(0, 100)
        axb.set_xticks([0, 25, 50, 75, 100])
        axb.set_ylim(0, max(20, h.max() * 1.15))
        axb.set_ylabel("% of award papers")
        axb.set_xlabel(f"{d}, percentile", color=DIM_COLORS[d])
        axb.text(50, 10.6, "average paper", color=GREY_TEXT, fontsize=6, ha="center", va="bottom")
    fig.text(0.985, 0.012, f"b: all {len(a)} award papers pooled; grey line, 10% per decile for the average paper.",
             ha="right", fontsize=6, color=GREY_TEXT)
    save_camera_ready(fig, out, "surprise_convergence")
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
