"""Paper Figure 1 (Evans house style): overview of the four dimensions, after Fang & Evans (2026) Fig. 2.

  a  four award-winning papers, one exemplifying each dimension: their percentile on all four dimensions
     (within field and year), the exemplified dimension in its colour
  b  correlations among the ten metrics (within-field-year percentile ranks), averaged over 19 fields with equal
     weight, ordered and boxed by the dimension each metric loads on
  c  one radar per field: Tucker congruence of that field's four dimensions with the pooled solution; red ring 0.95
     (conventionally "equal"); radial axis from `radar_min` (default 0.8) to 1

Inputs: the 19-field measures/fields parquet (correlations, random `sample_per_field` papers per field),
cross_field_rigor's field_summary.csv (congruence) and pooled_loadings.csv (metric -> dimension), award_profile's
award_papers.parquet (example scores). Output: data/big_four/figures/camera_ready/.

    uv run python src/big_four/scripts/evans_fig1_overview.py configs/big_four/evans_fig1_overview.yaml
"""

import argparse
import shutil
import sys
import textwrap
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

from src.big_four.evans_style import (DIM_COLORS, DIM_ORDER, FIELD_LABELS, GREY_LINE, GREY_TEXT, INK,
                                               METRIC_LABELS, MM, RED, display_name, evans_style, panel_letter,
                                               save_camera_ready)
from src.big_four import metrics14 as m14
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "fields_path", "field_summary_path", "pooled_loadings_path",
            "award_papers_path", "examples", "years", "sample_per_field", "seed"]
COLS = ["novel_pair_frac", "l_surprise", "l_emergence", "cd5", "fang_g", "log_refs", "fang_f", "log_citers5",
        "size_H0", "size_H1"]
AWARD = {"best_paper": "best paper", "test_of_time": "test of time", "cozzarelli": "Cozzarelli Prize",
         "nobel": "Nobel Prize"}


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for k in ["measures_path", "fields_path", "field_summary_path", "pooled_loadings_path", "award_papers_path",
              "metrics_path"]:
        if k not in config:
            continue
        if not Path(config[k]).exists():
            raise FileNotFoundError(f"FATAL: {config[k]} missing")


def pooled_corr(config: dict, fields: list[str]) -> np.ndarray:
    """Equal-weight mean over fields of the correlation of within-field-year percentile ranks."""
    if "metrics_path" in config:   # 14-metric model
        mets = m14.read_loadings(config["pooled_loadings_path"])[0]
        cs = []
        for f in fields:
            d = m14.load_field(config["metrics_path"], f, config["years"], mets)
            if len(d) > config["sample_per_field"]:
                d = d.sample(config["sample_per_field"], seed=config["seed"])
            r = d.select([((pl.col(c).rank("average").over("yr") - 0.5) / pl.len().over("yr")).alias(c) for c in mets])
            cs.append(np.corrcoef(r.to_numpy(), rowvar=False))
            print(f"  {f}: {len(d):,} papers", flush=True)
        return np.mean(cs, axis=0)
    y0, y1 = config["years"]
    meas = (pl.scan_parquet(config["measures_path"])
            .select("wid", "cd5", "fang_f", "fang_g", "l_surprise", "l_emergence", "novel_pair_frac",
                    log_citers5=(pl.col("cites5").fill_null(0) + 1).log(), log_refs=(pl.col("nrefs") + 1).log()))
    cs = []
    for f in fields:
        d = (pl.scan_parquet(config["fields_path"]).filter((pl.col("field") == f) & pl.col("yr").is_between(y0, y1))
             .select("wid", "yr", "size_H0", "size_H1").join(meas, on="wid", how="inner").drop_nulls(COLS).collect())
        if len(d) > config["sample_per_field"]:
            d = d.sample(config["sample_per_field"], seed=config["seed"])
        r = d.select([((pl.col(c).rank("average").over("yr") - 0.5) / pl.len().over("yr")).alias(c) for c in COLS])
        cs.append(np.corrcoef(r.to_numpy(), rowvar=False))
        print(f"  {f}: {len(d):,} papers", flush=True)
    return np.mean(cs, axis=0)


SHORT_FIELD = {"computer_science": "Computer\nscience", "environmental_science": "Environ.\nscience",
               "materials_science": "Materials\nscience", "political_science": "Political\nscience"}


