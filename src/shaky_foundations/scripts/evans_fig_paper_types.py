"""Paper-type figure (Evans house style), after Fang & Evans (Fig. 2d and Extended Data Fig. 2): which kinds of paper,
judged by title keywords, score high on disruption and on impact.

  a  for each of Fang & Evans's twelve title keywords, how much more often it appears in papers above the median than
     below it, on disruption (x) and on impact (y); log scales, 1 = no difference.
  b  share of titles containing a keyword in each tenth of disruption (blue) and of impact (red), for a few keywords,
     with 95% intervals (binomial; the samples are large, so most are thinner than the line).

Scores are the 14-metric model's dimension percentiles within field and year (metrics14.score); keyword flags come
from build_oa_fields_categories (lower-cased title contains the word). Rows are (paper, field) pairs pooled over the
19 fields, as in the site's paper-type table.

    uv run python src/shaky_foundations/scripts/evans_fig_paper_types.py configs/shaky_foundations/evans_fig_paper_types.yaml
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

from src.shaky_foundations import metrics14 as m14
from src.shaky_foundations.evans_style import (DIM_COLORS, GREY_LINE, GREY_TEXT, INK, MM, evans_style, panel_letter,
                                               save_camera_ready)
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "metrics_path", "loadings_path", "categories_path", "fields", "years", "curve_keywords",
            "label_offsets"]
DIMS = ["Disruption", "Impact"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for k in ["metrics_path", "loadings_path", "categories_path"]:
        if not Path(config[k]).exists():
            raise FileNotFoundError(f"FATAL: {config[k]} missing")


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

    mets, dims, L = m14.read_loadings(config["loadings_path"])
    cats = pl.read_parquet(config["categories_path"]).drop("oa_type")
    kws = [c for c in cats.columns if c.startswith("kw_")]
    parts = []
    for f in config["fields"]:
        d = m14.load_field(config["metrics_path"], f, config["years"], mets)
        sc = (m14.score(d, mets, dims, L).select("wid", *DIMS).join(cats, on="wid", how="left")
              .with_columns(pl.col(kws).fill_null(False)))
        for dim in DIMS:
            parts.append(sc.with_columns(dec=(pl.col(dim) * 10).floor().clip(0, 9).cast(pl.Int8))
                         .group_by("dec").agg(n=pl.len(), **{k[3:]: pl.col(k).sum() for k in kws})
                         .with_columns(pl.lit(dim).alias("dim")))
        print(f"  {f}: {sc.height:,}", flush=True)
    names = [k[3:] for k in kws]
    dec = pl.concat(parts).group_by("dim", "dec").agg(pl.col("n", *names).sum()).sort("dim", "dec")
    dec.write_csv(out / "decile_counts.csv")

    rows = []
    for kw in names:
        r = {"keyword": kw}
        for dim in DIMS:
            x = dec.filter(pl.col("dim") == dim)
            hi, lo = x.filter(pl.col("dec") >= 5), x.filter(pl.col("dec") < 5)
            p_hi, p_lo = hi[kw].sum() / hi["n"].sum(), lo[kw].sum() / lo["n"].sum()
            r[f"{dim}_ratio"] = p_hi / p_lo
            r["papers"] = int(x[kw].sum())
        rows.append(r)
    ratios = pl.DataFrame(rows).sort("Disruption_ratio", descending=True)
    ratios.write_csv(out / "ratios.csv")
    print(ratios.with_columns(pl.col(pl.Float64).round(2)))

    evans_style(config.get("font", "Gill Sans"))
    fig = plt.figure(figsize=(183 * MM, 92 * MM))
    # a: upper-half / lower-half ratio on disruption (x) and impact (y)
    panel_letter(fig, 0.005, 0.985, "a")
    ax = fig.add_axes([0.075, 0.13, 0.36, 0.76])
    ax.axvline(1, color=GREY_LINE, lw=0.8)
    ax.axhline(1, color=GREY_LINE, lw=0.8)
    hl = set(config["curve_keywords"])
    for r in ratios.iter_rows(named=True):
        x, y = r["Disruption_ratio"], r["Impact_ratio"]
        ax.scatter([x], [y], s=16, color=INK if r["keyword"] in hl else GREY_TEXT, zorder=3, lw=0)
        dx, dy = config["label_offsets"].get(r["keyword"], [4, 3])
        ax.annotate(r["keyword"], (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=6.5,
                    color=INK if r["keyword"] in hl else GREY_TEXT, va="center")
    ax.set_xscale("log")
    ax.set_yscale("log")
    lim = (0.4, 2.5)
    ax.set_xlim(*lim)
    ax.set_ylim(*lim)
    ticks = [0.5, 1, 2]
    ax.set_xticks(ticks, ["½", "1", "2"])
    ax.set_yticks(ticks, ["½", "1", "2"])
    ax.minorticks_off()
    ax.set_xlabel("More common in high-disruption papers (×)", color=DIM_COLORS["Disruption"])
    ax.set_ylabel("More common in high-impact papers (×)", color=DIM_COLORS["Impact"])
    ax.set_title("Title keywords, above vs below the median", pad=6)
    # b: decile curves for a few keywords
    panel_letter(fig, 0.5, 0.985, "b")
    kws_b = config["curve_keywords"]
    ncol = 3
    nrow = int(np.ceil(len(kws_b) / ncol))
    w, h = 0.12, 0.3
    for i, kw in enumerate(kws_b):
        axb = fig.add_axes([0.545 + (i % ncol) * (w + 0.03), 0.6 - (i // ncol) * (h + 0.13), w, h])
        top = 0
        for dim in DIMS:
            x = dec.filter(pl.col("dim") == dim)
            n, k = x["n"].to_numpy(), x[kw].to_numpy()
            p = k / n
            se = np.sqrt(p * (1 - p) / n)
            xs = np.arange(10) * 10 + 5
            axb.fill_between(xs, (p - 1.96 * se) * 100, (p + 1.96 * se) * 100, color=DIM_COLORS[dim], alpha=0.2,
                             lw=0)
            axb.plot(xs, p * 100, color=DIM_COLORS[dim], lw=1.3)
            top = max(top, (p + 1.96 * se).max() * 100)
        axb.set_xlim(0, 100)
        axb.set_ylim(0, top * 1.15)
        axb.set_xticks([0, 50, 100])
        axb.set_title(f"“{kw}”", pad=3, fontsize=7.5)
        axb.tick_params(labelsize=6)
        if i % ncol == 0:
            axb.set_ylabel("% of titles", fontsize=6.5)
        if i // ncol == nrow - 1:
            axb.set_xlabel("Percentile", fontsize=6.5)
    fig.legend([Line2D([], [], color=DIM_COLORS[d], lw=1.3) for d in DIMS], DIMS, loc="upper right",
               bbox_to_anchor=(0.99, 1.0), ncol=2, fontsize=6.5, handlelength=1.4)
    fig.text(0.985, 0.005, "Pooled over 19 fields; percentiles within field and year. Keywords after Fang & Evans.",
             ha="right", fontsize=5.8, color=GREY_TEXT)
    save_camera_ready(fig, out, "paper_types")
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
