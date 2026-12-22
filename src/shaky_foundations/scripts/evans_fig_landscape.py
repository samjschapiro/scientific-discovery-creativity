"""Landscape figure (Evans house style): where award-winning, gap-opening and gap-closing papers sit on the
surprise x convergence plane, as 2-D density maps.

Each panel shows, over the plane of convergence (x) and surprise (y) percentiles within field and year, how much more
or less common the group is than the reference papers at that spot: smoothed group density / smoothed reference density,
on a log2 scale (red: over-represented, blue: under-represented, white: as common as the reference).

  a  award-winning papers (all prizes) against random papers from the same fields (evans_fig4 background)
  b  gap openers (Kedrick et al.) against all Kedrick-labelled papers (evans_fig5 papers)
Gap closers (size_H0 > 0) are not given a panel: closing a gap is part of the convergence score, so they fill the
high-convergence band by construction. A dashed line on both panels marks where that band starts (the 0.5th
percentile of closers' convergence); summary.csv still reports their shares.

Densities are 2-D histograms on a `bins` x `bins` grid, smoothed with a Gaussian of `sigma` bins (reflected at the
edges); cells where the smoothed reference count is tiny are left blank. Inputs are the saved outputs of
evans_fig4_surprise_convergence and evans_fig5_open_close, so the dimension scores are exactly the ones in those figures.

    uv run python src/shaky_foundations/scripts/evans_fig_landscape.py configs/shaky_foundations/evans_fig_landscape.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

from src.shaky_foundations.evans_style import (BLUE, DIM_COLORS, GREY_TEXT, INK, MM, RED, evans_style, panel_letter,
                                               save_camera_ready)
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "award_papers_path", "award_background_path", "openclose_papers_path", "award_sets",
            "bins", "sigma", "log2_limit", "seed"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for k in ["award_papers_path", "award_background_path", "openclose_papers_path"]:
        if not Path(config[k]).exists():
            raise FileNotFoundError(f"FATAL: {config[k]} missing")


def density(c: np.ndarray, s: np.ndarray, bins: int, sigma: float) -> np.ndarray:
    """Smoothed 2-D histogram, rows = surprise, cols = convergence, normalised to sum 1."""
    h, _, _ = np.histogram2d(s, c, bins=bins, range=[[0, 1], [0, 1]])
    h = gaussian_filter(h, sigma, mode="reflect")
    return h / h.sum()


def enrichment(group: pl.DataFrame, ref: pl.DataFrame, bins: int, sigma: float, lim: float) -> np.ndarray:
    g = density(group["Convergence"].to_numpy(), group["Surprise"].to_numpy(), bins, sigma)
    r = density(ref["Convergence"].to_numpy(), ref["Surprise"].to_numpy(), bins, sigma)
    with np.errstate(divide="ignore"):
        out = np.log2(g / r)
    out = np.clip(out, -lim, lim)          # cells with no group papers show as the colour scale's floor
    out[r < 0.05 / bins ** 2] = np.nan   # too few reference papers to say anything
    return out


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
    bins, lim = config["bins"], config["log2_limit"]

    aw = (pl.read_parquet(config["award_papers_path"]).drop_nulls(["Surprise", "Convergence", "field"])
          .with_columns(pl.concat_str(["set", "award_type"], separator="/").alias("key"))
          .filter(pl.col("key").is_in(config["award_sets"])).unique("wid"))
    bg = pl.read_parquet(config["award_background_path"])
    oc = pl.read_parquet(config["openclose_papers_path"], columns=["group", "Surprise", "Convergence"])
    opens = oc.filter(pl.col("group") == "opens")
    closes = oc.filter(pl.col("group") == "closes")
    panels = [
        ("a", "Award-winning papers", aw, bg, config["sigma"]["awards"]),
        ("b", "Papers that open a gap", opens, oc, config["sigma"]["groups"]),
    ]
    c_min = float(closes["Convergence"].quantile(0.005)) * 100   # gap closers lie to the right of this line

    rows = []
    for letter, title, g, ref, sig in panels + [("-", "Papers that close a gap", closes, oc, None)]:
        rows.append({"panel": letter, "group": title, "n": g.height, "n_ref": ref.height,
                     "median_surprise": float(g["Surprise"].median()),
                     "median_convergence": float(g["Convergence"].median()),
                     "share_top_third_surprise": float((g["Surprise"] > 2 / 3).mean()),
                     "share_top_third_convergence": float((g["Convergence"] > 2 / 3).mean()),
                     "share_high_s_low_c": float(((g["Surprise"] > 2 / 3) & (g["Convergence"] < 1 / 3)).mean()),
                     "share_high_s_high_c": float(((g["Surprise"] > 2 / 3) & (g["Convergence"] > 2 / 3)).mean())})
    summ = pl.DataFrame(rows)
    summ.with_columns(pl.lit(c_min / 100).alias("closer_band_start")).write_csv(out / "summary.csv")
    print(summ.with_columns(pl.col(pl.Float64).round(3)))

    evans_style(config.get("font", "Gill Sans"))
    cmap = LinearSegmentedColormap.from_list("bwr_evans", [BLUE, "#ffffff", RED])
    cmap.set_bad("#f2f2f2")
    fig = plt.figure(figsize=(183 * MM, 96 * MM))
    w, gap, x0 = 0.355, 0.075, 0.08
    for i, (letter, title, g, ref, sig) in enumerate(panels):
        e = enrichment(g, ref, bins, sig, lim)
        np.save(out / f"enrichment_{letter}.npy", e)
        ax = fig.add_axes([x0 + i * (w + gap), 0.13, w, w * 183 / 96])
        im = ax.imshow(e, origin="lower", extent=(0, 100, 0, 100), cmap=cmap, vmin=-lim, vmax=lim,
                       interpolation="bilinear", aspect="auto")
        ax.contour(np.linspace(0, 100, bins), np.linspace(0, 100, bins), np.nan_to_num(e), levels=[1],
                   colors=[INK], linewidths=0.6)
        ax.axvline(c_min, color=INK, lw=0.8, ls=(0, (3, 2)))
        ax.text(c_min + 2, 3, "Papers that close a gap", rotation=90, ha="left", va="bottom", fontsize=6.3,
                color=INK, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
        panel_letter(fig, x0 + i * (w + gap) - 0.06, 0.9, letter)
        ax.set_title(f"{title} ({g.height:,})", pad=5)
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 100)
        ax.set_xticks([0, 50, 100])
        ax.set_yticks([0, 50, 100])
        ax.set_xlabel("Convergence, percentile", color=DIM_COLORS["Convergence"])
        if i == 0:
            ax.set_ylabel("Surprise, percentile", color=DIM_COLORS["Surprise"])
        else:
            ax.set_yticklabels([])
    cax = fig.add_axes([0.905, 0.3, 0.013, 0.5])
    ticks = np.arange(-lim, lim + 1)
    cb = fig.colorbar(im, cax=cax, ticks=ticks)
    cb.ax.set_yticklabels([f"{2.0 ** t:g}×" if t >= 0 else f"1/{2 ** -t:g}" for t in ticks])
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=6, length=2)
    cb.set_label("How common, relative to\nthe average paper", fontsize=6.5)
    fig.text(0.985, 0.01, "Solid line: twice as common as the average paper. Dashed line: papers that close a gap lie to "
             "its right. a: compared with papers from the same fields; b: compared with all papers Kedrick et al. labelled.", ha="right", fontsize=5.8,
             color=GREY_TEXT)
    save_camera_ready(fig, out, "landscape")
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
