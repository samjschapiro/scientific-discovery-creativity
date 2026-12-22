"""Camera-ready (Nature format, 183 mm) figure: the four dimensions in every field and era (factors_by_field output).

  a  congruence of each field's four factors with the computer-science solution, 1993-2019
  b  congruence by era for each dimension: one line per field, highlighted fields in colour, the rest grey
  c  loadings of every metric on Convergence in highlighted fields: same core (gap and loop closing), different
     companions (reference length, novelty)

Reads summary.csv and loadings.csv from a factors_by_field run. Output: track figures folder, <run>_fields.{pdf,png}.

    uv run python src/shaky_foundations/scripts/nature_fields_figure.py configs/shaky_foundations/nature_fields_figure.yaml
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

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.scripts.nature_figures import GREY, INK, LIGHT, MM, MUTED, panel, save, style
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "factors_dir", "factor_names", "eras", "highlight", "field_labels", "measure_labels",
            "measure_order", "loading_factor"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for f in ["summary.csv", "loadings.csv"]:
        if not (Path(config["factors_dir"]) / f).exists():
            raise FileNotFoundError(f"FATAL: {config['factors_dir']}/{f} missing; run factors_by_field first")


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
    style()
    S = pl.read_csv(Path(config["factors_dir"]) / "summary.csv")
    L = pl.read_csv(Path(config["factors_dir"]) / "loadings.csv")
    names, labels, hl = config["factor_names"], config["field_labels"], config["highlight"]

    fig = plt.figure(figsize=(183 * MM, 120 * MM))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.45, 1], width_ratios=[0.95, 1.1], hspace=0.32, wspace=0.75,
                          left=0.13, right=0.97, top=0.9, bottom=0.08)

    # a: heatmap, whole window, fields ordered by mean congruence.
    a = fig.add_subplot(gs[0, 0])
    allS = S.filter(pl.col("era") == "all").with_columns(m=pl.mean_horizontal([f"cong_{n}" for n in names])).sort("m", descending=True)
    M = allS.select([f"cong_{n}" for n in names]).to_numpy()
    cmap = LinearSegmentedColormap.from_list("c", ["#f7f6f3", "#b9d3f0", "#2a78d6", "#123f7a"])
    im = a.imshow(M, cmap=cmap, vmin=0.6, vmax=1.0, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            a.text(j, i, f"{M[i, j]:.2f}".lstrip("0"), ha="center", va="center", fontsize=5,
                   color="white" if M[i, j] >= 0.9 else INK)
    a.set_xticks(range(len(names)), names, rotation=40, ha="left")
    a.xaxis.tick_top()
    a.set_yticks(range(M.shape[0]), [labels[f] for f in allS["field"]])
    for t, f in zip(a.get_yticklabels(), allS["field"]):
        if f in hl:
            t.set_color(hl[f]["color"])
            t.set_fontweight("bold")
    a.tick_params(length=0)
    for s in a.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=a, fraction=0.05, pad=0.03, ticks=[0.6, 0.7, 0.8, 0.9, 1.0])
    cb.ax.set_yticklabels(["0.6", "0.7", "0.8", "0.9", "1.0"])
    cb.set_label("Congruence with computer science")
    cb.outline.set_linewidth(0.5)
    cb.ax.tick_params(width=0.5, length=2)
    panel(a, "a", x=-0.47, y=1.13)

    # c: Convergence loadings in highlighted fields.
    c = fig.add_subplot(gs[0, 1])
    lf = config["loading_factor"]
    order = config["measure_order"]
    yy = np.arange(len(order))[::-1]
    offs = np.linspace(-0.22, 0.22, len(hl))
    for (f, h), off in zip(hl.items(), offs):
        d = L.filter((pl.col("field") == f) & (pl.col("era") == "all"))
        v = [d.filter(pl.col("measure") == m)[lf][0] for m in order]
        c.hlines(yy + off, 0, v, color=h["color"], lw=0.9)
        c.scatter(v, yy + off, s=9, color=h["color"], zorder=3, linewidth=0, label=labels[f])
    c.axvline(0, color=INK, lw=0.5)
    c.set_yticks(yy, [config["measure_labels"][m] for m in order])
    c.tick_params(axis="y", length=0)
    c.spines["left"].set_visible(False)
    c.set_xlim(-0.6, 0.8)
    c.set_xlabel(f"Loading on {lf}")
    c.legend(loc="lower right", handletextpad=0.2, borderaxespad=0.2)
    panel(c, "b", x=-0.42, y=1.02)

    # b: congruence by era, one mini panel per dimension.
    eras = config["eras"]
    sub = gs[1, :].subgridspec(1, len(names), wspace=0.25)
    for j, n in enumerate(names):
        ax = fig.add_subplot(sub[0, j])
        for f in labels:
            d = S.filter((pl.col("field") == f) & pl.col("era").is_in(list(eras)))
            xs = [list(eras).index(e) for e in d["era"]]
            col, lw, z = (hl[f]["color"], 1.1, 3) if f in hl else (LIGHT, 0.6, 1)
            ax.plot(xs, d[f"cong_{n}"], color=col, lw=lw, zorder=z, marker="o", ms=2 if f in hl else 0, mec="white", mew=0.3)
        ax.axhline(0.95, color=MUTED, lw=0.4, ls=(0, (2, 2)))
        ax.set_ylim(0.6, 1.01)
        ax.set_xlim(-0.25, len(eras) - 0.75)
        ax.set_xticks(range(len(eras)), [eras[e] for e in eras])
        ax.set_title(n, fontsize=6, pad=3)
        if j == 0:
            ax.set_ylabel("Congruence with computer science")
            panel(ax, "c", x=-0.55, y=1.08)
        else:
            ax.set_yticklabels([])
    save(fig, out, "fields")


if __name__ == "__main__":
    main()
