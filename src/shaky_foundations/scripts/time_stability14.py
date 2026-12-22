"""Over-time stability of the 14-metric, five-dimension model: congruence of period-specific fits with the pooled loadings.

For each period (e.g. 1993-2001, 2002-2010, 2011-2019): an equal-weight pool across fields (`pooled_n` works per field)
and each field separately (`field_n` works) are ranked within year, fitted with varimax k (as pooled14.py), aligned
to the pooled 14-metric loadings, and compared per dimension by Tucker congruence. Bootstrap CIs for the pooled fits.
Outputs: pooled_periods.csv (period, n, <dim>, <dim>_lo, <dim>_hi), field_periods.csv (field, period, n, <dim>),
summary.txt

    uv run python src/shaky_foundations/scripts/time_stability14.py configs/shaky_foundations/time_stability14.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.scripts.cross_field_rigor import align, rank_within, solve
from src.shaky_foundations.scripts.factor_robustness import congruence
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "metrics_path", "loadings_path", "fields", "periods", "field_n", "pooled_n", "n_boot", "seed"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config)
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for k in ["metrics_path", "loadings_path"]:
        if not Path(config[k]).exists():
            raise FileNotFoundError(f"FATAL: {config[k]} missing")
    out = Path(config["output_dir"])
    init_directory(out, overwrite=args.overwrite)
    shutil.copy(args.config, out / "config.yaml")
    rng = np.random.default_rng(config["seed"])

    lo = pl.read_csv(config["loadings_path"])
    mets = lo["measure"].to_list()
    names = [c for c in lo.columns if c != "measure"]
    P = lo.select(names).to_numpy()
    k = len(names)
    periods = [tuple(p) for p in config["periods"]]
    plabel = {p: f"{p[0]}-{p[1]}" for p in periods}

    xs = {p: {} for p in periods}
    for f in config["fields"]:
        d = pl.scan_parquet(config["metrics_path"]).filter(pl.col("field") == f).select("yr", *mets).collect()
        for p in periods:
            dp = d.filter(pl.col("yr").is_between(*p))
            if dp.height < 1000:
                print(f"  {f} {plabel[p]}: only {dp.height} works, skipped", flush=True)
                continue
            r = rank_within(dp, mets, ["yr"]).select(mets).to_numpy()
            xs[p][f] = r[rng.choice(len(r), min(len(r), config["field_n"]), replace=False)]
        print(f"  {f}: " + ", ".join(f"{plabel[p]} {len(xs[p].get(f, [])):,}" for p in periods), flush=True)

    def fit(x):
        L, _ = align(P, solve(x, k))
        return np.diag(congruence(P, L))

    prow, frow = [], []
    for p in periods:
        pool = np.vstack([x[rng.choice(len(x), min(len(x), config["pooled_n"]), replace=False)] for x in xs[p].values()])
        c = fit(pool)
        boot = np.array([fit(pool[rng.integers(0, len(pool), len(pool))]) for _ in range(config["n_boot"])])
        row = {"period": plabel[p], "n": len(pool)}
        for j, dn in enumerate(names):
            row |= {dn: float(c[j]), f"{dn}_lo": float(np.percentile(boot[:, j], 2.5)),
                    f"{dn}_hi": float(np.percentile(boot[:, j], 97.5))}
        prow.append(row)
        for f, x in xs[p].items():
            cf = fit(x)
            frow.append({"field": f, "period": plabel[p], "n": len(x), **{dn: float(cf[j]) for j, dn in enumerate(names)}})
        print(f"  {plabel[p]} done", flush=True)
    pp = pl.DataFrame(prow)
    fp = pl.DataFrame(frow)
    pp.write_csv(out / "pooled_periods.csv")
    fp.write_csv(out / "field_periods.csv")
    agg = fp.group_by("period").agg([pl.col(dn).min().alias(f"{dn}_min") for dn in names] +
                                    [pl.col(dn).median().alias(f"{dn}_med") for dn in names] +
                                    [(pl.col(dn) < 0.85).sum().alias(f"{dn}_n<.85") for dn in names]).sort("period")
    low = fp.filter(pl.any_horizontal([pl.col(dn) < 0.85 for dn in names[:4]])).sort("field", "period")
    txt = ["pooled fit per period, congruence with the 14-metric pooled loadings (95% bootstrap CI):",
           str(pp.with_columns(pl.col(pl.Float64).round(3))),
           "per field x period: min / median / count below .85:",
           str(agg.with_columns(pl.col(pl.Float64).round(3))),
           "field x period cells with a named dimension below .85:",
           str(low.with_columns(pl.col(pl.Float64).round(3)))]
    (out / "summary.txt").write_text("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    main()
