"""Camera-ready figures and landmark factor scores for the creativity-taxonomy report.

Rebuilds the factor-analysis sample exactly as analyze_factors.py does (within-year percentile ranks of the
same measures), checks the correlation matrix against the saved one, then:
  - Figure 1: varimax loadings, factors named by the variation / selection / retention reading
  - Figure 2: every paper's selection (F1) vs variation (F2) percentile, with landmark papers marked
  - landmark_scores.csv: landmark papers' percentiles on each factor and on the input measures
Figures go to the track figures folder (figures.py).

    uv run python src/shaky_foundations/scripts/taxonomy_figures.py configs/shaky_foundations/taxonomy_figures.yaml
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

from src.shaky_foundations.figures import figure_path
from src.shaky_foundations.scripts.analyze_factors import add_derived
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "factors_dir", "measures_path", "extra_measures_paths", "factor_names", "measure_labels",
            "measure_order"]
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e6e5e1"
DIVERGING = ["#2a78d6", "#f0efec", "#d0453a"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    if ("landmarks" in config) == ("landmark_rule" in config):
        raise ValueError("FATAL: give exactly one of 'landmarks' (a hand list) or 'landmark_rule' (most-cited share per year)")
    for f in ["loadings.csv", "spearman.csv", "config.yaml"]:
        if not (Path(config["factors_dir"]) / f).exists():
            raise FileNotFoundError(f"FATAL: {config['factors_dir']}/{f} missing; run analyze_factors_v3 first")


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

    fdir = Path(config["factors_dir"])
    load = pl.read_csv(fdir / "loadings.csv")
    cols = load["measure"].to_list()
    if cols != load_config(fdir / "config.yaml")["measures"]:
        raise ValueError("FATAL: loadings.csv measures differ from the factor run's config")
    rot = load.drop("measure").to_numpy()
    k = rot.shape[1]
    if len(config["factor_names"]) != k:
        raise ValueError(f"FATAL: {k} factors but {len(config['factor_names'])} names")

    # Same sample and transform as analyze_factors.py.
    raw = add_derived(pl.read_parquet(config["measures_path"]))
    for extra in config["extra_measures_paths"]:
        raw = raw.join(pl.read_parquet(extra), on="pid", how="left")
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()).drop_nulls(cols)
    df = df.with_columns([((pl.col(c).rank("average").over("year") - 0.5) / pl.col(c).count().over("year")).alias(c + "_pct")
                          for c in cols])
    x = df.select([c + "_pct" for c in cols]).to_numpy()
    corr = np.corrcoef(x, rowvar=False)
    saved = pl.read_csv(fdir / "spearman.csv").drop("measure").to_numpy()
    if not np.allclose(corr, saved, atol=1e-6):
        raise ValueError("FATAL: rebuilt correlation matrix differs from the saved factor run")
    z = (x - x.mean(axis=0)) / x.std(axis=0)
    scores = z @ np.linalg.solve(corr, rot)
    fcols = [f"F{i + 1}" for i in range(k)]
    df = df.with_columns([pl.Series(f, scores[:, i]) for i, f in enumerate(fcols)])
    df = df.with_columns([((pl.col(f).rank("average") - 0.5) / pl.len()).alias(f + "_pct") for f in fcols])

    # Landmarks: a hand list matched by title, or a rule (the most-cited `top_frac` of corpus papers in each
    # publication year by total citations to 2025, at least one per year), labelled where `labels` names them.
    if "landmark_rule" in config:
        rule = config["landmark_rule"]
        corp = pl.read_parquet(rule["corpus_papers_path"])
        if "canonical_pid" in corp.columns:
            corp = corp.filter(pl.col("pid") == pl.col("canonical_pid"))
        corp = corp.filter(pl.col("year").is_between(*rule["years"]))
        # A pre-ranked corpus extract (build_openalex_cs: top 1% of each year) carries each paper's rank `rk` and the
        # year's full size `n_year`; otherwise rank here within the file.
        pre = {"rk", "n_year"} <= set(corp.columns)
        top = (corp.with_columns(r=pl.col("rk") if pre else pl.col("cites_total_2025").rank("ordinal", descending=True).over("year"),
                                 k=((pl.col("n_year") if pre else pl.len().over("year")) * rule["top_frac"]).ceil())
               .filter(pl.col("r") <= pl.col("k")).select("pid", corpus_title="title"))
        labels = {t.lower().strip(): lab for t, lab in rule.get("labels", {}).items()}
        hits = df.join(top, on="pid", how="inner").with_columns(
            label=pl.col("corpus_title").str.to_lowercase().str.strip_chars().replace_strict(labels, default=""))
        # A title can match duplicate records (OpenAlex keeps preprint and published versions as separate works): only
        # the most-cited record carries the label; the others stay as unlabelled landmarks.
        hits = hits.with_columns(label=pl.when((pl.col("label") == "") | (
            pl.col("cites_total_2025").rank("ordinal", descending=True).over("label") == 1)).then("label").otherwise(pl.lit("")))
        lm = top
        print(f"landmark rule: {top.height} papers in the top {rule['top_frac']:.2%} of their year; {hits.height} in the factor sample")
        unused = set(labels) - set(hits["corpus_title"].str.to_lowercase().str.strip_chars())
        if unused:
            raise ValueError(f"FATAL: labels for papers not among the landmarks: {sorted(unused)}")
        offsets = {t.lower().strip(): v for t, v in rule.get("offsets", {}).items()}
        offsets = {labels[t]: v for t, v in offsets.items()}
        leaders = set(rule.get("leaders", []))   # labels drawn with a thin line to the dot
    else:
        lm = pl.DataFrame({"title": [l["title"] for l in config["landmarks"]], "label": [l["label"] for l in config["landmarks"]]})
        hits = df.with_columns(t=pl.col("title").str.to_lowercase().str.strip_chars()).join(
            lm.with_columns(t=pl.col("title").str.to_lowercase().str.strip_chars()).drop("title"), on="t", how="inner")
        # Generic titles ("Random Forests") can match several papers: keep the most-cited one per landmark.
        hits = hits.sort("cites_total_2025", descending=True).unique("label", keep="first", maintain_order=True)
        missing = set(lm["label"]) - set(hits["label"])
        if missing:
            print(f"note: landmarks not in the factor sample (no Fang F/E/G, CD or atoms): {sorted(missing)}")
        offsets = {l["label"]: l.get("offset", [4, 3]) for l in config["landmarks"]}
        leaders = {l["label"] for l in config["landmarks"] if l.get("leader")}   # thin line from label to dot
    land = hits.select(["label", "title", "year", "cites_total_2025"] + [f + "_pct" for f in fcols] + [c + "_pct" for c in cols]).sort("year")
    land.write_csv(out / "landmark_scores.csv")

    # Figure 1: loadings heatmap, measures grouped by the factor they load on.
    order = config["measure_order"]
    idx = [cols.index(m) for m in order]
    L = rot[idx]
    cmap = LinearSegmentedColormap.from_list("div", DIVERGING)
    fig, ax = plt.subplots(figsize=(6.6, 4.3), facecolor="white")
    ax.imshow(L, cmap=cmap, vmin=-1, vmax=1, aspect="auto")
    for i in range(L.shape[0]):
        for j in range(k):
            v = L[i, j]
            ax.text(j, i, f"{v:.2f}".replace("-", "−"), ha="center", va="center", fontsize=7.5,
                    color=INK, weight="bold" if abs(v) >= 0.4 else "normal")
    ax.set_xticks(range(k), [n.replace(" | ", "\n") for n in config["factor_names"]], fontsize=7.5)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(order)), [config["measure_labels"][m] for m in order], fontsize=7.5)
    ax.tick_params(length=0, colors=INK)
    for s in ax.spines.values():
        s.set_visible(False)
    ev = list((rot ** 2).sum(axis=0) / rot.shape[0])   # variance of each rotated factor (not the unrotated eigenvalue shares)
    for j, v in enumerate(ev):
        ax.text(j, len(order) - 0.35, f"{v:.0%} of variance", ha="center", va="top", fontsize=6.5, color=MUTED)
    fig.tight_layout()
    base = figure_path(out, "loadings")
    for ext, dpi in [("pdf", None), ("png", 300)]:
        fig.savefig(base.with_suffix(f".{ext}"), dpi=dpi, facecolor="white")
    plt.close(fig)

    # Figure 2: one factor against another for all papers, landmarks marked. Default selection (F1) vs variation (F2);
    # optional `scatter` config: {x, y, xlabel, ylabel, name, quadrants: [top-right, top-left, bottom-right, bottom-left]}.
    sc = config.get("scatter", {"x": "F2", "y": "F1", "name": "selection_vs_variation",
                                "xlabel": "Variation (F2): combinatorial novelty at publication, percentile",
                                "ylabel": "Selection (F1): later uptake of its ideas, percentile",
                                "quadrants": ["novel and selected", "selected, not novel", "novel, not selected", "neither"]})
    xc, yc = sc["x"] + "_pct", sc["y"] + "_pct"
    fig, ax = plt.subplots(figsize=(5.2, 4.4), facecolor="white")
    hb = ax.hexbin(df[xc], df[yc], gridsize=40, cmap=LinearSegmentedColormap.from_list("g", ["#ffffff", "#c9c8c2"]),
                   mincnt=1, linewidths=0)
    split = config.get("landmark_era_split")   # optional: landmarks before this year drawn hollow, with a legend
    groups = ([(hits.filter(pl.col("year") >= split), f"landmark, {split}+", True),
               (hits.filter(pl.col("year") < split), f"landmark, before {split}", False)] if split else [(hits, None, True)])
    minor = sc.get("unlabelled_landmarks")   # optional {size, alpha}: many landmarks -> unlabelled ones drawn small
    if minor:
        g = hits.filter(pl.col("label") == "")
        ax.scatter(g[xc], g[yc], s=minor["size"], color=DIVERGING[0], alpha=minor["alpha"], linewidth=0, zorder=2,
                   label=f"landmark ({hits.height:,})")
        groups = [(hits.filter(pl.col("label") != ""), "named landmark", True)]
        split = True   # draw the legend
    for g, lab, filled in groups:
        ax.scatter(g[xc], g[yc], s=26, color=(INK if minor else DIVERGING[0]) if filled else "white", zorder=3, label=lab,
                   edgecolor="white" if filled else DIVERGING[0], linewidth=0.8 if filled else 1.2)
    if split:
        ax.legend(loc="upper left", bbox_to_anchor=(0, 1.13), ncol=2, fontsize=6.5, frameon=False, handletextpad=0.3,
                  borderaxespad=0)
    for r in hits.iter_rows(named=True):
        if not r["label"]:
            continue
        dx, dy = offsets.get(r["label"], [4, 3])
        ax.annotate(r["label"], (r[xc], r[yc]), xytext=(dx, dy), textcoords="offset points", fontsize=6.5,
                    color=INK, ha="right" if dx < 0 else "left", va="center",
                    arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.5, "shrinkA": 1, "shrinkB": 3}
                    if r["label"] in leaders else None)
    ax.axhline(0.5, color=GRID, lw=0.8, zorder=1)
    ax.axvline(0.5, color=GRID, lw=0.8, zorder=1)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.06)
    ax.set_xlabel(sc["xlabel"], fontsize=7.5, color=INK)
    ax.set_ylabel(sc["ylabel"], fontsize=7.5, color=INK)
    ax.tick_params(labelsize=7, colors=MUTED, length=0)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]:
        ax.spines[s].set_color(GRID)
    # Quadrant captions sit inside each quadrant, clear of the landmark band at the top. Optional scatter
    # `quadrant_top_y` (axes fraction, default 0.56) moves the two upper captions.
    ty = sc.get("quadrant_top_y", 0.56)
    for (xq, yq), txt in zip([(0.98, ty), (0.02, ty), (0.98, 0.015), (0.02, 0.015)], sc["quadrants"]):
        ax.text(xq, yq, txt, transform=ax.transAxes, fontsize=6.5, color=MUTED, style="italic",
                ha="right" if xq > 0.5 else "left", va="bottom")
    fig.tight_layout()
    base = figure_path(out, sc["name"])
    for ext, dpi in [("pdf", None), ("png", 300)]:
        fig.savefig(base.with_suffix(f".{ext}"), dpi=dpi, facecolor="white")
    plt.close(fig)

    quad = df.select(hi1=pl.col(yc) >= 0.5, hi2=pl.col(xc) >= 0.5).group_by("hi1", "hi2").len()
    (out / "summary.txt").write_text(f"papers: {df.height:,}; landmarks found: {hits.height}/{lm.height}\n"
                                     f"{sc['y']} x {sc['x']} halves: {quad.sort('hi1', 'hi2').rows()}\n"
                                     f"Spearman {sc['y']} vs {sc['x']} scores: "
                                     f"{df.select(pl.corr(sc['y'], sc['x'], method='spearman')).item():.3f}\n")
    with pl.Config(tbl_rows=30, tbl_width_chars=200, float_precision=2):
        print((out / "summary.txt").read_text())
        print(land.select(["label", "year"] + [f + "_pct" for f in fcols]))
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
