"""Schematic of the approach (Nature format, 183 mm): metrics -> within-year percentiles -> factor analysis -> four dimensions.

  a  the eleven published metrics, grouped by what they read (concepts at publication, place in the concept map,
     later citations, counts), each group with a small glyph
  b  the paper x metric matrix, ranked within publication year
  c  factor analysis: the real varimax loadings (factors_dir/loadings.csv) as a small heatmap
  d  the four dimensions, a one-line meaning and landmark examples

Drawn in millimetre coordinates on one axes. Output: track figures folder (<run>_approach.{pdf,png}).

    uv run python src/shaky_foundations/scripts/approach_schematic.py configs/shaky_foundations/approach_schematic.yaml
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
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.figures import figure_path
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "factors_dir", "measure_order", "groups", "dimensions", "n_papers", "variance_explained"]
MM = 1 / 25.4
W, H = 183, 78
INK, MUTED, GRID, LIGHT = "#0b0b0b", "#52514e", "#e6e5e1", "#c9c8c2"
BLUE, ORANGE = "#2a78d6", "#d9822b"
DIVERGING = ["#2a78d6", "#f7f6f3", "#d0453a"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    if not (Path(config["factors_dir"]) / "loadings.csv").exists():
        raise FileNotFoundError(f"FATAL: {config['factors_dir']}/loadings.csv missing")
    metrics = [m for g in config["groups"] for m in g["metrics"]]
    if len(metrics) != len(config["measure_order"]):
        raise ValueError(f"FATAL: groups list {len(metrics)} metrics but measure_order has {len(config['measure_order'])}")


def node(ax, x, y, r=0.9, fc="white", ec=INK, lw=0.5, z=3):
    ax.add_patch(plt.Circle((x, y), r, fc=fc, ec=ec, lw=lw, zorder=z))


def edge(ax, a, b, color=MUTED, lw=0.5, ls="-", z=2):
    ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=lw, ls=ls, zorder=z, solid_capstyle="round")


def arrow(ax, a, b, color=INK, lw=0.6, head=4):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=f"-|>,head_length={head * 0.1},head_width={head * 0.06}",
                                 color=color, lw=lw, shrinkA=0, shrinkB=0, zorder=2))


def glyph(ax, kind: str, cx: float, cy: float) -> None:
    """Small pictures of what each metric group reads, about 10 x 9 mm, centred on (cx, cy)."""
    if kind == "pairs":   # concept network; a blue dashed edge is a combination never seen before
        p = {"a": (cx - 4, cy + 2.5), "b": (cx, cy + 3.5), "c": (cx + 4, cy + 1.5), "d": (cx - 2.5, cy - 3), "e": (cx + 2.5, cy - 3)}
        for u, v in [("a", "b"), ("b", "c"), ("a", "d"), ("d", "e"), ("c", "e")]:
            edge(ax, p[u], p[v])
        edge(ax, p["a"], p["c"], color=BLUE, lw=0.8, ls=(0, (2, 1.2)))
        for k, xy in p.items():
            node(ax, *xy, fc=BLUE if k in "ac" else "white", ec=BLUE if k in "ac" else INK)
    elif kind == "map":   # a hole in the concept map, closed by the paper's link
        pts = [(cx + 4 * np.cos(t), cy + 3.6 * np.sin(t)) for t in np.linspace(np.pi / 2, np.pi / 2 + 2 * np.pi, 6)[:-1]]
        for i in range(4):
            edge(ax, pts[i], pts[i + 1])
        edge(ax, pts[4], pts[0], color=ORANGE, lw=0.9)
        for xy in pts:
            node(ax, *xy)
        ax.add_patch(plt.Circle((cx, cy), 1.6, fc=GRID, ec="none", zorder=1))
    elif kind == "citations":   # focal paper (filled), its references below, later citers above
        f = (cx, cy)
        refs = [(cx - 3.5, cy - 4), (cx, cy - 4.3), (cx + 3.5, cy - 4)]
        cit = [(cx - 3.5, cy + 4), (cx, cy + 4.3), (cx + 3.5, cy + 4)]
        for r in refs:
            arrow(ax, (f[0] + (r[0] - f[0]) * 0.22, f[1] + (r[1] - f[1]) * 0.22), (r[0] - (r[0] - f[0]) * 0.25, r[1] - (r[1] - f[1]) * 0.25), color=MUTED, lw=0.4, head=2.5)
        for c in cit:
            arrow(ax, (c[0] - (c[0] - f[0]) * 0.22, c[1] - (c[1] - f[1]) * 0.22), (f[0] + (c[0] - f[0]) * 0.25, f[1] + (c[1] - f[1]) * 0.25), color=MUTED, lw=0.4, head=2.5)
        arrow(ax, (cit[0][0] - 0.3, cit[0][1] - 0.9), (refs[0][0] - 0.3, refs[0][1] + 0.9), color=LIGHT, lw=0.4, head=2.5)
        for xy in refs + cit:
            node(ax, *xy, r=0.8)
        node(ax, *f, r=1.1, fc=INK)
    elif kind == "counts":
        for i, h in enumerate([2.5, 5, 3.5, 6.5]):
            ax.add_patch(Rectangle((cx - 4 + i * 2.2, cy - 3), 1.5, h, fc=MUTED, ec="none"))
        edge(ax, (cx - 4.6, cy - 3), (cx + 4.6, cy - 3), color=INK)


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
    plt.rcParams.update({"font.family": "Arial", "font.size": 6, "pdf.fonttype": 42, "text.color": INK,
                         "savefig.facecolor": "white"})

    fig = plt.figure(figsize=(W * MM, H * MM))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_aspect("equal")
    ax.axis("off")
    top = H - 3

    def header(x, letter, text):
        ax.text(x, top, letter, fontsize=8, fontweight="bold", va="top")
        ax.text(x + 3.5, top - 0.4, text, fontsize=6.5, fontweight="bold", va="top")

    # a: metrics by group.
    header(1, "a", "Eleven published metrics")
    y = top - 7
    for g in config["groups"]:
        h = max(11, 6.4 + 2.6 * len(g["metrics"]))
        ax.add_patch(FancyBboxPatch((1, y - h), 60, h - 1, boxstyle="round,pad=0,rounding_size=1.2", fc="#f7f6f3",
                                    ec="none", zorder=0))
        glyph(ax, g["glyph"], 8.5, y - h / 2 - 0.5)
        ax.text(16.5, y - 2.2, g["name"], fontsize=6, fontweight="bold", va="top")
        for i, m in enumerate(g["metrics"]):
            ax.text(16.5, y - 5 - 2.6 * i, m, fontsize=5.5, va="top", color=INK)
        y -= h + 0.6

    # b: paper x metric matrix ranked within year.
    bx, by, cw, ch = 70, 17, 1.75, 1.75
    header(66, "b", "Rank within year")
    rng = np.random.default_rng(3)
    vals = rng.random((22, 11))
    cmap = LinearSegmentedColormap.from_list("g", ["#ffffff", "#7d7c77"])
    for i in range(vals.shape[0]):
        for j in range(vals.shape[1]):
            ax.add_patch(Rectangle((bx + j * cw, by + i * ch), cw, ch, fc=cmap(vals[i, j]), ec="white", lw=0.25))
    ax.text(bx + 11 * cw / 2, by + 22 * ch + 1.2, "11 metrics", ha="center", fontsize=5.5)
    ax.text(bx - 1.2, by + 11 * ch, f"{config['n_papers']} papers", rotation=90, ha="right", va="center", fontsize=5.5)
    ax.text(bx + 11 * cw / 2, by - 2, "each value → its percentile\namong papers of the same year",
            ha="center", va="top", fontsize=5.5, color=MUTED, linespacing=1.3)

    # c: factor analysis with the real loadings.
    load = pl.read_csv(Path(config["factors_dir"]) / "loadings.csv")
    cols = load["measure"].to_list()
    L = load.drop("measure").to_numpy()[[cols.index(m) for m in config["measure_order"]]]
    names = [d["name"] for d in config["dimensions"]]
    cx0, cy0, w, hh = 106, 17, 4.2, 3.4
    header(101, "c", "Factor analysis")
    div = LinearSegmentedColormap.from_list("div", DIVERGING)
    n = L.shape[0]
    for i in range(n):
        for j in range(L.shape[1]):
            ax.add_patch(Rectangle((cx0 + j * w, cy0 + (n - 1 - i) * hh), w, hh, fc=div((L[i, j] + 1) / 2), ec="white", lw=0.3))
    for j, nm in enumerate(names):
        ax.text(cx0 + (j + 0.5) * w, cy0 + n * hh + 0.8, nm, rotation=50, ha="left", va="bottom", fontsize=5.5,
                rotation_mode="anchor")
    ax.text(cx0 - 1, cy0 + n * hh / 2, "metrics", rotation=90, ha="right", va="center", fontsize=5.5)
    ax.text(cx0 + 2 * w, cy0 - 2, f"4 dimensions, {config['variance_explained']}\nof the variance; nearly independent",
            ha="center", va="top", fontsize=5.5, color=MUTED, linespacing=1.3)
    # loading colour key
    kx, ky = cx0 + 4 * w + 1.5, cy0 + 2
    for t in range(40):
        ax.add_patch(Rectangle((kx, ky + t * 0.5), 1.4, 0.5, fc=div(t / 39), ec="none"))
    for v, lab in [(0, "−1"), (0.5, "0"), (1, "+1")]:
        ax.text(kx + 2, ky + v * 20, lab, fontsize=5, va="center")
    ax.text(kx + 0.7, ky + 21.5, "loading", fontsize=5, ha="center")

    # d: the four dimensions.
    header(134, "d", "Four dimensions")
    dy = top - 7.5
    for d in config["dimensions"]:
        ax.add_patch(FancyBboxPatch((134, dy - 15), 48, 14, boxstyle="round,pad=0,rounding_size=1.2", fc="#f7f6f3",
                                    ec="none", zorder=0))
        ax.text(136, dy - 2.2, d["name"], fontsize=6.5, fontweight="bold", va="top")
        ax.text(136, dy - 5.6, d["meaning"], fontsize=5.5, va="top", linespacing=1.25)
        ax.text(136, dy - 11.6, "e.g. " + d["example"], fontsize=5.5, va="top", color=MUTED, style="italic")
        dy -= 16.2

    for a, b in [((62.5, 37), (65.5, 37)), ((92, 37), (97, 37)), ((128.5, 37), (132.5, 37))]:
        arrow(ax, a, b, lw=0.8, head=5)

    base = figure_path(out, "approach")
    fig.savefig(base.with_suffix(".pdf"))
    fig.savefig(base.with_suffix(".png"), dpi=600)
    print(f"done -> {base}.{{pdf,png}}")


if __name__ == "__main__":
    main()
