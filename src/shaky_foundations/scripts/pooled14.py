"""Pooled four-dimension loadings of the 14 metrics, and each field's congruence with them (19 fields, 1993-2019).

As cross_field_rigor.py, on metrics14.parquet: within-field-year percentile ranks; reference = varimax k=4 on an
equal-weight pool (`pooled_n` random works per field); its columns matched and sign-aligned to the ten-metric pooled
loadings (on the ten shared metrics) so dimension names and signs carry over. Each field: varimax k=4 on `field_n`
works, aligned to the 14-metric pooled loadings; Tucker congruence per dimension with a bootstrap 95% CI.
Outputs: pooled_loadings.csv (measure, Disruption, Surprise, Impact, Convergence; 14 rows), field_loadings.csv,
field_summary.csv (field, n, <dim>, <dim>_lo, <dim>_hi), summary.txt

    uv run python src/shaky_foundations/scripts/pooled14.py configs/shaky_foundations/pooled14.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.scripts.build_metrics14 import METRICS14
from src.shaky_foundations.scripts.cross_field_rigor import align, rank_within, solve
from src.shaky_foundations.scripts.factor_robustness import congruence, match
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "metrics_path", "reference_loadings_path", "fields", "field_n", "pooled_n", "n_boot", "seed"]
DIMS = ["Disruption", "Surprise", "Impact", "Convergence"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config)
    for k in REQUIRED:
        if k not in config:
            raise ValueError(f"FATAL: '{k}' is required in config")
    for k in ["metrics_path", "reference_loadings_path"]:
        if not Path(config[k]).exists():
            raise FileNotFoundError(f"FATAL: {config[k]} missing")
    out = Path(config["output_dir"])
    init_directory(out, overwrite=args.overwrite)
    shutil.copy(args.config, out / "config.yaml")
    rng = np.random.default_rng(config["seed"])

    METRICS = config.get("metrics", METRICS14)
    ref = pl.read_csv(config["reference_loadings_path"])
    base = ref["measure"].to_list()
    if METRICS[:len(base)] != base:
        raise ValueError(f"FATAL: reference measures {base} are not the first rows of {METRICS}")
    target = np.vstack([ref.select(DIMS).to_numpy(), np.zeros((len(METRICS) - len(base), 4))])

    xs = {}
    for f in config["fields"]:
        d = pl.scan_parquet(config["metrics_path"]).filter(pl.col("field") == f).select("yr", *METRICS).collect()
        r = rank_within(d, METRICS, ["yr"]).select(METRICS).to_numpy()
        xs[f] = r[rng.choice(len(r), min(len(r), config["field_n"]), replace=False)]
        print(f"  {f}: {d.height:,} works", flush=True)
    pooled = np.vstack([x[rng.choice(len(x), min(len(x), config["pooled_n"]), replace=False)] for x in xs.values()])
    k = config.get("k", 4)
    names = DIMS + config.get("extra_names", ["Fifth", "Sixth"])[:k - 4]
    sol = solve(pooled, k)
    idx, _ = match(target, sol)                      # four columns matched to the named dimensions
    rest = [j for j in range(k) if j not in idx]
    P = sol[:, list(idx) + rest]
    P[:, :4] *= np.sign(np.diag(congruence(target, P[:, :4])))
    for j in range(4, k):                            # unnamed factors: largest loading positive
        P[:, j] *= np.sign(P[np.argmax(np.abs(P[:, j])), j])
    pl.DataFrame({"measure": METRICS, **{n: P[:, j] for j, n in enumerate(names)}}).write_csv(out / "pooled_loadings.csv")
    ten = np.diag(congruence(target[:len(base)], P[:len(base), :4]))

    rows, lrows = [], []
    for f, x in xs.items():
        L, _ = align(P, solve(x, k))
        c = np.diag(congruence(P, L))
        boot = np.array([np.diag(congruence(P, align(P, solve(x[rng.integers(0, len(x), len(x))], k))[0]))
                         for _ in range(config["n_boot"])])
        row = {"field": f, "n": len(x)}
        for j, dn in enumerate(names):
            row |= {dn: float(c[j]), f"{dn}_lo": float(np.percentile(boot[:, j], 2.5)),
                    f"{dn}_hi": float(np.percentile(boot[:, j], 97.5))}
        rows.append(row)
        for i, m in enumerate(METRICS):
            lrows.append({"field": f, "measure": m, **{dn: float(L[i, j]) for j, dn in enumerate(names)}})
    fs = pl.DataFrame(rows)
    fs.write_csv(out / "field_summary.csv")
    pl.DataFrame(lrows).write_csv(out / "field_loadings.csv")
    txt = [f"pooled loadings (varimax, k={k}):",
           str(pl.read_csv(out / "pooled_loadings.csv").with_columns(pl.col(names).round(2))),
           "congruence with the ten-metric pooled loadings on the ten shared metrics: " +
           "  ".join(f"{dn}={v:.3f}" for dn, v in zip(DIMS, ten)),
           "per-field congruence with the 14-metric pooled loadings:",
           str(fs.select("field", *names).with_columns(pl.col(names).round(3)))]
    (out / "summary.txt").write_text("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    main()
