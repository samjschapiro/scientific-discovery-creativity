"""Does Disruption survive disruption-index variants without the mechanical pull of references and citations?

Refits the published CS factor model (factors_v9: eleven measures, within-year percentile ranks, PCA + varimax) with
CD5 replaced by each variant from build_oa_cs_disruption.py (Midway3):
  cd5_re   standard CD5, recomputed from counts (check: should reproduce the baseline)
  di_nok5  DI^nok: (n_i - n_j) / (n_i + n_j), no n_k (Bornmann et al. 2020; Leydesdorff, Tekles & Bornmann 2021)
  di5      DI_5: consolidating only if the citer cites >= 5 of the focal references (Bornmann et al. 2020)
  di5_nok  both
Every variant, and the baseline CD5, is fitted on the same papers: those with at least one citer in the five-year
window (DI^nok is undefined otherwise; CD5 is 0 there). The full-sample baseline is reported too.

Per variant: Spearman correlation with log references and log five-year citers; parallel-analysis k; four-factor
varimax loadings; Tucker congruence of each factor with the published solution; the Disruption loadings of the
variant, the generalization share, references and citers; and the same with five factors.

Outputs (output_dir): summary.csv, loadings.csv (variant x k x measure), config.yaml, summary.txt.

    uv run python src/shaky_foundations/scripts/disruption_variants.py configs/shaky_foundations/disruption_variants.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.scripts.analyze_factors import varimax
from src.shaky_foundations.scripts.factor_robustness import congruence, match, pca_loadings, pct
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "variants_path", "factors_dir", "factor_names", "variants",
            "parallel_n", "parallel_reps", "seed"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [config["measures_path"], config["variants_path"], Path(config["factors_dir"]) / "loadings.csv"]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")


def fit(x: np.ndarray, ref: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    rot = varimax(pca_loadings(np.corrcoef(x, rowvar=False), k))
    idx, cong = match(ref, rot)
    a = rot[:, idx]
    return a * np.sign(np.diag(congruence(ref, a))), cong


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
    cols = load["measure"].to_list()
    ref = load.drop("measure").to_numpy()
    names = [config["factor_names"][f"F{i + 1}"] for i in range(ref.shape[1])]
    k = ref.shape[1]
    di = cols.index("cd5")

    m = (pl.read_parquet(config["measures_path"])
         .filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null())
         .drop_nulls(cols)
         .with_columns(wid=pl.col("openalex_id").str.extract(r"W(\d+)$").cast(pl.Int64)))
    v = pl.read_parquet(config["variants_path"])
    d = m.join(v.select("wid", "n_cit", *config["variants"]), on="wid", how="left")
    print(f"papers {m.height:,}; matched to variants {d['n_cit'].is_not_null().sum():,}; "
          f"cd5 = cd5_re (|diff| < 1e-4): {((d['cd5'] - d['cd5_re']).abs() < 1e-4).mean():.4f}")
    if args.debug:
        d = d.sample(200_000, seed=0)

    def evaluate(df: pl.DataFrame, col: str, label: str, rows: list, lrows: list) -> None:
        use = [col if c == "cd5" else c for c in cols]
        x = pct(df, use)
        rho = np.corrcoef(x, rowvar=False)
        eig = np.sort(np.linalg.eigvalsh(rho))[::-1]
        sub = x[rng.choice(len(x), min(len(x), config["parallel_n"]), replace=False)]
        null = np.quantile([np.sort(np.linalg.eigvalsh(np.corrcoef(
            np.column_stack([rng.permutation(c) for c in sub.T]), rowvar=False)))[::-1]
            for _ in range(config["parallel_reps"])], 0.95, axis=0)
        pa_k = int(np.argmax(eig <= null)) if (eig <= null).any() else len(eig)
        r = {"variant": label, "n": df.height, "pa_k": pa_k, "eig4": eig[3], "eig5": eig[4],
             "rho_refs": rho[di, cols.index("log_refs")], "rho_citers": rho[di, cols.index("log_citers5")],
             "rho_fang_g": rho[di, cols.index("fang_g")]}
        for kk in (k, k + 1):
            a, cong = fit(x, ref, kk)
            for j, n in enumerate(names):
                r[f"k{kk}_cong_{n}"] = cong[j]
            for mname in ["cd5", "fang_g", "log_refs", "log_citers5"]:
                r[f"k{kk}_D_{mname}"] = a[cols.index(mname), 0]
            for i, c in enumerate(cols):
                lrows.append({"variant": label, "k": kk, "measure": c, **{n: a[i, j] for j, n in enumerate(names)}})
        rows.append(r)
        print(f"{label:28s} n={df.height:>9,} PA k={pa_k} rho(refs)={r['rho_refs']:+.2f} rho(citers)={r['rho_citers']:+.2f} | "
              f"k4 cong " + " ".join(f"{c:.3f}" for c in [r[f'k4_cong_{n}'] for n in names])
              + f" | D: index {r['k4_D_cd5']:+.2f} refs {r['k4_D_log_refs']:+.2f} citers {r['k4_D_log_citers5']:+.2f}"
              + f" | k5 D: index {r['k5_D_cd5']:+.2f} refs {r['k5_D_log_refs']:+.2f} cong {r['k5_cong_' + names[0]]:.3f}", flush=True)

    rows, lrows = [], []
    evaluate(d, "cd5", "CD5 (all papers)", rows, lrows)
    cited = d.filter(pl.col("n_cit") > 0)
    evaluate(cited, "cd5", "CD5 (cited papers)", rows, lrows)
    for col in config["variants"]:
        evaluate(cited.drop_nulls(col), col, f"{col} (cited papers)", rows, lrows)
    S = pl.DataFrame(rows)
    S.write_csv(out / "summary.csv")
    pl.DataFrame(lrows).write_csv(out / "loadings.csv")
    with pl.Config(tbl_rows=20, tbl_cols=40, tbl_width_chars=300, float_precision=3):
        (out / "summary.txt").write_text(str(S))
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
