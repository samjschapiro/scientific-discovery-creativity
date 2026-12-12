"""Do divergent and convergent recombination form separate factors?

Expands the ten factor measures with content measures of both kinds and refactors:
  divergent   remote_new_frac (new pairs between unconnected regions of the prior concept network),
              dsi and pm_distance (semantic spread), atypicality (-pmi_p10, Uzzi-style tail atypicality)
  convergent  expected_new_frac (new pairs whose concepts' prior neighbourhoods already overlapped: closing a gap
              the network implied), new_sim (semantic closeness of the new pairs), and, in the CS 2010-19 spec,
              Luo & Evans hole filling (size_H0, size_H1 from hole_fillers)
expected_new_frac + remote_new_frac = novel_pair_frac, which is therefore dropped (see build_convergence.py).

Specs (config `specs`): a name, a sample (all | cs_2010_2019) and a measure list. For each: within-year percentile
ranks, parallel analysis (column-shuffled 95th percentile), varimax with k = 4 .. max(k_keep, 5) factors; promax
factor correlations for k_keep; Tucker congruence of each factor with the published four (factors_v6, on the
measures they share).

Outputs (output_dir): loadings_<spec>_k<k>.csv, summary.txt. Figure (track figures folder): <run>_loadings
(the k_keep varimax loadings of each spec, side by side).

    uv run python src/shaky_foundations/scripts/divergent_convergent.py configs/shaky_foundations/divergent_convergent.yaml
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

from src.shaky_foundations import nature_style as st
from src.shaky_foundations.scripts.analyze_factors import add_derived, varimax
from src.shaky_foundations.scripts.factor_robustness import congruence, pca_loadings, pct, promax
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "extra_measures_paths", "convergence_path", "holes_papers_path",
            "factors_dir", "fields_path", "cs_field", "specs", "measure_labels", "parallel_n", "seed"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [config["measures_path"], config["convergence_path"], config["holes_papers_path"], config["fields_path"],
              Path(config["factors_dir"]) / "loadings.csv", *config["extra_measures_paths"]]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")
    for s in config["specs"]:
        if s["sample"] not in ("all", "cs_2010_2019"):
            raise ValueError(f"FATAL: unknown sample {s['sample']}")
        missing = set(s["measures"]) - set(config["measure_labels"])
        if missing:
            raise ValueError(f"FATAL: no label for {sorted(missing)}")


def parallel_threshold(x: np.ndarray, n: int, rng) -> np.ndarray:
    sims = [np.sort(np.linalg.eigvalsh(np.corrcoef(np.column_stack([rng.permutation(c) for c in x.T]),
                                                   rowvar=False)))[::-1] for _ in range(n)]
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

    base_l = pl.read_csv(Path(config["factors_dir"]) / "loadings.csv")
    base_cols = base_l["measure"].to_list()
    base = base_l.drop("measure").to_numpy()
    fnames = ["Selection", "Variation", "Dispersal", "Consolidation"]

    raw = add_derived(pl.read_parquet(config["measures_path"]))
    for extra in config["extra_measures_paths"]:
        raw = raw.join(pl.read_parquet(extra).drop("n_pairs"), on="pid", how="left")
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()
                    ).drop_nulls(base_cols)
    df = (df.join(pl.read_parquet(config["convergence_path"]).select(
              "pid", "expected_new_frac", "remote_new_frac", "new_sim", "new_lift"), on="pid", how="left")
          .with_columns(atypicality=-pl.col("pmi_p10"))
          .join(pl.read_parquet(config["holes_papers_path"]).select("pid", "size_H0", "size_H1"), on="pid", how="left")
          .join(pl.read_parquet(config["fields_path"]).unique("openalex_id").select("openalex_id", "field"),
                on="openalex_id", how="left"))
    for extra in config.get("extra_measure_files", []):   # optional per-paper measure tables keyed on pid
        df = df.join(pl.read_parquet(extra), on="pid", how="left")
    lab = config["measure_labels"]

    lines, fig_specs = [], []
    for spec in config["specs"]:
        cols = spec["measures"]
        d = df if spec["sample"] == "all" else df.filter(
            (pl.col("field") == config["cs_field"]) & pl.col("year").is_between(2010, 2019) & pl.col("size_H0").is_not_null())
        d = d.drop_nulls(cols)
        X = pct(d, cols)
        C = np.corrcoef(X, rowvar=False)
        eig = np.sort(np.linalg.eigvalsh(C))[::-1]
        thr = parallel_threshold(X, config["parallel_n"], rng)
        keep = int(np.argmax(eig <= thr)) if (eig <= thr).any() else len(eig)
        lines.append(f"=== {spec['name']} ({spec['sample']}, n = {d.height:,}, {len(cols)} measures)\n"
                     f"eigenvalues {np.round(eig[:8], 2).tolist()}\nparallel   {np.round(thr[:8], 2).tolist()}\n"
                     f"parallel analysis keeps {keep}")
        shared = [c for c in cols if c in base_cols]
        bsub = base[[base_cols.index(c) for c in shared]]
        for k in sorted(set(range(4, max(keep, 5) + 1))):
            L = varimax(pca_loadings(C, k))
            L = L * np.sign(L.sum(axis=0) + 1e-12)
            cg = congruence(bsub, L[[cols.index(c) for c in shared]])
            # Name each factor by its best-matching published factor (if congruence >= 0.85), else by top measures.
            names = []
            for j in range(k):
                i = int(np.abs(cg[:, j]).argmax())
                if abs(cg[i, j]) >= 0.85 and int(np.abs(cg[i]).argmax()) == j:
                    names.append(f"{fnames[i]} ({abs(cg[i, j]):.2f})")
                    if cg[i, j] < 0:
                        L[:, j] *= -1
                else:
                    top = np.argsort(-np.abs(L[:, j]))[:2]
                    nf = config.get("new_factor_names", {})
                    if cols[top[0]] in nf:   # named by its top-loading measure; sign fixed by the name's anchor
                        fname, anchor = nf[cols[top[0]]]
                        names.append(f"new: {fname}")
                        if L[cols.index(anchor), j] < 0:
                            L[:, j] *= -1
                    else:
                        names.append("new: " + " + ".join(lab[cols[t]] for t in top))
            ld = pl.DataFrame({"measure": cols, **{n: L[:, j] for j, n in enumerate(names)}})
            ld.write_csv(out / f"loadings_{spec['name']}_k{k}.csv")
            ss = (L ** 2).sum(axis=0) / len(cols)
            with pl.Config(tbl_rows=30, tbl_width_chars=260, float_precision=2, fmt_str_lengths=60):
                lines.append(f"--- varimax, k = {k} (variance explained {ss.sum():.0%})\n{ld}")
            if k == keep:
                P, phi = promax(pca_loadings(C, k))
                cv = congruence(L, P)                       # align promax factors to the varimax columns
                perm = np.abs(cv).argmax(axis=1)
                if len(set(perm)) < k:
                    raise ValueError("FATAL: promax and varimax factors do not match one-to-one")
                sg = np.sign(cv[np.arange(k), perm])
                phi = phi[np.ix_(perm, perm)] * np.outer(sg, sg)
                ph = pl.DataFrame({"factor": names, **{n: phi[:, j] for j, n in enumerate(names)}})
                ph.write_csv(out / f"phi_{spec['name']}_k{k}.csv")
                with pl.Config(tbl_width_chars=260, float_precision=2, fmt_str_lengths=60):
                    lines.append(f"promax factor correlations (k = {k}, aligned to the varimax factors):\n{ph}")
                fig_specs.append((spec["name"], cols, L, names, d.height))
    summ = "\n\n".join(lines) + "\n"
    (out / "summary.txt").write_text(summ)

    # Figure: loadings heat maps of the k_keep solutions.
    cmap = LinearSegmentedColormap.from_list("div", st.DIVERGING)
    titles = {sp["name"]: sp.get("title", sp["name"]) for sp in config["specs"]}
    widths = [len(f[3]) for f in fig_specs]
    fig, axes = plt.subplots(1, len(fig_specs), figsize=(st.DOUBLE, 120 * st.MM), layout="constrained",
                             gridspec_kw={"width_ratios": widths})
    axes = np.atleast_1d(axes)
    for ax, (name, cols, L, names, n) in zip(axes, fig_specs):
        order = np.lexsort((-np.abs(L).max(axis=1), np.abs(L).argmax(axis=1)))
        M = L[order]
        ax.imshow(M, cmap=cmap, vmin=-1, vmax=1, aspect="auto")
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                ax.text(j, i, f"{M[i, j]:.2f}".replace("-", "−"), ha="center", va="center", fontsize=5,
                        color="white" if abs(M[i, j]) > 0.6 else st.INK, fontweight="bold" if abs(M[i, j]) >= 0.4 else None)
        ax.set_yticks(range(len(cols)), [lab[cols[i]] for i in order], fontsize=5.5)
        ax.set_xticks(range(len(names)), [n.replace("new: ", "").replace(" (", "\n(") for n in names], fontsize=5)
        ax.xaxis.tick_top()
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title(f"{titles[name]} (n = {n:,})", fontsize=6.5, loc="left", pad=22)
    st.save(fig, out, "loadings")
    print(summ + f"done -> {out}")


if __name__ == "__main__":
    main()
