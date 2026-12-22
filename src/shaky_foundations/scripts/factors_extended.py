"""Add established measures to the published CS factor model: do they load on the four dimensions or form a new one?

Base: factors_v9 (eleven measures, CS 2010-2019, within-year percentile ranks, PCA + varimax). Extra measures
(config `extra`: name -> {path, column}) are joined by OpenAlex work id; the analysis uses papers with every
measure. For k = 4, 5, 6 (and the parallel-analysis k):
  - Tucker congruence of the four published factors, compared on the eleven original measures
    (the k factors matched one-to-one to the reference)
  - loadings of every measure, the factor each extra measure loads on most, and its communality
  - factors not matched to the published four ("new" factors) and what loads on them
Also: Spearman correlations (within-year ranks) of each extra measure with every original measure, and promax
factor correlations for k = 4 and the PA k.

Outputs (output_dir): summary.txt, fits.csv (one row per k), loadings.csv (k x measure), correlations.csv,
config.yaml. Figure: <run>_loadings.{png,pdf} (loadings for the PA k; optional config new_factor_names labels the unmatched factors).

    uv run python src/shaky_foundations/scripts/factors_extended.py configs/shaky_foundations/factors_extended.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import matplotlib
import numpy as np
import polars as pl
from scipy.optimize import linear_sum_assignment

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.figures import figure_path
from src.shaky_foundations.scripts.analyze_factors import varimax
from src.shaky_foundations.scripts.factor_robustness import congruence, pca_loadings, pct, promax
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "factors_dir", "factor_names", "extra", "labels", "ks",
            "parallel_n", "parallel_reps", "seed"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    paths = [config["measures_path"], Path(config["factors_dir"]) / "loadings.csv"] + [e["path"] for e in config["extra"].values()]
    for p in paths:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")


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
    load = pl.read_csv(Path(config["factors_dir"]) / "loadings.csv")
    base = load["measure"].to_list()
    ref = load.drop("measure").to_numpy()
    names = [config["factor_names"][f"F{i + 1}"] for i in range(ref.shape[1])]
    extra = list(config["extra"])
    cols = base + extra

    d = (pl.read_parquet(config["measures_path"])
         .filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null())
         .drop_nulls(base).with_columns(wid=pl.col("openalex_id").str.extract(r"W(\d+)$").cast(pl.Int64)))
    n0 = d.height
    for name, e in config["extra"].items():
        d = d.join(pl.read_parquet(e["path"]).select("wid", pl.col(e["column"]).alias(name)).unique("wid"),
                   on="wid", how="left")
    d = d.drop_nulls(cols)
    if args.debug:
        d = d.sample(200_000, seed=0)
    lines = [f"papers: {n0:,} in the published sample; {d.height:,} with every extra measure"]
    x = pct(d, cols)
    corr = np.corrcoef(x, rowvar=False)
    eig = np.sort(np.linalg.eigvalsh(corr))[::-1]
    sub = x[rng.choice(len(x), min(len(x), config["parallel_n"]), replace=False)]
    null = np.quantile([np.sort(np.linalg.eigvalsh(np.corrcoef(
        np.column_stack([rng.permutation(c) for c in sub.T]), rowvar=False)))[::-1]
        for _ in range(config["parallel_reps"])], 0.95, axis=0)
    pa_k = int(np.argmax(eig <= null)) if (eig <= null).any() else len(eig)
    lines.append("eigenvalues: " + " ".join(f"{v:.2f}" for v in eig[:8]) + f"\nnull 95%:    " + " ".join(f"{v:.2f}" for v in null[:8])
                 + f"\nparallel analysis keeps {pa_k}")

    crows = [{"extra": e, "measure": c, "rho": corr[cols.index(e), j]} for e in extra for j, c in enumerate(cols) if c != e]
    pl.DataFrame(crows).write_csv(out / "correlations.csv")
    for e in extra:
        top = sorted(((abs(corr[cols.index(e), j]), c, corr[cols.index(e), j]) for j, c in enumerate(cols) if c != e), reverse=True)[:4]
        lines.append(f"{e}: strongest correlations " + ", ".join(f"{c} {r:+.2f}" for _, c, r in top))

    fits, lrows, pa_load = [], [], None
    for k in sorted(set(config["ks"]) | {pa_k}):
        rot = varimax(pca_loadings(corr, k))
        sub_rot = rot[: len(base)]
        c = congruence(ref, sub_rot)
        r, s = linear_sum_assignment(-np.abs(c))
        order = list(s) + [j for j in range(k) if j not in s]
        a = rot[:, order] * np.r_[np.sign(c[r, s]), np.ones(k - len(s))]
        fnames = names + [f"New{j + 1}" for j in range(k - len(names))]
        for j in range(len(names), k):          # new factors: largest loading positive
            a[:, j] *= np.sign(a[np.argmax(np.abs(a[:, j])), j])
        row = {"k": k, "var": float((rot ** 2).sum() / len(cols)), **{f"cong_{n}": abs(c[r[i], s[i]]) for i, n in enumerate(names)}}
        for e in extra:
            i = cols.index(e)
            row[f"{e}_factor"] = fnames[int(np.argmax(np.abs(a[i])))]
            row[f"{e}_loading"] = a[i, int(np.argmax(np.abs(a[i])))]
            row[f"{e}_communality"] = float((a[i] ** 2).sum())
        fits.append(row)
        for i, m in enumerate(cols):
            lrows.append({"k": k, "measure": m, **{fn: a[i, j] for j, fn in enumerate(fnames)}})
        new_desc = "; ".join(f"{fnames[j]}: " + ", ".join(f"{cols[i]} {a[i, j]:+.2f}" for i in np.argsort(-np.abs(a[:, j]))[:3])
                             for j in range(len(names), k))
        lines.append(f"k={k}: var {row['var']:.2f}; congruence " + " ".join(f"{n} {row['cong_' + n]:.3f}" for n in names)
                     + " | " + " | ".join(f"{e} -> {row[e + '_factor']} ({row[e + '_loading']:+.2f}, h2 {row[e + '_communality']:.2f})" for e in extra)
                     + (f" | {new_desc}" if new_desc else ""))
        if k in (4, pa_k):
            pat, phi = promax(pca_loadings(corr, k))
            off = phi[np.triu_indices(k, 1)]
            lines.append(f"   promax factor correlations (k={k}): max |phi| {np.abs(off).max():.2f}")
        if k == pa_k:
            pa_load, pa_names = a, fnames
    pl.DataFrame(fits).write_csv(out / "fits.csv")
    pl.DataFrame(lrows, infer_schema_length=None).write_csv(out / "loadings.csv")
    text = "\n".join(lines)
    (out / "summary.txt").write_text(text)
    print(text)

    plt.rcParams.update({"font.family": "Arial", "font.size": 6, "pdf.fonttype": 42})
    fig, ax = plt.subplots(figsize=(110 / 25.4, 90 / 25.4))
    cmap = LinearSegmentedColormap.from_list("d", ["#2a78d6", "#f2f1ee", "#d9822b"])
    ax.imshow(pa_load, cmap=cmap, vmin=-1, vmax=1, aspect="auto")
    for i in range(pa_load.shape[0]):
        for j in range(pa_load.shape[1]):
            v = pa_load[i, j]
            ax.text(j, i, f"{v:.2f}".replace("0.", ".").replace("-.", "−."), ha="center", va="center", fontsize=5,
                    fontweight="bold" if abs(v) >= 0.4 else "normal")
    shown = [config.get("new_factor_names", {}).get(n, n) for n in pa_names]
    ax.set_xticks(range(len(pa_names)), shown, rotation=30, ha="right")
    ax.set_yticks(range(len(cols)), [config["labels"].get(c, c) for c in cols])
    ax.axhline(len(base) - 0.5, color="#0b0b0b", lw=0.6)
    ax.tick_params(length=0)
    fig.tight_layout()
    b = figure_path(out, "loadings")
    fig.savefig(b.with_suffix(".png"), dpi=300, bbox_inches="tight", pad_inches=0.03)
    fig.savefig(b.with_suffix(".pdf"), bbox_inches="tight", pad_inches=0.03)
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
