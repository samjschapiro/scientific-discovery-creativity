"""Higher-order ("meta") factors of the Big Four, analogous to Stability and Plasticity above the Big Five.

The named factors are varimax components, uncorrelated by construction, so their regression scores cannot be factored
again. Three routes, all on within-field-year percentile ranks of the 14 metrics (equal-weight pool of `per_field`
works from each field):
  1. Scale scores (the Big Five route): unit-weighted mean of each factor's marker metrics (`scales`; a leading "-"
     reverses a metric), their correlation matrix, then two varimax components of it.
  2. Oblique first-order factors: promax k=5 on the 14 metrics, matched to the pooled varimax loadings; the factor
     correlation matrix (phi), then two varimax components of the four named factors' phi.
  3. Direct: two varimax components of the 14 metrics, with each named factor's congruence to them.
Per field: route 1 repeated in each field.

Outputs (output_dir): scale_corr.csv, meta_loadings.csv (routes 1-2), promax_phi.csv, direct_k2.csv,
field_scale_corr.csv, summary.txt

    PYTHONPATH=. uv run python src/big_four/scripts/meta_factors.py configs/big_four/meta_factors.yaml
"""
import argparse
import shutil
from pathlib import Path

import numpy as np
import polars as pl

from src.big_four.scripts.build_metrics14 import METRICS14
from src.big_four.scripts.cross_field_rigor import align, rank_within, solve
from src.big_four.scripts.factor_robustness import congruence, pca_loadings, promax
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "metrics_path", "pooled_loadings_path", "fields", "per_field", "seed", "scales"]


def scale_scores(x: np.ndarray, scales: dict) -> np.ndarray:
    cols = []
    for items in scales.values():
        parts = [(1 - x[:, METRICS14.index(m[1:])]) if m.startswith("-") else x[:, METRICS14.index(m)] for m in items]
        cols.append(np.mean(parts, axis=0))
    return np.column_stack(cols)


def two_components(corr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Two varimax components of a correlation matrix; columns ordered by variance, largest loading positive."""
    from src.big_four.scripts.factor_robustness import varimax
    val = np.sort(np.linalg.eigvalsh(corr))[::-1]
    L = varimax(pca_loadings(corr, 2))
    L = L[:, np.argsort(-(L ** 2).sum(0))]
    L *= np.sign(L[np.abs(L).argmax(0), range(2)])
    return L, val


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config)
    for k in REQUIRED:
        if k not in config:
            raise ValueError(f"FATAL: '{k}' is required in config")
    out = Path(config["output_dir"])
    init_directory(out, overwrite=args.overwrite)
    shutil.copy(args.config, out / "config.yaml")
    rng = np.random.default_rng(config["seed"])
    scales = config["scales"]
    names = list(scales)
    named = names[:4]

    xs = {}
    for f in config["fields"]:
        d = pl.scan_parquet(config["metrics_path"]).filter(pl.col("field") == f).select("yr", *METRICS14).collect()
        r = rank_within(d, METRICS14, ["yr"]).select(METRICS14).to_numpy()
        xs[f] = r[rng.choice(len(r), min(len(r), config["per_field"]), replace=False)]
        print(f"  {f}: {d.height:,} works", flush=True)
    x = np.vstack(list(xs.values()))
    txt = []

    # Route 1: scale scores.
    S = scale_scores(x, scales)
    R = np.corrcoef(S, rowvar=False)
    pl.DataFrame({"scale": names, **{n: R[:, j] for j, n in enumerate(names)}}).write_csv(out / "scale_corr.csv")
    L1, v1 = two_components(R[:4, :4])
    txt += ["Route 1, scale-score correlations (pooled):", pl.DataFrame({"scale": names, **{n: R[:, j].round(3) for j, n in enumerate(names)}}).__repr__(),
            f"eigenvalues (four named scales): {v1.round(3).tolist()}  -> two components explain {v1[:2].sum() / 4:.1%}"]

    # Route 2: promax phi.
    P = pl.read_csv(config["pooled_loadings_path"])
    target = P.select(names).to_numpy()
    corr14 = np.corrcoef(x, rowvar=False)
    pat, phi = promax(pca_loadings(corr14, len(names)))
    from src.big_four.scripts.factor_robustness import match
    m, _ = match(target, pat)
    sg = np.sign(np.diag(congruence(target, pat[:, m])))
    phi = phi[np.ix_(m, m)] * np.outer(sg, sg)
    pl.DataFrame({"factor": names, **{n: phi[:, j] for j, n in enumerate(names)}}).write_csv(out / "promax_phi.csv")
    L2, v2 = two_components(phi[:4, :4])
    txt += ["", "Route 2, promax factor correlations (phi):", pl.DataFrame({"factor": names, **{n: phi[:, j].round(3) for j, n in enumerate(names)}}).__repr__(),
            f"eigenvalues (four named): {v2.round(3).tolist()}  -> two components explain {v2[:2].sum() / 4:.1%}"]
    pl.DataFrame({"factor": named, "route1_meta1": L1[:, 0], "route1_meta2": L1[:, 1],
                  "route2_meta1": L2[:, 0], "route2_meta2": L2[:, 1]}).write_csv(out / "meta_loadings.csv")
    txt += ["", "Meta loadings (two varimax components of the four named factors):",
            pl.read_csv(out / "meta_loadings.csv").with_columns(pl.selectors.numeric().round(3)).__repr__()]

    # Route 3: direct k=2 on the 14 metrics.
    D = solve(x, 2)
    val14 = np.sort(np.linalg.eigvalsh(corr14))[::-1]
    cg = congruence(target, D)
    dk = pl.DataFrame({"measure": METRICS14, "k2_1": D[:, 0], "k2_2": D[:, 1]})
    dk.write_csv(out / "direct_k2.csv")
    txt += ["", f"Route 3, two components of the 14 metrics: explain {val14[:2].sum() / 14:.1%} (eigenvalues {val14[:6].round(2).tolist()})",
            dk.with_columns(pl.selectors.numeric().round(3)).__repr__(),
            "congruence of each named factor with the two components:",
            pl.DataFrame({"factor": names, "k2_1": cg[:, 0].round(3), "k2_2": cg[:, 1].round(3)}).__repr__()]

    # Per field, route 1.
    rows = []
    for f, xf in xs.items():
        Rf = np.corrcoef(scale_scores(xf, scales), rowvar=False)
        rows += [{"field": f, "a": names[i], "b": names[j], "r": Rf[i, j]} for i in range(len(names)) for j in range(i + 1, len(names))]
    fr = pl.DataFrame(rows)
    fr.write_csv(out / "field_scale_corr.csv")
    txt += ["", "Per-field scale correlations (min / median / max across fields):",
            fr.group_by("a", "b", maintain_order=True).agg(pl.col("r").min().round(3).alias("min"), pl.col("r").median().round(3).alias("median"),
                                                          pl.col("r").max().round(3).alias("max")).__repr__()]
    (out / "summary.txt").write_text("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    pl.Config.set_tbl_rows(30); pl.Config.set_tbl_cols(12)
    main()
