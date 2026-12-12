"""Framework schematic for the review pitch: metrics placed on variation -> selection -> retention, and on a 2x2 of
what is measured (paper content vs citations) by when (at vs after publication).

Each metric's stage is its strongest-loading factor in factors_v3, read from loadings.csv, so the schematic cannot
drift from the factor analysis. The loading is printed next to each metric. Figure goes to the track figures folder.

    uv run python src/shaky_foundations/scripts/framework_figure.py configs/shaky_foundations/framework_figure.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import matplotlib
import polars as pl

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.figures import figure_path
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "loadings_path", "stages", "rows", "cols", "cells", "metric_labels"]
INK, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#d9d8d3", "#f7f7f5"


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    if not Path(config["loadings_path"]).exists():
        raise FileNotFoundError(f"FATAL: {config['loadings_path']} missing; run analyze_factors_v3 first")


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
    plt.rcParams.update({"pdf.fonttype": 42, "font.family": "DejaVu Sans"})

    load = pl.read_csv(config["loadings_path"])
    stages = config["stages"]
    factor_to_stage = {s["factor"]: s for s in stages}
    lines = []

    def stage_of(metric: str) -> tuple[dict, float]:
        row = load.filter(pl.col("measure") == metric)
        if row.height != 1:
            raise ValueError(f"FATAL: metric '{metric}' not in {config['loadings_path']}")
        vals = {f: row[f].item() for f in factor_to_stage}
        best = max(vals, key=lambda f: abs(vals[f]))
        return factor_to_stage[best], vals[best]

    fig, ax = plt.subplots(figsize=(7.2, 4.6), facecolor="white")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.4)
    ax.axis("off")

    # Top band: the three stages as a flow.
    xs = [2.75, 5.6, 8.45]
    for x, s in zip(xs, stages):
        ax.add_patch(FancyBboxPatch((x - 1.25, 5.45), 2.5, 0.8, boxstyle="round,pad=0,rounding_size=0.12",
                                    facecolor="white", edgecolor=s["color"], linewidth=2))
        ax.text(x, 5.95, s["name"], ha="center", va="center", fontsize=10, weight="bold", color=INK)
        ax.text(x, 5.66, s["gloss"], ha="center", va="center", fontsize=6.4, color=MUTED)
    for a, b in zip(xs[:-1], xs[1:]):
        ax.add_patch(FancyArrowPatch((a + 1.3, 5.85), (b - 1.3, 5.85), arrowstyle="-|>", mutation_scale=12,
                                     color=MUTED, linewidth=1.2))

    # 2x2 grid.
    x0, y0, cw, rh = 1.3, 0.25, 4.3, 2.35
    for j, c in enumerate(config["cols"]):
        ax.text(x0 + (j + 0.5) * cw, y0 + 2 * rh + 0.18, c, ha="center", va="bottom", fontsize=8.5, color=INK,
                weight="bold")
    for i, r in enumerate(config["rows"]):
        ax.text(x0 - 0.15, y0 + (1.5 - i) * rh, r, ha="right", va="center", fontsize=8.5, color=INK, weight="bold",
                rotation=90)
    for cell in config["cells"]:
        i, j = cell["row"], cell["col"]
        cx, cy = x0 + j * cw, y0 + (1 - i) * rh
        empty = not cell["metrics"]
        ax.add_patch(FancyBboxPatch((cx + 0.06, cy + 0.06), cw - 0.12, rh - 0.12,
                                    boxstyle="round,pad=0,rounding_size=0.1", facecolor="white" if empty else SURFACE,
                                    edgecolor=GRID, linewidth=1, linestyle=(0, (3, 2)) if empty else "-"))
        if empty:
            ax.text(cx + cw / 2, cy + rh / 2, cell["empty_text"], ha="center", va="center", fontsize=7.5,
                    color=MUTED, style="italic", linespacing=1.5)
            continue
        n = len(cell["metrics"])
        step = min(0.46, (rh - 0.5) / max(n - 1, 1))
        top = cy + rh / 2 + step * (n - 1) / 2
        for k, m in enumerate(cell["metrics"]):
            s, v = stage_of(m)
            y = top - k * step
            ax.add_patch(FancyBboxPatch((cx + 0.3, y - 0.11), 0.22, 0.22, boxstyle="round,pad=0,rounding_size=0.04",
                                        facecolor=s["color"], edgecolor="white", linewidth=1))
            ax.text(cx + 0.65, y, config["metric_labels"][m], ha="left", va="center", fontsize=7.8, color=INK)
            ax.text(cx + cw - 0.3, y, f"{s['name'][:3].lower()} {v:+.2f}".replace("-", "−"), ha="right",
                    va="center", fontsize=6.8, color=MUTED)
            lines.append(f"{m}\t{s['name']}\t{v:+.3f}")

    fig.tight_layout(pad=0.3)
    base = figure_path(out, "framework")
    for ext, dpi in [("pdf", None), ("png", 300)]:
        fig.savefig(base.with_suffix(f".{ext}"), dpi=dpi, facecolor="white")
    plt.close(fig)
    (out / "summary.txt").write_text("metric\tstage\tloading\n" + "\n".join(lines) + "\n")
    print((out / "summary.txt").read_text())
    print(f"done -> {base}.png")


if __name__ == "__main__":
    main()