def draw_cards(fig, box, ex: pl.DataFrame) -> None:
    """Panel a: 2 x 2 example cards inside `box` = (x0, y0, w, h) in figure coordinates."""
    x0, y0, w, h = box
    cw, ch = w / 2, h / 2
    for i, r in enumerate(ex.iter_rows(named=True)):
        cx, cy = x0 + (i % 2) * cw, y0 + (1 - i // 2) * ch
        ax = fig.add_axes([cx + 0.006, cy + 0.008, cw - 0.018, ch - 0.02])
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis("off")
        col = DIM_COLORS[r["dim"]]
        ax.add_patch(Rectangle((0, 0.02), 0.012, 0.96, color=col, lw=0, transform=ax.transAxes))
        ax.text(0.04, 0.98, f"High {r['dim'].lower()}", color=col, fontsize=7.5, va="top", fontweight="bold")
        title = textwrap.fill(r["title"], 30)
        ax.text(0.04, 0.86, title, fontsize=6.6, va="top", linespacing=1.15)
        nl = title.count("\n") + 1
        meta = f"{r['yr']} · {r['award_label']}"
        ytop = 0.86 - nl * 0.105
        ax.text(0.04, ytop - 0.035, meta, fontsize=6, color=GREY_TEXT, va="top")   # clear gap below the title
        for j, d in enumerate(DIM_ORDER):
            y = ytop - 0.19 - j * 0.095                                             # and above the bars
            v = r[d] * 100
            hi = d == r["dim"]
            ax.text(0.04, y, d, fontsize=6.2, va="center", color=DIM_COLORS[d] if hi else INK)
            ax.add_patch(Rectangle((0.47, y - 0.03), 0.36, 0.06, color="#eeeeee", lw=0, clip_on=False))
            ax.add_patch(Rectangle((0.47, y - 0.03), 0.36 * v / 100, 0.06, color=DIM_COLORS[d] if hi else GREY_LINE,
                                   lw=0, clip_on=False))
            ax.text(0.86, y, f"{v:.0f}", fontsize=6.2, va="center", color=DIM_COLORS[d] if hi else INK)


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

    fs = pl.read_csv(config["field_summary_path"])
    fields = fs["field"].to_list()
    lo = pl.read_csv(config["pooled_loadings_path"])
    cols = lo["measure"].to_list() if "metrics_path" in config else COLS
    blocks = [d for d in lo.columns if d != "measure"]   # four named dimensions, plus the method factor if present
    dim_of = {r["measure"]: max(blocks, key=lambda d: abs(r[d])) for r in lo.iter_rows(named=True)}
    order = [m for d in blocks for m in sorted([m for m in cols if dim_of[m] == d],
                                                 key=lambda m: -abs(lo.filter(pl.col("measure") == m)[d][0]))]
    corr_path = out / "pooled_corr.csv"
    c = pooled_corr(config, fields)
    pl.DataFrame(c, schema=cols).with_columns(pl.Series("measure", cols)).write_csv(corr_path)
    idx = [cols.index(m) for m in order]
    c = c[np.ix_(idx, idx)]

    aw = pl.read_parquet(config["award_papers_path"]).drop_nulls("Disruption")
    rows = []
    for e in config["examples"]:
        r = aw.filter(pl.col("title") == e["title"])
        if r.is_empty():
            raise ValueError(f"FATAL: example not found: {e['title']}")
        r = r.head(1).to_dicts()[0]
        venue = r["venue"] if r["set"] == "cs" else None
        r["award_label"] = f"{venue} {AWARD[r['award_type']]}" if venue else AWARD[r["award_type"]]
        r["dim"] = e["dimension"]
        rows.append(r)
    ex = pl.DataFrame(rows).select("title", "yr", "field", "award_label", "dim", *DIM_ORDER)
    ex.write_csv(out / "examples.csv")

    evans_style(config.get("font", "Gill Sans"))
    fig = plt.figure(figsize=(183 * MM, 170 * MM))
    # b (right): example cards
    panel_letter(fig, 0.465, 0.995, "b")
    fig.text(0.735, 0.985, "Example award-winning papers (percentile)", ha="center", va="top",
             fontsize=8.5)
    draw_cards(fig, (0.48, 0.50, 0.52, 0.455), ex)
    # a (left): correlation heatmap, so the factor blocks lead the figure
    panel_letter(fig, 0.005, 0.995, "a")
    axb = fig.add_axes([0.255, 0.55, 0.15, 0.37])
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("rb", ["#1f3fbf", "#ffffff", "#d62728"])
    im = axb.imshow(c, cmap=cmap, vmin=-1, vmax=1, aspect="auto")
    axb.set_xticks([])
    axb.set_yticks(range(len(order)), [METRIC_LABELS[m] for m in order], fontsize=6.2)
    axb.tick_params(length=0)
    for sp in axb.spines.values():
        sp.set_visible(False)
    k = 0
    for d in blocks:
        n = sum(dim_of[m] == d for m in order)
        col = DIM_COLORS.get(d, GREY_TEXT)
        axb.add_patch(Rectangle((k - 0.5, k - 0.5), n, n, fill=False, ec=col, lw=1.6,
                                ls="-" if d in DIM_COLORS else (0, (2, 1.5))))
        for t in axb.get_yticklabels()[k:k + n]:  # metric names wear their factor's colour
            t.set_color(col)
        if d not in DIM_COLORS:  # method factor: label to the right of its block, at the bottom of the matrix
            axb.text(k + n - 0.5, k + n - 0.2, f"{d} (method factor)", color=col, fontsize=5.8, va="top", ha="right")
        k += n
    nwords = {10: "Ten", 14: "Fourteen"}.get(len(cols), str(len(cols)))
    bwords = {4: "four", 5: "five"}.get(len(blocks), str(len(blocks)))
    fig.text(0.215, 0.985, "Correlations between the 14 metrics",
             ha="center", va="top", fontsize=8.5)
    cax = fig.add_axes([0.255, 0.515, 0.15, 0.008])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal", ticks=[-1, 0, 1])
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=6, length=2)
    cax.set_xlabel("Correlation of percentiles, mean over 19 fields", fontsize=6.2, labelpad=1)
    # c: radars
    panel_letter(fig, 0.005, 0.43, "c")
    fig.text(0.5, 0.425, "Breakdown by scientific field",
             ha="center", va="top", fontsize=8.5)
    ang = np.linspace(0, 2 * np.pi, 5)[:-1] + np.pi / 2
    r0 = config.get("radar_min", 0.8)
    rings = [0.85, 0.9, 1.0]
    ncol, w, hgt = 10, 0.094, 0.16
    for i, f in enumerate(sorted(fields, key=lambda x: FIELD_LABELS.get(x, x))):
        rr = fs.filter(pl.col("field") == f)
        v = np.array([rr[d][0] for d in DIM_ORDER])
        ax = fig.add_axes([0.012 + (i % ncol) * 0.0985, 0.215 - (i // ncol) * 0.18, w, hgt], projection="polar")
        ax.set_ylim(r0, 1.0)
        th = np.linspace(0, 2 * np.pi, 200)
        for g in rings:
            ax.plot(th, np.full_like(th, g), color="#d0d0d0", lw=0.4)
        ax.plot(th, np.full_like(th, 0.95), color=RED, lw=0.9)
        for a_ in ang:
            ax.plot([a_, a_], [r0, 1.0], color="#d0d0d0", lw=0.4)
        vv = np.clip(v, r0, 1)
        ax.fill(np.append(ang, ang[0]), np.append(vv, vv[0]), color="#3b6ea8", alpha=0.55, lw=0)
        ax.plot(np.append(ang, ang[0]), np.append(vv, vv[0]), color="#2b4f7e", lw=0.6)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.spines["polar"].set_visible(False)
        ax.grid(False)
        ax.set_title(SHORT_FIELD.get(f, FIELD_LABELS.get(f, f)), fontsize=5.6, pad=1.5, linespacing=1.0)
    # key in the 20th slot (axes counter-clockwise from the top: P, S, I, C)
    ax = fig.add_axes([0.012 + 9 * 0.0985, 0.215 - 0.18, w, hgt], projection="polar")
    ax.set_ylim(r0, 1.0)
    th = np.linspace(0, 2 * np.pi, 200)
    for g in rings:
        ax.plot(th, np.full_like(th, g), color="#d0d0d0", lw=0.4)
    ax.plot(th, np.full_like(th, 0.95), color=RED, lw=0.9)
    for a_ in ang:
        ax.plot([a_, a_], [r0, 1.0], color="#d0d0d0", lw=0.4)
    for a_, d in zip(ang, DIM_ORDER):  # letters just inside the edge, so they stay within the key's cell
        ax.text(a_, r0 + 0.8 * (1 - r0), display_name(d)[0], color=DIM_COLORS[d], fontsize=6.5, ha="center", va="center",
                fontweight="bold")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines["polar"].set_visible(False)
    fig.text(0.012 + 9 * 0.0985 + w / 2, 0.215 - 0.18 + hgt + 0.004, "Key", ha="center", fontsize=6.5)
    save_camera_ready(fig, out, "overview", font_scale=config.get("font_scale", 1.0),
                      paper_figure=config.get("paper_figure"))
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
