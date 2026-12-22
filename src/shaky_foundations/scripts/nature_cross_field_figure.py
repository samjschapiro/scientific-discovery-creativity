"""Camera-ready (Nature format, 183 mm) figure: the four dimensions across 19 fields (cross_field_rigor output).

  a  congruence of each field's factors with the equal-weight pooled solution (dot, 95% bootstrap CI), against the
     chance floor (largest 95th percentile over fields from permuted data) and the .95 line; open circles in the
     Convergence column are the five-factor solution
  b  Convergence congruence for every field and year (grey), highlighted fields with bootstrap bands
  c  what the fifth factor is in highlighted fields (loadings of the extra factor in the five-factor solution)

Reads field_summary.csv, annual.csv, robustness.csv, five_factor_loadings.csv from a cross_field_rigor run.
Output: track figures folder, <run>_cross_field.{pdf,png}.

    uv run python src/shaky_foundations/scripts/nature_cross_field_figure.py configs/shaky_foundations/nature_cross_field_figure.yaml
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

from src.shaky_foundations.scripts.nature_figures import GRID, INK, LIGHT, MM, MUTED, panel, save, style
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "rigor_dir", "factor_names", "highlight", "field_labels", "measure_labels",
            "measure_order", "ylim_annual"]
FILES = ["field_summary.csv", "annual.csv", "robustness.csv", "five_factor_loadings.csv"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for f in FILES:
        if not (Path(config["rigor_dir"]) / f).exists():
            raise FileNotFoundError(f"FATAL: {config['rigor_dir']}/{f} missing; run cross_field_rigor first")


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
    R = Path(config["rigor_dir"])
    FS, AN = pl.read_csv(R / "field_summary.csv"), pl.read_csv(R / "annual.csv")
    RB, F5 = pl.read_csv(R / "robustness.csv"), pl.read_csv(R / "five_factor_loadings.csv")
    names, labels, hl = config["factor_names"], config["field_labels"], config["highlight"]
    five = dict(RB.filter(pl.col("variant") == "five factors").select("field", "Convergence").iter_rows())

    fig = plt.figure(figsize=(183 * MM, 130 * MM))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.25, 1], hspace=0.45, left=0.14, right=0.98, top=0.95, bottom=0.08)

    # a: dot + CI per field and factor; fields ordered by four-factor Convergence congruence.
    order = FS.sort("Convergence", descending=True)["field"].to_list()
    yy = np.arange(len(order))[::-1]
    top = gs[0].subgridspec(1, len(names), wspace=0.12)
    for j, n in enumerate(names):
        ax = fig.add_subplot(top[0, j])
        floor = FS[f"{n}_floor95"].max()
        ax.axvspan(0.5, floor, color=GRID, lw=0, zorder=0)
        ax.axvline(0.95, color=MUTED, lw=0.4, ls=(0, (2, 2)), zorder=1)
        for y, f in zip(yy, order):
            r = FS.filter(pl.col("field") == f).row(0, named=True)
            col = hl[f]["color"] if f in hl else INK
            ax.hlines(y, r[f"{n}_lo"], r[f"{n}_hi"], color=col, lw=0.8, zorder=2)
            ax.scatter(r[n], y, s=7, color=col, zorder=3, linewidth=0)
            if n == "Convergence":
                ax.scatter(five[f], y, s=9, facecolor="white", edgecolor=col, linewidth=0.6, zorder=4)
        ax.set_xlim(0.6, 1.005)
        ax.set_xticks([0.6, 0.7, 0.8, 0.9, 1.0], ["0.6", "0.7", "0.8", "0.9", "1.0"])
        ax.set_ylim(-0.7, len(order) - 0.3)
        ax.set_title(n, fontsize=6, pad=3)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        if j == 0:
            ax.set_yticks(yy, [labels[f] for f in order])
            for t, f in zip(ax.get_yticklabels(), order):
                if f in hl:
                    t.set_color(hl[f]["color"])
                    t.set_fontweight("bold")
            ax.text(0.5 * (0.6 + floor), len(order) - 0.9, "chance", ha="center", va="center", fontsize=5,
                    color=MUTED)
            panel(ax, "a", x=-0.62, y=1.02)
        else:
            ax.set_yticks([])
        if j == len(names) - 1:
            ax.scatter([], [], s=7, color=INK, linewidth=0, label="Four factors")
            ax.scatter([], [], s=9, facecolor="white", edgecolor=INK, linewidth=0.6, label="Five factors")
            ax.legend(loc="upper left", handletextpad=0.1, borderaxespad=0.1, fontsize=5)
    fig.text(0.56, 0.478, "Congruence with the pooled solution", ha="center", fontsize=6)

    bot = gs[1].subgridspec(1, 2, width_ratios=[1.25, 1], wspace=0.55)
    # b: annual Convergence congruence.
    b = fig.add_subplot(bot[0, 0])
    lo_y = config["ylim_annual"][0]
    for f in labels:
        d = AN.filter(pl.col("field") == f).sort("year")
        if f in hl:
            continue
        b.plot(d["year"], np.maximum(d["Convergence"], lo_y), color=LIGHT, lw=0.6, zorder=1)
    for f, h in hl.items():
        d = AN.filter(pl.col("field") == f).sort("year")
        b.fill_between(d["year"], d["Convergence_lo"], d["Convergence_hi"], color=h["color"], alpha=0.18, lw=0)
        b.plot(d["year"], d["Convergence"], color=h["color"], lw=1.0, zorder=3, label=labels[f])
    clipped = AN.filter(pl.col("Convergence") < lo_y)
    for r in clipped.iter_rows(named=True):
        b.annotate(f"{labels[r['field']]} {r['year']}: {r['Convergence']:.2f}", (r["year"], lo_y),
                   xytext=(r["year"] + 1.2, lo_y + 0.025), fontsize=5, color=MUTED,
                   arrowprops={"arrowstyle": "-", "lw": 0.4, "color": MUTED})
    b.axhline(0.95, color=MUTED, lw=0.4, ls=(0, (2, 2)))
    b.set_ylim(*config["ylim_annual"])
    b.set_xlim(AN["year"].min() - 0.5, AN["year"].max() + 0.5)
    b.set_ylabel("Convergence congruence")
    b.set_xlabel("Publication year")
    b.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3, handlelength=1.2, columnspacing=0.8, borderaxespad=0.1)
    panel(b, "b", x=-0.17, y=1.08)

    # c: the fifth factor.
    c = fig.add_subplot(bot[0, 1])
    mo = config["measure_order"]
    ym = np.arange(len(mo))[::-1]
    offs = np.linspace(-0.22, 0.22, len(hl))
    for (f, h), off in zip(hl.items(), offs):
        d = F5.filter(pl.col("field") == f)
        v = [d.filter(pl.col("measure") == m)["Fifth"][0] for m in mo]
        c.hlines(ym + off, 0, v, color=h["color"], lw=0.9)
        c.scatter(v, ym + off, s=8, color=h["color"], zorder=3, linewidth=0)
    c.axvline(0, color=INK, lw=0.5)
    c.set_yticks(ym, [config["measure_labels"][m] for m in mo])
    c.tick_params(axis="y", length=0)
    c.spines["left"].set_visible(False)
    c.set_xlim(-1.0, 1.0)
    c.set_xlabel("Loading on the fifth factor")
    panel(c, "c", x=-0.55, y=1.08)
    save(fig, out, "cross_field")


if __name__ == "__main__":
    main()
