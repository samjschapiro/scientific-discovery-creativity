"""How does the creativity factor structure differ across fields? (heterogeneity companion to factor_robustness)

Groups are OpenAlex primary-topic fields (and, inside Computer Science, subfields) with at least min_n papers.
Within each group, measures are re-ranked within group x year, then:
  - dimensionality: Horn's parallel analysis (components above the 95th percentile of shuffled-data eigenvalues)
  - recovery: a k-factor varimax solution; for each global factor, the group factor with the highest |Tucker
    congruence| and that congruence. Two global factors whose best match is the same group factor (both >= the
    merge threshold) are reported as merged, e.g. selection and consolidation fusing into one factor.
  - relations: promax factor correlations between the matched factors
  - key pairwise Spearman correlations (config `pairs`)
  - levels: the group's mean percentile on each GLOBAL factor score (global model, ranks within year over the
    whole sample), with bootstrap 95% CIs. Levels compare fields on one yardstick; the yardstick (a concept
    space fit mostly on computer-science atoms) can itself favour some fields, so read levels with care.

Outputs (output_dir): groups.csv (one row per group), loadings_long.csv, levels.csv, summary.txt.
Figures: data/shaky_foundations/figures/<run>_{recovery,pairs,levels}.{png,pdf}

    uv run python src/shaky_foundations/scripts/factor_heterogeneity.py configs/shaky_foundations/factor_heterogeneity.yaml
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
from src.shaky_foundations.scripts.analyze_factors import add_derived, varimax
from src.shaky_foundations.scripts.factor_robustness import congruence, pca_loadings, pct, promax
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "extra_measures_paths", "fields_path", "baseline_loadings", "measures",
            "factor_names", "measure_labels", "k", "min_n", "cs_field", "merge_threshold", "parallel_reps",
            "bootstrap_n", "pairs", "seed"]
INK, MUTED, GRID, ACCENT = "#0b0b0b", "#52514e", "#e6e5e1", "#257de0"


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [config["measures_path"], config["fields_path"], config["baseline_loadings"], *config["extra_measures_paths"]]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")
    for a, b in config["pairs"]:
        if a not in config["measures"] or b not in config["measures"]:
            raise ValueError(f"FATAL: pair ({a}, {b}) uses a measure outside `measures`")


def parallel_k(x: np.ndarray, reps: int, rng) -> tuple[int, np.ndarray]:
    ev = np.sort(np.linalg.eigvalsh(np.corrcoef(x, rowvar=False)))[::-1]
    null = [np.sort(np.linalg.eigvalsh(np.corrcoef(np.column_stack([rng.permutation(c) for c in x.T]), rowvar=False)))[::-1]
            for _ in range(reps)]
    above = ev > np.quantile(np.array(null), 0.95, axis=0)
    return (int(np.argmin(above)) if not above.all() else len(ev)), ev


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
    rng = np.random.default_rng(config["seed"])
    cols, k = config["measures"], config["k"]
    fn = [config["factor_names"][f"F{i + 1}"] for i in range(k)]
    base = pl.read_csv(config["baseline_loadings"])
    if base["measure"].to_list() != cols:
        raise ValueError("FATAL: baseline loadings measures differ from config measures")
    base = base.drop("measure").to_numpy()

    raw = add_derived(pl.read_parquet(config["measures_path"]))
    for extra in config["extra_measures_paths"]:
        raw = raw.join(pl.read_parquet(extra).drop("n_pairs"), on="pid", how="left")
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()).drop_nulls(cols)
    fields = pl.read_parquet(config["fields_path"]).unique("openalex_id")
    df = df.join(fields, on="openalex_id", how="left")
    cover = df["field"].is_not_null().mean()
    if args.debug:
        df = df.sample(n=min(30000, df.height), seed=config["seed"])

    # Global model on the full sample (ranks within year): the yardstick for levels.
    xg = pct(df, cols)
    cg = np.corrcoef(xg, rowvar=False)
    lg = varimax(pca_loadings(cg, k))
    sign = np.sign(np.diag(congruence(base, lg)))
    if not np.all(np.abs(np.diag(congruence(base, lg))) > 0.999) and not args.debug:
        raise ValueError("FATAL: global re-run does not reproduce baseline loadings (factor order or sample changed)")
    lg = lg * sign
    sg = ((xg - xg.mean(0)) / xg.std(0)) @ np.linalg.solve(cg, lg)
    sg_pct = (np.argsort(np.argsort(sg, axis=0), axis=0) + 0.5) / len(sg)
    df = df.with_columns([pl.Series(f"lvl_{f}", sg_pct[:, j]) for j, f in enumerate(fn)])

    groups = [("all", "all papers", df)]
    big = df.filter(pl.col("field").is_not_null()).group_by("field").len().filter(pl.col("len") >= config["min_n"])
    for f in big.sort("len", descending=True)["field"]:
        groups.append(("field", f, df.filter(pl.col("field") == f)))
    cs = df.filter(pl.col("field") == config["cs_field"])
    for s in cs.group_by("subfield").len().filter(pl.col("len") >= config["min_n"]).sort("len", descending=True)["subfield"]:
        groups.append(("cs subfield", s, cs.filter(pl.col("subfield") == s)))

    rows, long_rows, lvl_rows = [], [], []
    for level, name, g in groups:
        x = pct(g, cols)
        c = np.corrcoef(x, rowvar=False)
        kk, ev = parallel_k(x, config["parallel_reps"], rng)
        L = varimax(pca_loadings(c, k))
        cong = congruence(base, L)
        best = np.abs(cong).argmax(axis=1)
        bestc = np.abs(cong).max(axis=1)
        sgn = np.sign(cong[np.arange(k), best])
        merged = sorted({f"{fn[i]}+{fn[j]}" for i in range(k) for j in range(i + 1, k)
                         if best[i] == best[j] and min(bestc[i], bestc[j]) >= config["merge_threshold"]})
        P, phi = promax(pca_loadings(c, k))
        pc = congruence(base, P)
        pb = np.abs(pc).argmax(axis=1)
        ps = np.sign(pc[np.arange(k), pb])
        row = {"level": level, "group": name, "n": g.height, "parallel_k": kk, "eig5": float(ev[4]),
               "merged": "; ".join(merged)}
        for j, f in enumerate(fn):
            row[f"cong_{f}"] = bestc[j]
        for i, j in [(0, 1), (0, 3), (2, 3), (1, 2)]:
            if len(set(pb[[i, j]])) == 2:
                row[f"phi_{fn[i]}_{fn[j]}"] = ps[i] * ps[j] * phi[pb[i], pb[j]]
        for a, b in config["pairs"]:
            row[f"r_{a}~{b}"] = c[cols.index(a), cols.index(b)]
        rows.append(row)
        for j, f in enumerate(fn):
            for m_i, m in enumerate(cols):
                long_rows.append({"level": level, "group": name, "factor": f, "measure": m,
                                  "loading": sgn[j] * L[m_i, best[j]], "congruence": bestc[j]})
        lv = g.select([f"lvl_{f}" for f in fn]).to_numpy()
        boots = np.array([lv[rng.integers(0, len(lv), len(lv))].mean(0) for _ in range(config["bootstrap_n"])])
        for j, f in enumerate(fn):
            lvl_rows.append({"level": level, "group": name, "n": g.height, "factor": f, "mean_pct": lv[:, j].mean(),
                             "ci_lo": np.quantile(boots[:, j], 0.025), "ci_hi": np.quantile(boots[:, j], 0.975)})
        print(f"{level:<12} {name[:38]:<38} n={g.height:>6,} k={kk} " + " ".join(f"{f[:3]} {bestc[j]:.2f}" for j, f in enumerate(fn))
              + (f"  merged: {row['merged']}" if merged else ""))

    res = pl.DataFrame(rows, infer_schema_length=None)
    res.write_csv(out / "groups.csv")
    pl.DataFrame(long_rows).write_csv(out / "loadings_long.csv")
    lvl = pl.DataFrame(lvl_rows)
    lvl.write_csv(out / "levels.csv")
    plt.rcParams.update({"pdf.fonttype": 42, "font.family": "DejaVu Sans"})

    def save(fig, name):
        b = figure_path(out, name)
        for ext, dpi in [("pdf", None), ("png", 300)]:
            fig.savefig(b.with_suffix(f".{ext}"), dpi=dpi, facecolor="white")
        plt.close(fig)

    def label(r):
        return f"{r['group']}  ({r['n']:,})"

    # Figure 1: recovery of each global factor in each group.
    show = res.filter(pl.col("level") != "all")
    m = show.select([f"cong_{f}" for f in fn]).to_numpy()
    cmap = LinearSegmentedColormap.from_list("seq", ["#d0453a", "#f2e7c9", "#f0efec", "#84b9f3", "#1b64be"])
    fig, ax = plt.subplots(figsize=(7.4, 0.26 * len(show) + 1.3), facecolor="white")
    ax.imshow(m, cmap=cmap, vmin=0.6, vmax=1.0, aspect="auto")
    merged_by_row = show["merged"].to_list()
    for i in range(m.shape[0]):
        for j in range(k):
            star = "*" if fn[j] in merged_by_row[i] else ""
            ax.text(j, i, f"{m[i, j]:.2f}{star}", ha="center", va="center", fontsize=6.5, color=INK,
                    weight="bold" if m[i, j] < 0.85 else "normal")
    ax.set_xticks(range(k), fn, fontsize=7.5)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(show)), [f"{label(r)}   k={r['parallel_k']}" for r in show.iter_rows(named=True)], fontsize=6.8)
    lv_ = show["level"].to_list()
    for i in range(1, len(lv_)):
        if lv_[i] != lv_[i - 1]:
            ax.axhline(i - 0.5, color="white", lw=3)
    ax.tick_params(length=0, colors=INK)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.tight_layout()
    save(fig, "recovery")

    # Figure 2: key pairwise correlations by group (one panel per pair), global value as a reference line.
    pairs = config["pairs"]
    labs = config["measure_labels"]
    fig, axes = plt.subplots(1, len(pairs), figsize=(2.0 * len(pairs) + 2.2, 0.22 * len(show) + 1.4), sharey=True,
                             facecolor="white")
    allrow = res.filter(pl.col("level") == "all").row(0, named=True)
    y = np.arange(len(show))[::-1]
    for ax, (a, b) in zip(axes, pairs):
        v = show[f"r_{a}~{b}"].to_numpy()
        ax.axvline(allrow[f"r_{a}~{b}"], color=MUTED, lw=0.8, ls="--")
        ax.axvline(0, color=GRID, lw=0.8)
        ax.scatter(v, y, s=16, color=ACCENT, edgecolor="white", linewidth=0.6, zorder=3)
        ax.set_title(f"{labs[a]}\nvs {labs[b]}", fontsize=6.8, color=INK)
        ax.tick_params(labelsize=6.5, colors=MUTED, length=0)
        ax.grid(axis="x", color=GRID, lw=0.5)
        for s in ["top", "right", "left"]:
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
    axes[0].set_yticks(y, [label(r) for r in show.iter_rows(named=True)], fontsize=6.5)
    fig.tight_layout()
    save(fig, "pairs")

    # Figure 3: levels on the global factors by field (fields only).
    lf = lvl.filter(pl.col("level") == "field")
    order = res.filter(pl.col("level") == "field")["group"].to_list()
    fig, axes = plt.subplots(1, k, figsize=(2.0 * k + 2.4, 0.24 * len(order) + 1.4), sharey=True, facecolor="white")
    y = np.arange(len(order))[::-1]
    for ax, f in zip(axes, fn):
        d = lf.filter(pl.col("factor") == f)
        d = pl.DataFrame({"group": order}).join(d, on="group", how="left")
        ax.axvline(0.5, color=MUTED, lw=0.8, ls="--")
        ax.hlines(y, d["ci_lo"], d["ci_hi"], color=ACCENT, lw=1.2)
        ax.scatter(d["mean_pct"], y, s=16, color=ACCENT, edgecolor="white", linewidth=0.6, zorder=3)
        ax.set_title(f, fontsize=7.5, color=INK)
        ax.tick_params(labelsize=6.5, colors=MUTED, length=0)
        ax.grid(axis="x", color=GRID, lw=0.5)
        for s in ["top", "right", "left"]:
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
    fields_n = dict(zip(res["group"], res["n"]))
    axes[0].set_yticks(y, [f"{g}  ({fields_n[g]:,})" for g in order], fontsize=6.5)
    fig.supxlabel("mean percentile on the global factor (0.5 = sample average)", fontsize=7, color=MUTED)
    fig.tight_layout()
    save(fig, "levels")

    with pl.Config(tbl_rows=80, tbl_cols=40, tbl_width_chars=320, float_precision=2, fmt_str_lengths=40):
        summ = f"field coverage of sample: {cover:.1%}\n{res}\n"
    (out / "summary.txt").write_text(summ)
    print(summ + f"done -> {out}")


if __name__ == "__main__":
    main()
