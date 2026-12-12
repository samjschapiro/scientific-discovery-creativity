"""Where does gap filling (Luo & Evans's persistent-homology "hole fillers") sit among the four factors?

Jerry Luo's labels (data/shaky_foundations/cs_hole_fillers_raw, copied from Midway3) cover OpenAlex computer
science, 2010-2019. For each year, holes are persistent-homology classes of the CS concept-embedding space: H0 (a
gap between concept clusters, closed by an edge of 2 concepts) and H1 (a loop, closed by a triangle of 3 concepts).
A work fills a hole if it was published that year and its OpenAlex concepts include every concept of the hole's
closing simplex. Hole size = death of the class, as a within-year percentile among all holes of that dimension.

Sample: factor-sample papers (factors_v6) with OpenAlex field = `cs_field` and year in `years`. Jerry's files list
only works that fill a hole (matched on the paper's OpenAlex ID or, failing that, the duplicate OpenAlex
record holding its Fang & Evans data), so a sample paper absent from them is counted as a non-filler; this assumes our
CS-field papers are in his CS corpus (his corpus list was not shared).

Per paper and dimension d in {H0, H1}:
  fills_Hd        fills at least one hole
  size_Hd         within-year death percentile of the largest hole it fills (0 if none), in [0, 1]
  n_Hd            number of holes filled (0 if none)

Analyses:
  1. coverage: share of the sample filling H0 / H1, by year
  2. Spearman correlation of each hole measure with the four factor scores and the ten measures (within-year
     percentiles, ranked inside the CS 2010-19 sample)
  3. factor deciles: share filling, and mean size among fillers, by decile of each factor
  4. extension: the ten measures plus size_Hd re-factored in the CS 2010-19 sample (parallel analysis; varimax with
     4 and 5 factors). Reports the hole measure's loadings and each factor's congruence with the published one.

Outputs (output_dir): papers.parquet (sample with hole measures), hole_sizes.parquet (pid, size_H0, size_H1), correlations.csv, deciles.csv, extension.csv,
summary.txt. Figure (track figures folder): <run>_deciles.

    uv run python src/shaky_foundations/scripts/hole_fillers.py configs/shaky_foundations/hole_fillers.yaml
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

from src.shaky_foundations import nature_style as st
from src.shaky_foundations.scripts.analyze_factors import add_derived, varimax
from src.shaky_foundations.scripts.factor_robustness import congruence, pca_loadings, pct
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "holes_per_work_path", "factor_papers_path", "measures_path", "extra_measures_paths",
            "factors_dir", "fields_path", "cs_field", "years", "factor_names", "measure_labels", "parallel_n", "seed"]
DIMS = ["H0", "H1"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [config["holes_per_work_path"], config["factor_papers_path"], config["measures_path"],
              config["fields_path"], Path(config["factors_dir"]) / "loadings.csv", *config["extra_measures_paths"]]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")


def hole_measures(path: str) -> pl.DataFrame:
    """One row per work: fills / size / count for H0 and H1."""
    hw = pl.read_parquet(path)
    out = None
    for d, name in enumerate(DIMS):
        h = hw.filter(pl.col("dimension") == d).select(
            "work_id", pl.lit(True).alias(f"fills_{name}"), (pl.col("max_death_pct_year") / 100).alias(f"size_{name}"),
            pl.col("n_holes_filled").alias(f"n_{name}"))
        out = h if out is None else out.join(h, on="work_id", how="full", coalesce=True)
    return out


def parallel_eigs(x: np.ndarray, n: int, rng) -> np.ndarray:
    """95th percentile of eigenvalues from column-shuffled data."""
    sims = []
    for _ in range(n):
        xs = np.column_stack([rng.permutation(c) for c in x.T])
        sims.append(np.sort(np.linalg.eigvalsh(np.corrcoef(xs, rowvar=False)))[::-1])
    return np.percentile(np.array(sims), 95, axis=0)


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
    st.apply()
    lo, hi = config["years"]

    # Factor sample with its ten measures (as factor_relations.py), factor scores and fields.
    loadings = pl.read_csv(Path(config["factors_dir"]) / "loadings.csv")
    cols = loadings["measure"].to_list()
    base = loadings.drop("measure").to_numpy()
    fnames = config["factor_names"]
    raw = add_derived(pl.read_parquet(config["measures_path"]))
    for extra in config["extra_measures_paths"]:
        raw = raw.join(pl.read_parquet(extra).drop("n_pairs"), on="pid", how="left")
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()).drop_nulls(cols)
    scores = pl.read_parquet(config["factor_papers_path"]).filter("in_factor_sample").select(["pid"] + fnames)
    df = df.join(scores, on="pid", how="inner")
    fields = pl.read_parquet(config["fields_path"]).unique("openalex_id").select("openalex_id", "field")
    df = df.join(fields, on="openalex_id", how="left")
    cs = df.filter((pl.col("field") == config["cs_field"]) & pl.col("year").is_between(lo, hi))

    holes = hole_measures(config["holes_per_work_path"])
    # Match on the paper's OpenAlex ID, else on the duplicate record that holds its Fang & Evans data (fang_id).
    hit = cs.join(holes, left_on="openalex_id", right_on="work_id", how="inner")
    alt = cs.join(hit.select("pid"), on="pid", how="anti").join(holes, left_on="fang_id", right_on="work_id", how="inner")
    print(f"hole labels matched: {hit.height:,} on openalex_id, {alt.height:,} more on the Fang & Evans record")
    cs = cs.join(pl.concat([hit, alt], how="diagonal_relaxed").select(["pid"] + [c for c in holes.columns if c != "work_id"]),
                 on="pid", how="left").with_columns(
        [pl.col(f"fills_{d}").fill_null(False) for d in DIMS] + [pl.col(f"size_{d}").fill_null(0.0) for d in DIMS]
        + [pl.col(f"n_{d}").fill_null(0) for d in DIMS])
    hcols = [f"{k}_{d}" for d in DIMS for k in ("fills", "size", "n")]
    cs.select(["pid", "openalex_id", "year", "title"] + fnames + hcols).write_parquet(out / "papers.parquet")
    cs.select("pid", "size_H0", "size_H1").write_parquet(out / "hole_sizes.parquet")   # extra measures for factor runs

    lines = [f"sample: factor-sample papers in {config['cs_field']}, {lo}-{hi}: {cs.height:,} "
             f"(of {df.filter(pl.col('year').is_between(lo, hi)).height:,} in those years)"]
    cov = cs.group_by("year").agg(n=pl.len(), H0=pl.col("fills_H0").mean(), H1=pl.col("fills_H1").mean()).sort("year")
    lines += [f"fills an H0 hole: {cs['fills_H0'].mean():.1%}; an H1 hole: {cs['fills_H1'].mean():.1%}; "
              f"either: {(cs['fills_H0'] | cs['fills_H1']).mean():.1%}", f"by year:\n{cov}"]

    # 2. Spearman correlations (within-year percentiles inside the CS sample).
    allc = fnames + cols + hcols
    P = pct(cs.with_columns([pl.col(c).cast(pl.Float64) for c in allc]), allc)
    R = np.corrcoef(P, rowvar=False)
    rows = []
    for j, h in enumerate(hcols):
        hj = allc.index(h)
        rows.append({"hole_measure": h, **{c: R[hj, allc.index(c)] for c in fnames + cols}})
    corr = pl.DataFrame(rows)
    corr.write_csv(out / "correlations.csv")
    with pl.Config(tbl_width_chars=250, float_precision=2, tbl_cols=30):
        lines.append(f"Spearman correlation (within-year ranks) of hole measures with factors and measures:\n{corr}")

    # 3. Factor deciles (deciles within the CS sample, of the within-year factor percentile).
    dec_rows = []
    fp = pct(cs, fnames)
    for i, f in enumerate(fnames):
        dec = np.minimum((fp[:, i] * 10).astype(int), 9) + 1
        for d in DIMS:
            fills = cs[f"fills_{d}"].to_numpy()
            size = cs[f"size_{d}"].to_numpy()
            for k in range(1, 11):
                m = dec == k
                n_f = fills[m].sum()
                p = fills[m].mean()
                dec_rows.append({"factor": f, "dim": d, "decile": k, "n": int(m.sum()), "share_filling": p,
                                 "share_lo": p - 1.96 * np.sqrt(p * (1 - p) / m.sum()),
                                 "share_hi": p + 1.96 * np.sqrt(p * (1 - p) / m.sum()),
                                 "mean_size_fillers": size[m & fills].mean() if n_f else np.nan})
    deciles = pl.DataFrame(dec_rows)
    deciles.write_csv(out / "deciles.csv")
    with pl.Config(tbl_rows=100, float_precision=3):
        lines.append("share filling, bottom vs top decile of each factor:\n" + str(
            deciles.filter(pl.col("decile").is_in([1, 10])).pivot(on="decile", index=["factor", "dim"],
                                                                  values="share_filling")))

    # 4. Extension factor analysis in the CS sample.
    ext_rows = []
    for h in ["size_H0", "size_H1"]:
        ecols = cols + [h]
        X = pct(cs, ecols)
        C = np.corrcoef(X, rowvar=False)
        eig = np.sort(np.linalg.eigvalsh(C))[::-1]
        thr = parallel_eigs(X, config["parallel_n"], rng)
        keep = int((eig > thr).sum())
        lines.append(f"[{h}] eigenvalues {np.round(eig[:6], 2).tolist()} vs parallel {np.round(thr[:6], 2).tolist()}: "
                     f"keep {keep}")
        for k in (4, 5):
            L = varimax(pca_loadings(C, k))
            cg = congruence(base, L[:-1])
            match = np.abs(cg).argmax(axis=1)
            sign = np.sign(cg[np.arange(4), match])
            new = sorted(set(range(k)) - set(match))
            row = {"hole_measure": h, "k": k, "parallel_keep": keep}
            for i, f in enumerate(fnames):
                row[f"cong_{f}"] = abs(cg[i, match[i]])
                row[f"load_{f}"] = sign[i] * L[-1, match[i]]
            row["load_new_factor"] = L[-1, new[0]] if new else np.nan
            row["new_factor_top"] = (", ".join(f"{ecols[j]} {L[j, new[0]]:+.2f}"
                                               for j in np.argsort(-np.abs(L[:, new[0]]))[:3]) if new else "")
            row["communality"] = float((L[-1] ** 2).sum())
            ext_rows.append(row)
    ext = pl.DataFrame(ext_rows)
    ext.write_csv(out / "extension.csv")
    with pl.Config(tbl_width_chars=250, float_precision=2, tbl_cols=30, fmt_str_lengths=80):
        lines.append(f"extension factor analysis (CS {lo}-{hi}):\n{ext}")

    # Figure: share filling an H1 / H0 hole by decile of each factor.
    fig, axes = plt.subplots(1, 2, figsize=(st.DOUBLE * 0.75, 58 * st.MM), layout="constrained", sharex=True)
    for ax, d in zip(axes, DIMS):
        for f in fnames:
            g = deciles.filter((pl.col("factor") == f) & (pl.col("dim") == d)).sort("decile")
            ax.fill_between(g["decile"], g["share_lo"] * 100, g["share_hi"] * 100, color=st.FACTOR_COLORS[f],
                            alpha=0.15, lw=0)
            ax.plot(g["decile"], g["share_filling"] * 100, color=st.FACTOR_COLORS[f], marker=st.FACTOR_MARKERS[f],
                    ms=2.8, lw=1.0, mec="white", mew=0.3, label=f)
        ax.axhline(cs[f"fills_{d}"].mean() * 100, color=st.MUTED, lw=0.5, ls=st.DASH, zorder=0)
        ax.set_title({"H0": "Fills a gap between concept clusters (H0)",
                      "H1": "Fills a loop in concept space (H1)"}[d], fontsize=6.5, loc="left")
        ax.set_xticks(range(1, 11))
        ax.set_xlabel("Factor decile")
        ax.set_ylim(bottom=0)
    axes[0].set_ylabel("Papers filling a hole (%)")
    axes[1].legend(loc="upper right", frameon=False, fontsize=6, title="Decile of", title_fontsize=6)
    st.panel_label(axes[0], "a")
    st.panel_label(axes[1], "b")
    st.save(fig, out, "deciles")

    summ = "\n\n".join(lines) + "\n"
    (out / "summary.txt").write_text(summ)
    print(summ + f"done -> {out}")


if __name__ == "__main__":
    main()
