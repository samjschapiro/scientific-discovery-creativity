"""How the factor structure, its relations and the raw citation measures change over time, and by field and era.

Uses the factor sample and published loadings of a factor run (factors_dir), rebuilt exactly as in analyze_factors.py.

Over time (publication-year bins, `bins`):
  - structure: factors fitted inside each bin (within-year percentiles, PCA + varimax, k factors), matched to the
    published factors by Tucker congruence (Hungarian, signs aligned)
  - relations: Spearman correlations of chosen measure pairs (within-year percentiles; bootstrap 95% CIs) and the
    promax factor correlations of the bin's own solution
  - raw levels: yearly mean of chosen citation-structure measures (raw values, 95% CI). Atom-based measures are
    left out of this panel: their raw levels move with the size of the prior corpus and with atom coverage.

By field and era (needs fields_path; skipped if missing): for every OpenAlex field x era with >= field_min_n papers,
measures re-ranked within field x year, the same pair correlations and the promax correlations.

Outputs (output_dir): bins.csv, raw_by_year.csv, fields_eras.csv, summary.txt. Figures (track figures folder):
<run>_structure, <run>_relations, <run>_raw, <run>_fields_eras.

    uv run python src/shaky_foundations/scripts/factor_trends.py configs/shaky_foundations/factor_trends.yaml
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

from src.shaky_foundations.figures import figure_path
from src.shaky_foundations.scripts.analyze_factors import add_derived, varimax
from src.shaky_foundations.scripts.factor_robustness import match, pca_loadings, pct, promax
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "extra_measures_paths", "factors_dir", "factor_names", "bins", "pairs",
            "raw_measures", "raw_labels", "fields_path", "field_min_n", "eras", "bootstrap_n", "seed"]
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e6e5e1"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]   # categorical slots 1-5, fixed order
MARKERS = ["o", "s", "^", "D", "v"]
PHI_PAIRS = [("Selection", "Variation"), ("Selection", "Consolidation"), ("Variation", "Dispersal")]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for f in ["loadings.csv", "spearman.csv"]:
        if not (Path(config["factors_dir"]) / f).exists():
            raise FileNotFoundError(f"FATAL: {config['factors_dir']}/{f} missing")


def solve(x: np.ndarray, base: np.ndarray, names: list[str]) -> dict:
    """Fit k factors on x, match to base; congruence per factor and promax correlations of matched factors."""
    k = base.shape[1]
    load = pca_loadings(np.corrcoef(x, rowvar=False), k)
    idx, cong = match(base, varimax(load))
    res = {f"cong_{n}": cong[j] for j, n in enumerate(names)}
    pat, phi = promax(load)
    pidx, _ = match(base, pat)
    sign = np.sign([(base[:, j] @ pat[:, pidx[j]]) for j in range(k)])
    for a, b in PHI_PAIRS:
        i, j = names.index(a), names.index(b)
        res[f"phi_{a[:3]}_{b[:3]}"] = sign[i] * sign[j] * phi[pidx[i], pidx[j]]
    return res


def phi_ci(x: np.ndarray, base: np.ndarray, names: list[str], boot: int, rng) -> dict:
    """Bootstrap 95% intervals of the promax factor correlations (rows resampled, factors refitted and rematched)."""
    draws = [solve(x[rng.integers(0, len(x), len(x))], base, names) for _ in range(boot)]
    res = {}
    for a, b in PHI_PAIRS:
        k = f"phi_{a[:3]}_{b[:3]}"
        res[k + "_lo"], res[k + "_hi"] = np.percentile([d[k] for d in draws], [2.5, 97.5])
    return res


def pair_corrs(x: np.ndarray, cols: list[str], pairs: list[list[str]], boot: int, rng) -> dict:
    res = {}
    n = len(x)
    draws = [rng.integers(0, n, n) for _ in range(boot)]
    for a, b in pairs:
        u, v = x[:, cols.index(a)], x[:, cols.index(b)]
        r = np.corrcoef(u, v)[0, 1]
        bs = np.array([np.corrcoef(u[d], v[d])[0, 1] for d in draws])
        res[f"{a}~{b}"], res[f"{a}~{b}_lo"], res[f"{a}~{b}_hi"] = r, *np.percentile(bs, [2.5, 97.5])
    return res


def style(ax):
    ax.tick_params(labelsize=7, colors=MUTED, length=0)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]:
        ax.spines[s].set_color(GRID)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def save(fig, out, name):
    b = figure_path(out, name)
    for ext, dpi in [("pdf", None), ("png", 300)]:
        fig.savefig(b.with_suffix(f".{ext}"), dpi=dpi, facecolor="white")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    rng = np.random.default_rng(config["seed"])

    fdir = Path(config["factors_dir"])
    loadings = pl.read_csv(fdir / "loadings.csv")
    cols = loadings["measure"].to_list()
    base = loadings.drop("measure").to_numpy()
    names = [config["factor_names"][f"F{i + 1}"] for i in range(base.shape[1])]
    labels = {f"{a}~{b}": lab for a, b, lab in config["pairs"]}
    pairs = [[a, b] for a, b, _ in config["pairs"]]

    raw = add_derived(pl.read_parquet(config["measures_path"]))
    for extra in config["extra_measures_paths"]:
        raw = raw.join(pl.read_parquet(extra).drop("n_pairs"), on="pid", how="left")
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()).drop_nulls(cols)
    if not np.allclose(np.corrcoef(pct(df, cols), rowvar=False),
                       pl.read_csv(fdir / "spearman.csv").drop("measure").to_numpy(), atol=1e-6):
        raise ValueError("FATAL: rebuilt correlation matrix differs from the saved factor run")

    # Over time.
    rows = []
    for lo, hi in config["bins"]:
        d = df.filter(pl.col("year").is_between(lo, hi))
        x = pct(d, cols)
        rows.append({"bin": f"{lo}–{hi}", "mid": (lo + hi) / 2, "n": d.height, **solve(x, base, names),
                     **phi_ci(x, base, names, config["bootstrap_n"], rng),
                     **pair_corrs(x, cols, pairs, config["bootstrap_n"], rng)})
    bins = pl.DataFrame(rows)
    bins.write_csv(out / "bins.csv")

    rawy = (df.group_by("year").agg([pl.len().alias("n")] + [e for m in config["raw_measures"] for e in
                                     (pl.col(m).mean().alias(m), (1.96 * pl.col(m).std() / pl.len().sqrt()).alias(m + "_ci"))])
            .sort("year"))
    rawy.write_csv(out / "raw_by_year.csv")

    # By field and era.
    fe = None
    if Path(config["fields_path"]).exists():
        fl = pl.read_parquet(config["fields_path"]).unique("openalex_id").select("openalex_id", "field")
        dff = df.join(fl, on="openalex_id", how="left")
        cover = dff["field"].is_not_null().mean()
        frows = []
        for lo, hi in config["eras"]:
            de = dff.filter(pl.col("year").is_between(lo, hi) & pl.col("field").is_not_null())
            for (field,), d in de.group_by("field"):
                if d.height < config["field_min_n"]:
                    continue
                x = pct(d, cols, groups=("field", "year"))
                frows.append({"field": field, "era": f"{lo}–{hi}", "n": d.height, **solve(x, base, names),
                              **pair_corrs(x, cols, pairs, config["bootstrap_n"], rng)})
        fe = pl.DataFrame(frows).sort("field", "era")
        fe.write_csv(out / "fields_eras.csv")

    # Figure: structure over time. Bins sit at equal spacing; n under each bin label.
    xs = np.arange(bins.height)
    ticks = [f"{b}\nn = {n:,}" for b, n in zip(bins["bin"], bins["n"])]
    fig, ax = plt.subplots(figsize=(5.4, 3.0), facecolor="white")
    for j, nme in enumerate(names):
        ax.plot(xs, bins[f"cong_{nme}"], color=SERIES[j], marker=MARKERS[j], ms=4.5, lw=2, label=nme)
    ax.set_ylim(0.85, 1.005)
    ax.axhline(0.95, color=MUTED, lw=0.8, ls=(0, (3, 3)))
    ax.text(xs[-1], 0.947, "0.95: same factor", fontsize=6.5, color=MUTED, va="top", ha="right")
    ax.set_xticks(xs, ticks, fontsize=6.5)
    ax.set_ylabel("Congruence with the published factor", fontsize=7.5, color=INK)
    ax.legend(fontsize=6.5, frameon=False, ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    style(ax)
    fig.tight_layout()
    save(fig, out, "structure")

    # Figure: relations over time (two panels, one shared x, each its own y).
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.0), facecolor="white")
    ax = axes[0]
    for j, (a, b) in enumerate(pairs):
        key = f"{a}~{b}"
        ax.fill_between(xs, bins[key + "_lo"], bins[key + "_hi"], color=SERIES[j], alpha=0.15, lw=0)
        ax.plot(xs, bins[key], color=SERIES[j], marker=MARKERS[j], ms=4, lw=2, label=labels[key])
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_title("Measure pairs (Spearman, within-year ranks)", fontsize=7.5, color=INK, loc="left")
    ax.legend(fontsize=6, frameon=False, loc="best")
    ax = axes[1]
    for j, (a, b) in enumerate(PHI_PAIRS):
        k = f"phi_{a[:3]}_{b[:3]}"
        ax.fill_between(xs, bins[k + "_lo"], bins[k + "_hi"], color=SERIES[j], alpha=0.15, lw=0)
        ax.plot(xs, bins[k], color=SERIES[j], marker=MARKERS[j], ms=4, lw=2,
                label=f"{a} – {b}")
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_title("Factor correlations (promax, fitted per bin)", fontsize=7.5, color=INK, loc="left")
    ax.legend(fontsize=6, frameon=False, loc="best")
    for ax in axes:
        ax.set_xticks(xs, bins["bin"], fontsize=6.5, rotation=30, ha="right")
        style(ax)
    fig.tight_layout()
    save(fig, out, "relations")

    # Figure: raw citation-structure levels by year (small multiples).
    ms = config["raw_measures"]
    fig, axes = plt.subplots(1, len(ms), figsize=(1.9 * len(ms), 2.4), facecolor="white")
    for ax, m in zip(np.atleast_1d(axes), ms):
        ax.fill_between(rawy["year"], rawy[m] - rawy[m + "_ci"], rawy[m] + rawy[m + "_ci"], color=SERIES[0], alpha=0.15, lw=0)
        ax.plot(rawy["year"], rawy[m], color=SERIES[0], lw=2)
        ax.set_title(config["raw_labels"][m], fontsize=7.5, color=INK, loc="left")
        ax.set_xticks([1990, 2000, 2010, 2019])
        style(ax)
    fig.tight_layout()
    save(fig, out, "raw")

    # Figure: fields x era (dot plot; hollow = earlier era).
    if fe is not None and fe.height:
        keep = fe.group_by("field").len().filter(pl.col("len") == len(config["eras"]))["field"].to_list()
        f2 = fe.filter(pl.col("field").is_in(keep))
        order = (f2.filter(pl.col("era") == f2["era"].max()).sort(f"{pairs[0][0]}~{pairs[0][1]}")["field"].to_list())
        # Two measure pairs (citations ~ adoption; the blind-variation signature) and two factor correlations.
        mp = [f"{a}~{b}" for a, b in pairs]
        panels = [(mp[0], labels[mp[0]] + "\n(Spearman)"), (mp[2], labels[mp[2]] + "\n(Spearman)"),
                  ("phi_Sel_Var", "Selection – Variation\n(promax φ)"), ("phi_Var_Dis", "Variation – Dispersal\n(promax φ)")]
        fig, axes = plt.subplots(1, len(panels), figsize=(7.6, 0.32 * len(order) + 1.2), sharey=True, facecolor="white")
        eras = [f"{lo}–{hi}" for lo, hi in config["eras"]]
        for ax, (col, title) in zip(axes, panels):
            for e, era in enumerate(eras):
                d = f2.filter(pl.col("era") == era)
                y = [order.index(f) for f in d["field"]]
                ax.scatter(d[col], y, s=22, zorder=3, label=era, color=SERIES[0] if e else "white",
                           edgecolor=SERIES[0], linewidth=1.2)
            for f in order:
                v = f2.filter(pl.col("field") == f).sort("era")[col].to_list()
                ax.plot(v, [order.index(f)] * len(v), color=GRID, lw=1.5, zorder=2)
            ax.axvline(0, color=MUTED, lw=0.8)
            ax.set_title(title, fontsize=7, color=INK, loc="left")
            style(ax)
            ax.grid(axis="x", color=GRID, lw=0.6)
            ax.grid(axis="y", visible=False)
        short = {"Biochemistry, Genetics and Molecular Biology": "Biochemistry, genetics,\nmolecular biology"}
        axes[0].set_yticks(range(len(order)), [short.get(f, f) for f in order], fontsize=7)
        h, l = axes[0].get_legend_handles_labels()
        fig.legend(h, l, fontsize=6.5, frameon=False, loc="upper right", ncol=len(eras), bbox_to_anchor=(1.0, 1.0))
        fig.tight_layout(rect=(0, 0, 1, 0.93))
        save(fig, out, "fields_eras")

    with pl.Config(tbl_rows=60, tbl_width_chars=250, float_precision=2, fmt_str_lengths=40):
        summ = (f"factor sample: {df.height:,}\n\nBY BIN\n{bins.select(['bin', 'n'] + [c for c in bins.columns if c.startswith(('cong_', 'phi_'))] + [f'{a}~{b}' for a, b in pairs])}\n\n"
                f"RAW BY YEAR\n{rawy.select(['year', 'n'] + ms)}\n")
        if fe is not None:
            summ += (f"\nFIELDS x ERA (field coverage {cover:.1%})\n"
                     f"{fe.select(['field', 'era', 'n', 'phi_Sel_Var', 'phi_Var_Dis'] + [f'{a}~{b}' for a, b in pairs])}\n")
    (out / "summary.txt").write_text(summ)
    print(summ + f"done -> {out}")


if __name__ == "__main__":
    main()
