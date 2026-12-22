"""Camera-ready (Nature format) versions of the one-pager's five suggested figures.

Nature format: Arial, 5-7 pt text, 8 pt bold lowercase panel letters, 0.5 pt lines, widths 89 mm (one column),
120 mm (1.5 columns) or 183 mm (two columns); vector PDF plus 600 dpi PNG. No titles inside the figures: titles
and legends belong in the caption.

  fig1  landmarks on convergence x surprise x disruption, coloured by impact (3D)
  fig2  varimax loadings of the eleven metrics on the four dimensions
  fig3  surprise against convergence for every paper, landmarks marked
  fig4  problem-openers (Kedrick et al.) score low on convergence: a, distributions; b, AUCs on all four dimensions
  fig5  disruption (CD5) does not track novelty: a, Spearman rho with every other metric; b, CD5 by decile

Factor scores are rebuilt exactly as taxonomy_figures.py does (regression scores on within-year percentile ranks,
checked against the saved correlation matrix). Landmark percentiles come from taxonomy_figures' landmark_scores.csv;
AUCs and confidence intervals from analyze_factors' gap_opener_auc.csv.

    uv run python src/shaky_foundations/scripts/nature_figures.py configs/shaky_foundations/nature_figures.yaml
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
from matplotlib import colormaps
from matplotlib.colors import LinearSegmentedColormap, Normalize

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.figures import figure_path
from src.shaky_foundations.scripts.analyze_factors import add_derived
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "factors_dir", "measures_path", "landmark_scores_path", "factor_names", "measure_labels",
            "measure_order", "fig1", "fig3"]
MM = 1 / 25.4
INK, MUTED, GRID, LIGHT = "#0b0b0b", "#52514e", "#e6e5e1", "#c9c8c2"
BLUE, ORANGE, GREY, SKY = "#2a78d6", "#d9822b", "#8a8984", "#8cbcec"
DIVERGING = ["#2a78d6", "#f7f6f3", "#d0453a"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [config["measures_path"], config["landmark_scores_path"], Path(config["factors_dir"]) / "loadings.csv",
              Path(config["factors_dir"]) / "gap_opener_auc.csv"]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")


def style() -> None:
    plt.rcParams.update({
        "font.family": "Arial", "font.size": 6, "axes.labelsize": 6, "axes.titlesize": 6, "xtick.labelsize": 5.5,
        "ytick.labelsize": 5.5, "legend.fontsize": 5.5, "axes.linewidth": 0.5, "xtick.major.width": 0.5,
        "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2, "lines.linewidth": 0.75,
        "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "text.color": INK,
        "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42, "ps.fonttype": 42,
        "savefig.facecolor": "white", "figure.facecolor": "white", "legend.frameon": False})


def panel(ax, letter: str, x: float = -0.16, y: float = 1.04) -> None:
    ax.text(x, y, letter, transform=ax.transAxes, fontsize=8, fontweight="bold", va="bottom", ha="left")


def save(fig, out: Path, name: str, tight: bool = False) -> None:
    base = figure_path(out, name)
    kw = {"bbox_inches": "tight", "pad_inches": 0.03} if tight else {}
    fig.savefig(base.with_suffix(".pdf"), **kw)
    fig.savefig(base.with_suffix(".png"), dpi=600, **kw)
    plt.close(fig)
    print(f"  {base}.{{pdf,png}}")


def pct_ticks(ax, axis: str = "both") -> None:
    t, lab = [0, 0.25, 0.5, 0.75, 1], ["0", "25", "50", "75", "100"]
    if axis in ("x", "both"):
        ax.set_xticks(t, lab)
    if axis in ("y", "both"):
        ax.set_yticks(t, lab)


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
    names = config["factor_names"]

    # Same sample, transform and scores as taxonomy_figures.py.
    fdir = Path(config["factors_dir"])
    load = pl.read_csv(fdir / "loadings.csv")
    cols = load["measure"].to_list()
    if cols != load_config(fdir / "config.yaml")["measures"]:
        raise ValueError("FATAL: loadings.csv measures differ from the factor run's config")
    rot = load.drop("measure").to_numpy()
    k = rot.shape[1]
    raw = add_derived(pl.read_parquet(config["measures_path"]))
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()).drop_nulls(cols)
    if args.debug:
        df = df.sample(200_000, seed=0)
    df = df.with_columns([((pl.col(c).rank("average").over("year") - 0.5) / pl.col(c).count().over("year")).alias(c + "_pct")
                          for c in cols])
    x = df.select([c + "_pct" for c in cols]).to_numpy()
    corr = np.corrcoef(x, rowvar=False)
    if not args.debug and not np.allclose(corr, pl.read_csv(fdir / "spearman.csv").drop("measure").to_numpy(), atol=1e-6):
        raise ValueError("FATAL: rebuilt correlation matrix differs from the saved factor run")
    scores = ((x - x.mean(axis=0)) / x.std(axis=0)) @ np.linalg.solve(corr, rot)
    fcols = [f"F{i + 1}" for i in range(k)]
    df = df.with_columns([pl.Series(f, scores[:, i]) for i, f in enumerate(fcols)])
    df = df.with_columns([((pl.col(f).rank("average") - 0.5) / pl.len()).alias(f + "_pct") for f in fcols])
    print(f"papers: {df.height:,}")
    land = pl.read_csv(config["landmark_scores_path"])
    named = land.filter(pl.col("label").is_not_null() & (pl.col("label") != ""))
    log = [f"papers: {df.height:,}; landmarks: {land.height:,}; named: {named.height}"]

    # ---- Figure 1: 3D landmarks.
    c1 = config["fig1"]
    ax_cols = [c1["x"] + "_pct", c1["y"] + "_pct", c1["z"] + "_pct"]
    fig = plt.figure(figsize=(120 * MM, 92 * MM))
    ax = fig.add_axes([0.0, -0.04, 0.86, 1.1], projection="3d")
    ax.scatter(*[land[c] for c in ax_cols], s=1.2, color=LIGHT, alpha=0.6, linewidth=0, depthshade=False)
    cmap = colormaps["Blues"]
    norm = Normalize(*c1["color_range"])
    col = named[c1["color"] + "_pct"].to_numpy()
    for r in named.iter_rows(named=True):
        xs, ys, zs = (r[c] for c in ax_cols)
        ax.plot([xs, xs], [ys, ys], [0, zs], color=MUTED, lw=0.4)
    ax.scatter(*[named[c] for c in ax_cols], s=16, c=cmap(norm(np.clip(col, *c1["color_range"]))) * [1, 1, 1, 1],
               edgecolor=INK, linewidth=0.4, depthshade=False)
    for r in named.iter_rows(named=True):
        dx, dy, dz = c1.get("label_offsets", {}).get(r["label"], [0, 0, 0.04])
        ax.text(r[ax_cols[0]] + dx, r[ax_cols[1]] + dy, r[ax_cols[2]] + dz, r["label"], fontsize=5.5,
                ha="center", va="bottom")
    for setter, lab in zip([ax.set_xlabel, ax.set_ylabel, ax.set_zlabel], c1["labels"]):
        setter(lab, labelpad=-6)
    for a in [ax.xaxis, ax.yaxis, ax.zaxis]:
        a.set_pane_color((1, 1, 1, 0))
        a._axinfo["grid"].update(color=GRID, linewidth=0.4)
        a.line.set_linewidth(0.5)
    ax.set_xlim(0, 1), ax.set_ylim(0, 1), ax.set_zlim(0, 1)
    ax.set_xticks([0, 0.5, 1], ["0", "50", "100"]), ax.set_yticks([0, 0.5, 1], ["0", "50", "100"])
    ax.set_zticks([0, 0.5, 1], ["0", "50", "100"])
    ax.tick_params(pad=-3, labelsize=5)
    ax.view_init(*c1["view"])
    ax.set_box_aspect((1, 1, 0.8), zoom=1.0)
    cax = fig.add_axes([0.95, 0.3, 0.018, 0.4])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax)
    cb.set_ticks(c1["color_ticks"], labels=[f"{t * 100:g}" for t in c1["color_ticks"]])
    cb.set_label(c1["color_label"])
    cb.outline.set_linewidth(0.5)
    cb.ax.tick_params(width=0.5, length=2)
    save(fig, out, "fig1_landmarks_3d", tight=True)

    # ---- Figure 2: loadings.
    order = config["measure_order"]
    L = rot[[cols.index(m) for m in order]]
    fig, ax = plt.subplots(figsize=(120 * MM, 72 * MM))
    im = ax.imshow(L, cmap=LinearSegmentedColormap.from_list("div", DIVERGING), vmin=-1, vmax=1, aspect="auto")
    for i in range(L.shape[0]):
        for j in range(k):
            v = L[i, j]
            ax.text(j, i, f"{v:.2f}".replace("-", "−"), ha="center", va="center", fontsize=5.5,
                    fontweight="bold" if abs(v) >= 0.4 else "normal", color="white" if abs(v) >= 0.7 else INK)
    ev = (rot ** 2).sum(axis=0) / rot.shape[0]
    ax.set_xticks(range(k), [f"{n}\n{v:.0%} of variance" for n, v in zip(names, ev)])
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(order)), [config["measure_labels"][m] for m in order])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02, ticks=[-1, -0.5, 0, 0.5, 1])
    cb.ax.set_yticklabels(["−1", "−0.5", "0", "0.5", "1"])
    cb.set_label("Loading")
    cb.outline.set_linewidth(0.5)
    cb.ax.tick_params(width=0.5, length=2)
    fig.tight_layout(pad=0.4)
    save(fig, out, "fig2_loadings")

    # ---- Figure 3: surprise against convergence.
    c3 = config["fig3"]
    xc, yc = c3["x"] + "_pct", c3["y"] + "_pct"
    fig, ax = plt.subplots(figsize=(89 * MM, 80 * MM))
    ax.hexbin(df[xc], df[yc], gridsize=45, cmap=LinearSegmentedColormap.from_list("g", ["#ffffff", "#bdbcb6"]),
              mincnt=1, linewidths=0, rasterized=True)
    unl = land.filter(pl.col("label").is_null() | (pl.col("label") == ""))
    ax.scatter(unl[xc], unl[yc], s=1.5, color=BLUE, alpha=0.45, linewidth=0, zorder=2, rasterized=True,
               label=f"Landmark (top 0.01% cited in its year; n = {land.height:,})")
    ax.scatter(named[xc], named[yc], s=12, color=INK, edgecolor="white", linewidth=0.5, zorder=3, label="Named landmark")
    for r in named.iter_rows(named=True):
        dx, dy = c3.get("label_offsets", {}).get(r["label"], [3, 2])
        ax.annotate(r["label"], (r[xc], r[yc]), xytext=(dx, dy), textcoords="offset points", fontsize=5.5,
                    ha="right" if dx < 0 else "left", va="center", zorder=4)
    ax.axhline(0.5, color=MUTED, lw=0.4, ls=(0, (2, 2)), zorder=1)
    ax.axvline(0.5, color=MUTED, lw=0.4, ls=(0, (2, 2)), zorder=1)
    ax.set_xlim(0, 1), ax.set_ylim(0, 1)
    pct_ticks(ax)
    ax.set_xlabel(c3["xlabel"]), ax.set_ylabel(c3["ylabel"])
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=1, handletextpad=0.2, borderaxespad=0.2, markerscale=1.5)
    for (xq, yq, ha), txt in zip([(0.99, 0.01, "right"), (0.01, 0.01, "left")], c3["corner_notes"]):
        ax.text(xq, yq, txt, transform=ax.transAxes, fontsize=5, color=MUTED, ha=ha, va="bottom", style="italic")
    fig.tight_layout(pad=0.4)
    save(fig, out, "fig3_surprise_vs_convergence")
    rho = df.select(pl.corr(xc, yc, method="spearman")).item()
    log.append(f"fig3 spearman {c3['y']} vs {c3['x']}: {rho:.3f}")

    # ---- Figure 4: problem-openers.
    conv = config["fig4"]["factor"]
    kd = df.filter(pl.col("kedrick_class").is_not_null())
    groups = [("gap_opener", "Opened a problem", BLUE), ("novel_pair_non_opener", "New concept pair, did not open one", ORANGE),
              ("neither", "Neither", GREY)]
    fig, (a, b) = plt.subplots(1, 2, figsize=(183 * MM, 58 * MM), gridspec_kw={"width_ratios": [1.15, 1]})
    bins = np.linspace(0, 1, 21)
    for cls, lab, colr in groups:
        v = kd.filter(pl.col("kedrick_class") == cls)[conv + "_pct"].to_numpy()
        h, _ = np.histogram(v, bins=bins, density=True)
        a.stairs(h, bins, color=colr, lw=1.0, label=f"{lab} (n = {len(v):,})")
        a.axvline(np.median(v), color=colr, lw=0.5, ls=(0, (2, 2)))
        log.append(f"fig4 {cls}: n={len(v)}, median {conv} pct {np.median(v):.3f}")
    a.axhline(1, color=MUTED, lw=0.4, zorder=0)
    a.set_xlim(0, 1)
    a.set_ylim(0, None)
    pct_ticks(a, "x")
    a.set_xlabel(f"{names[int(conv[1:]) - 1]}, percentile")
    a.set_ylabel("Density (1 = uniform)")
    a.legend(loc="upper right", handlelength=1.2, frameon=True, facecolor="white", edgecolor="none", framealpha=1)
    panel(a, "a", x=-0.1)
    auc = pl.read_csv(fdir / "gap_opener_auc.csv")
    comps = [("gap_opener vs novel_pair_non_opener", "vs new concept pair, did not open one", ORANGE, -0.12),
             ("gap_opener vs neither", "vs neither", GREY, 0.12)]
    for comp, lab, colr, off in comps:
        s = auc.filter(pl.col("comparison") == comp).sort("factor")
        ypos = np.arange(k)[::-1] + off
        b.errorbar(s["auc"], ypos, xerr=[s["auc"] - s["ci_lo"], s["ci_hi"] - s["auc"]], fmt="o", ms=3.5, color=colr,
                   mec="white", mew=0.4, elinewidth=0.75, capsize=0, label=f"Problem-openers {lab}")
    b.axvline(0.5, color=MUTED, lw=0.5, ls=(0, (2, 2)))
    b.set_yticks(np.arange(k)[::-1], names)
    b.tick_params(axis="y", length=0)
    b.spines["left"].set_visible(False)
    b.set_xlim(0.3, 0.6)
    b.set_xlabel("Probability a problem-opener scores higher (AUC; 0.5 = no difference)")
    b.legend(loc="lower left", bbox_to_anchor=(0, 1.0), handletextpad=0.2, borderaxespad=0.2)
    panel(b, "b", x=-0.2)
    fig.tight_layout(pad=0.6, w_pad=2.5)
    save(fig, out, "fig4_problem_openers")

    # ---- Figure 5: disruption does not track novelty.
    c5 = config["fig5"]
    sp = pl.read_csv(fdir / "spearman.csv")
    r = dict(zip(sp["measure"], sp[c5["target"]]))
    others = sorted([m for m in cols if m != c5["target"]], key=lambda m: r[m])
    fig, (a, b) = plt.subplots(1, 2, figsize=(183 * MM, 62 * MM), gridspec_kw={"width_ratios": [1.1, 1]})
    yy = np.arange(len(others))
    colours = [BLUE if m in c5["novelty"] else (ORANGE if m in c5["volume"] else GREY) for m in others]
    a.hlines(yy, 0, [r[m] for m in others], color=colours, lw=1.2)
    a.scatter([r[m] for m in others], yy, color=colours, s=10, zorder=3, linewidth=0)
    for i, m in enumerate(others):
        a.text(r[m] + (0.03 if r[m] >= 0 else -0.03), i, f"{r[m]:.2f}".replace("-", "−"), va="center",
               ha="left" if r[m] >= 0 else "right", fontsize=5)
    a.axvline(0, color=INK, lw=0.5)
    a.set_yticks(yy, [config["measure_labels"][m] for m in others])
    a.tick_params(axis="y", length=0)
    a.spines["left"].set_visible(False)
    a.set_xlim(-0.4, 0.8)
    a.set_xlabel(f"Spearman correlation with the {config['measure_labels'][c5['target']].split(' (')[0].lower()}")
    panel(a, "a", x=-0.75)
    t = c5["target"] + "_pct"
    for m, colr, lab in c5["deciles"]:
        g = (df.with_columns(d=(pl.col(m + "_pct") * 10).floor().clip(0, 9) + 1).group_by("d")
             .agg(pl.col(t).mean()).sort("d"))
        b.plot(g["d"], g[t], color={"blue": BLUE, "sky": SKY, "orange": ORANGE, "grey": GREY}[colr], lw=1.0,
               marker="o", ms=2.5, mec="white", mew=0.3)
        b.text(10.25, g[t][-1], lab, va="center", fontsize=5.5)
        log.append(f"fig5 mean {t} by {m} decile: {[round(v, 3) for v in g[t]]}")
    b.axhline(0.5, color=MUTED, lw=0.4, ls=(0, (2, 2)))
    b.set_xlim(0.7, 10.3)
    b.set_xticks(range(1, 11))
    b.set_ylim(0.2, 0.8)
    b.set_yticks([0.2, 0.35, 0.5, 0.65, 0.8], ["20", "35", "50", "65", "80"])
    b.set_xlabel("Decile of each metric (within year)")
    b.set_ylabel("Mean disruption index, percentile")
    panel(b, "b", x=-0.14)
    fig.tight_layout(pad=0.4, w_pad=7)
    save(fig, out, "fig5_disruption_vs_novelty")

    (out / "summary.txt").write_text("\n".join(log) + "\n")
    print("\n".join(log))
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
