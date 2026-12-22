"""Where do further established measures sit relative to the four dimensions, in every field?

Candidates (config `candidates`, e.g. context surprise, Uzzi atypicality, sleeping beauty, expert bridges) are added
to the ten-measure model one at a time and all together. Per field (random `sample_per_field` works 1993-2019,
within-field-year percentile ranks):
  - k = 4 and k = 5 varimax fits of the ten measures plus the candidate(s); the four factors are matched to the pooled
    four-dimension loadings (cross_field_rigor's pooled_loadings.csv; the candidate rows have target 0, so matching
    uses the ten original measures only). Reported: each candidate's loading on every factor, and the four factors'
    Tucker congruence with the pooled solution (does adding the measure change the four dimensions?).
  - Covariates (config `covariates`, e.g. log team size) are not factor indicators: their Spearman correlation with
    each work's four dimension scores (regression scores z @ R^-1 @ pooled loadings, R the field's correlation matrix
    of the ten measures).
Outputs: loadings.csv (field, model, k, measure, factor columns), congruence.csv, covariates.csv, summary.txt
(medians across fields).

    uv run python src/shaky_foundations/scripts/extra_measures.py configs/shaky_foundations/extra_measures.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.scripts.cross_field_rigor import rank_within, solve
from src.shaky_foundations.scripts.factor_robustness import congruence, match
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "fields_path", "extra_paths", "pooled_loadings_path", "fields", "years",
            "sample_per_field", "seed", "candidates", "covariates"]
DIMS = ["Disruption", "Surprise", "Impact", "Convergence"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [config["measures_path"], config["fields_path"], config["pooled_loadings_path"], *config["extra_paths"]]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")


def fit(x: np.ndarray, k: int, target: np.ndarray, n_base: int) -> tuple[np.ndarray, np.ndarray, list[int]]:
    """Fit k factors; match four of them to target on the first n_base rows. Returns (loadings with the matched four
    first in target order then the rest, congruence of the four, indices of unmatched factors)."""
    sol = solve(x, k)
    idx, _ = match(target, sol[:n_base])
    a = sol[:, idx]
    sign = np.sign(np.diag(congruence(target, a[:n_base])))
    a = a * sign
    cong = np.diag(congruence(target, a[:n_base]))
    rest = [j for j in range(k) if j not in idx]
    return np.column_stack([a, sol[:, rest]]) if rest else a, cong, rest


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

    pooled = pl.read_csv(config["pooled_loadings_path"])
    base = pooled["measure"].to_list()
    P = pooled.select(DIMS).to_numpy()
    cands = config["candidates"]          # {name: expression key}
    covs = config["covariates"]
    y0, y1 = config["years"]

    meas = (pl.scan_parquet(config["measures_path"])
            .select("wid", "cd5", "fang_f", "fang_g", "l_surprise", "l_emergence", "novel_pair_frac",
                    log_citers5=(pl.col("cites5").fill_null(0) + 1).log(), log_refs=(pl.col("nrefs") + 1).log()))
    for p in config["extra_paths"]:
        meas = meas.join(pl.scan_parquet(p).drop("yr", strict=False), on="wid", how="left")
    transforms = {"log_team": (pl.col("authors_count").clip(1, None)).log(),
                  "neg_uzzi_z10": -pl.col("uzzi_z10"), "log_sb": (pl.col("sb_B").clip(0, None) + 1).log()}
    adj = [f"{c}_adj" for c in config.get("adjust_for_refs", [])]
    need = {c: transforms.get(c, pl.col(c)) for c in [*cands, *covs, *config.get("adjust_for_refs", [])] if c not in adj}

    models = [(c, [c]) for c in cands] + ([("all", list(cands))] if len(cands) > 1 else [])
    load_rows, cong_rows, cov_rows = [], [], []
    for f in config["fields"]:
        d = (pl.scan_parquet(config["fields_path"]).filter((pl.col("field") == f) & pl.col("yr").is_between(y0, y1))
             .select("wid", "yr", "size_H0", "size_H1").join(meas, on="wid", how="inner")
             .with_columns(**{k: v for k, v in need.items()}).drop_nulls(base).collect())
        need_all = [*need, *[a for a in adj if a in [*cands, *covs]]]
        d = d.sample(min(d.height, config["sample_per_field"]), seed=config["seed"])
        # measures that scale with how many references a work has: percentile within year x reference-count bin
        for c in config.get("adjust_for_refs", []):
            d = d.with_columns(_rb=pl.col("log_refs").rank("dense").over("yr")).with_columns(
                _rb=(pl.col("_rb") * config.get("ref_bins", 20) // (pl.col("_rb").max().over("yr") + 1)))
            d = d.with_columns(**{f"{c}_adj": pl.col(c).rank("average").over(["yr", "_rb"]) / pl.col(c).count().over(["yr", "_rb"])}).drop("_rb")
        r = rank_within(d.select("yr", *base, *need_all), [*base, *need_all], ["yr"])
        for name, add in models:
            sub = r.select(*base, *add).drop_nulls()
            x = sub.to_numpy()
            for k in [4, 5, 6] if name == "all" else [4, 5]:
                L, cong, rest = fit(x, k, P, len(base))
                cols = DIMS + [f"extra{j + 1}" for j in range(k - 4)]
                for i, m in enumerate([*base, *add]):
                    load_rows.append({"field": f, "model": name, "k": k, "measure": m,
                                      **{c: float(L[i, j]) for j, c in enumerate(cols)}})
                cong_rows.append({"field": f, "model": name, "k": k, "n": sub.height,
                                  **{dname: float(cong[j]) for j, dname in enumerate(DIMS)}})
        # covariates vs regression scores
        z = r.select(base).to_numpy()
        z = (z - z.mean(0)) / z.std(0)
        R = np.corrcoef(z, rowvar=False)
        S = z @ np.linalg.solve(R, P)
        for c in covs:
            v = r[c].to_numpy()
            ok = ~np.isnan(v)
            rk = lambda a: np.argsort(np.argsort(a))
            for j, dname in enumerate(DIMS):
                cov_rows.append({"field": f, "covariate": c, "dimension": dname,
                                 "spearman": float(np.corrcoef(rk(v[ok]), rk(S[ok, j]))[0, 1])})
        print(f"  {f}: n={d.height}", flush=True)

    loads, congs, covd = pl.DataFrame(load_rows), pl.DataFrame(cong_rows), pl.DataFrame(cov_rows)
    loads.write_csv(out / "loadings.csv")
    congs.write_csv(out / "congruence.csv")
    covd.write_csv(out / "covariates.csv")

    lines = []
    for name, add in models:
        for k in sorted(loads.filter(pl.col("model") == name)["k"].unique()):
            sel = loads.filter((pl.col("model") == name) & (pl.col("k") == k))
            fac = [c for c in sel.columns if c in DIMS or c.startswith("extra")]
            fac = [c for c in fac if sel[c].null_count() < sel.height]
            lines.append(f"\n== {name}, k={k}: median loading across fields (candidate rows)")
            for m in add:
                row = sel.filter(pl.col("measure") == m).select(fac).median()
                lines.append(f"  {m:22s} " + "  ".join(f"{c}={row[c][0]:+.2f}" for c in fac))
            c = congs.filter((pl.col("model") == name) & (pl.col("k") == k)).select(DIMS)
            lines.append("  four-dimension congruence, min across fields: " +
                         "  ".join(f"{dn}={c[dn].min():.3f}" for dn in DIMS))
            if k > 4:
                ex = sel.filter(pl.col("measure").is_in(base)).select("measure", *[c for c in fac if c.startswith("extra")])
                med = ex.group_by("measure").median().sort("measure")
                lines.append("  extra factor(s), median loading of the original ten: " +
                             "; ".join(f"{r_['measure']}:" + ",".join(f"{r_[c]:+.2f}" for c in med.columns[1:])
                                       for r_ in med.iter_rows(named=True)))
    lines.append("\n== covariates: median Spearman with dimension scores across fields (min, max)")
    for c in covs:
        for dn in DIMS:
            s = covd.filter((pl.col("covariate") == c) & (pl.col("dimension") == dn))["spearman"]
            lines.append(f"  {c:12s} {dn:12s} {s.median():+.3f}  ({s.min():+.3f}, {s.max():+.3f})")
    txt = "\n".join(lines)
    (out / "summary.txt").write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
