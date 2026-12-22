"""Paper Figure 3 (Evans house style): ten metrics load on four dimensions, the same way in every field.

One panel per dimension. Bars: pooled varimax loadings (equal-weight pool of 19 fields, cross_field_rigor's
pooled_loadings.csv); a bar is in the dimension's colour where |loading| >= `strong`, grey otherwise. Dots: the same
loading fitted in each field separately (random `sample_per_field` papers, within-field-year percentiles, four
varimax factors aligned to the pooled solution with cross_field_rigor.align).

    uv run python src/shaky_foundations/scripts/evans_fig3_loadings.py configs/shaky_foundations/evans_fig3_loadings.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

import matplotlib.pyplot as plt

from src.shaky_foundations.evans_style import (DIM_COLORS, DIM_ORDER, GREY_LINE, GREY_TEXT, INK, MM, evans_style,
                                               panel_letter, save_camera_ready)
from src.shaky_foundations.scripts.cross_field_rigor import align, rank_within, solve
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "pooled_loadings_path", "strong", "metric_labels"]
FIFTH_COLOR = "#8a8a8a"


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for k in ["measures_path", "fields_path", "pooled_loadings_path", "field_loadings_path"]:
        if k in config and not Path(config[k]).exists():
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

    pooled = pl.read_csv(config["pooled_loadings_path"])
    cols = pooled["measure"].to_list()
    dims = [c for c in pooled.columns if c != "measure"]          # the four named dimensions (+ unnamed extras)
    colors = {d: DIM_COLORS.get(d, FIFTH_COLOR) for d in dims}
    titles = {d: (d if d in DIM_COLORS else f"{d}\n(method factor)") for d in dims}
    P = pooled.select(dims).to_numpy()
    if "field_loadings_path" in config:                            # per-field fits already aligned (pooled14.py)
        per = pl.read_csv(config["field_loadings_path"])
    else:
        per = per_field(config, cols, P, dims)
    per.write_csv(out / "field_loadings.csv")
    plot(config, out, cols, P, dims, colors, titles, per)


def per_field(config, cols, P, dims):
    y0, y1 = config["years"]
    meas = (pl.scan_parquet(config["measures_path"])
            .select("wid", "cd5", "fang_f", "fang_g", "l_surprise", "l_emergence", "novel_pair_frac",
                    log_citers5=(pl.col("cites5").fill_null(0) + 1).log(), log_refs=(pl.col("nrefs") + 1).log()))
    rows = []
    for f in config["fields"]:
        d = (pl.scan_parquet(config["fields_path"]).filter((pl.col("field") == f) & pl.col("yr").is_between(y0, y1))
             .select("wid", "yr", "size_H0", "size_H1").join(meas, on="wid", how="inner").drop_nulls(cols).collect())
        r = rank_within(d.select("yr", *cols), cols, ["yr"])
        r = r.sample(min(r.height, config["sample_per_field"]), seed=config["seed"])
        L, cong = align(P, solve(r.select(cols).to_numpy(), len(dims)))
        for i, m in enumerate(cols):
            rows.append({"field": f, "measure": m, **{dname: float(L[i, j]) for j, dname in enumerate(dims)}})
        print(f"  {f}: congruence {np.round(np.abs(np.diag(cong)) if np.ndim(cong) == 2 else cong, 3)}", flush=True)
    return pl.DataFrame(rows)


def plot(config, out, cols, P, dims, colors, titles, per):

    # metric order: grouped by the dimension each loads on most, strongest first
    dim_of = {m: dims[int(np.argmax(np.abs(P[i])))] for i, m in enumerate(cols)}
    order = [m for dname in dims for m in sorted([m for m in cols if dim_of[m] == dname],
                                                 key=lambda m: -abs(P[cols.index(m), dims.index(dname)]))]

    evans_style(config.get("font", "Gill Sans"))
    fig, axes = plt.subplots(1, len(dims), figsize=(183 * MM, (52 + 4.2 * len(cols)) * MM), sharey=True)
    fig.subplots_adjust(left=0.30, right=0.99, bottom=0.13, top=0.9, wspace=0.14)
    ys = np.arange(len(order))
    for j, (ax, dname) in enumerate(zip(axes, dims)):
        for k, m in enumerate(order):
            v = P[cols.index(m), j]
            c = colors[dname] if abs(v) >= config["strong"] else "#d4d4d4"
            ax.barh(k, v, height=0.68, color=c, lw=0)
            fv = per.filter(pl.col("measure") == m)[dname].to_numpy()
            ax.scatter(fv, np.full_like(fv, k) + np.linspace(-0.22, 0.22, len(fv)), s=2.2, color=INK, alpha=0.55,
                       lw=0, zorder=3)
        ax.axvline(0, color=INK, lw=0.6)
        ax.set_xlim(-0.8, 1.0)
        ax.set_xticks([-0.5, 0, 0.5, 1])
        ax.set_xticklabels(["−0.5", "0", "0.5", "1"])
        ax.set_title(titles[dname], color=colors[dname], pad=5)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        # faint separators between metric groups
        k0 = 0
        for dn in dims[:-1]:
            k0 += sum(dim_of[m] == dn for m in order)
            ax.axhline(k0 - 0.5, color="#e2e2e2", lw=0.5, zorder=0)
    axes[0].set_yticks(ys, [config["metric_labels"][m] for m in order], fontsize=6.4)
    axes[0].invert_yaxis()
    fig.text(0.645, 0.045, "Loading", ha="center", fontsize=8)
    fig.text(0.99, 0.012, "Bars: pooled over 19 fields. Dots: each field fitted separately.", ha="right", fontsize=6,
             color=GREY_TEXT)
    save_camera_ready(fig, out, "loadings")
    print(f"done -> {out}")
    print(pl.DataFrame({"measure": cols, **{d: P[:, j] for j, d in enumerate(dims)}}).with_columns(pl.col(dims).round(2)))


if __name__ == "__main__":
    main()
