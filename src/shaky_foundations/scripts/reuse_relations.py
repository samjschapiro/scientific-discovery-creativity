"""How do distinct uses (reuse effective rank) relate to the four dimensions?

Inputs: the published CS sample (measures_path), a saved factor run (factors_dir; scores as in analyze_factors.py,
regression weights on within-year percentile ranks, reported as percentiles), and reuse_rank_v2.parquet from
Midway (scripts/shaky_foundations/midway/reuse_rank_v2.py), joined on the OpenAlex work id.

Reuse measures (config `reuse`): forward distinct uses (clusters of 10 citers' contexts, average linkage cut at
cosine 0.5), backward distinct inputs (same over 10 of the paper's own reference contexts), and forward/backward
alignment. Each is ranked within publication year among papers that have it.

Outputs (output_dir): coverage.csv (share of the sample with each measure, by impact decile), spearman.csv (each
reuse measure vs the four dimensions and the raw metrics), by_decile.csv (mean reuse measure by decile of each
dimension), partial.csv (OLS of each reuse percentile on the four dimension percentiles plus log citers and
log references, standardised), landmarks.csv (landmarks vs the sample), summary.txt, config.yaml.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.scripts.analyze_factors import add_derived, year_pct
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "factors_dir", "factor_names", "reuse_path", "reuse", "landmark_pct"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config_path")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    config = load_config(args.config_path)
    missing = [k for k in REQUIRED if k not in config]
    if missing:
        raise ValueError(f"FATAL: config missing {missing}")
    fdir = Path(config["factors_dir"])
    for p in [Path(config["measures_path"]), Path(config["reuse_path"]), fdir / "loadings.csv", fdir / "spearman.csv"]:
        if not p.exists():
            raise FileNotFoundError(f"FATAL: {p} missing")
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")

    load = pl.read_csv(fdir / "loadings.csv")
    cols, rot, names = load["measure"].to_list(), load.drop("measure").to_numpy(), config["factor_names"]
    raw = add_derived(pl.read_parquet(config["measures_path"]))
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()).drop_nulls(cols)
    p = year_pct(df, cols)
    x = p.select(cols).to_numpy()
    corr = np.corrcoef(x, rowvar=False)
    if np.abs(corr - pl.read_csv(fdir / "spearman.csv").drop("measure").to_numpy()).max() > 1e-6:
        raise ValueError("FATAL: rebuilt correlation matrix does not match the saved run")
    s = ((x - x.mean(0)) / x.std(0)) @ np.linalg.solve(corr, rot)
    sc = pl.DataFrame({n: s[:, j] for j, n in enumerate(names)})
    df = pl.concat([df.select("openalex_id", "year", "cites_total_2025"), p.select(cols).rename({c: f"{c}_pct" for c in cols}),
                    sc.select([((pl.col(n).rank() - 0.5) / pl.len()).alias(n) for n in names])], how="horizontal")
    df = df.with_columns(pl.col("openalex_id").str.extract(r"W(\d+)$").cast(pl.Int64).alias("wid"))
    df = df.with_columns(((pl.col("cites_total_2025").rank("average", descending=True).over("year") - 1)
                          / pl.len().over("year") < config["landmark_pct"]).alias("landmark"))

    reuse = config["reuse"]
    ru = pl.read_parquet(config["reuse_path"]).select(["wid"] + list(reuse)).unique("wid")
    df = df.join(ru, on="wid", how="left")
    df = df.with_columns([((pl.col(c).rank("average").over("year") - 0.5) / pl.col(c).count().over("year")).alias(f"{c}_pct")
                          for c in reuse])

    lines = [f"sample {len(df):,}"]
    cov = df.with_columns((pl.col("Impact") * 10).floor().clip(0, 9).cast(pl.Int8).alias("impact_decile")) \
        .group_by("impact_decile").agg([pl.col(c).is_not_null().mean().alias(f"share_{c}") for c in reuse]).sort("impact_decile")
    cov.write_csv(out / "coverage.csv")
    for c, lab in reuse.items():
        lines.append(f"{lab} ({c}): {df[c].drop_nulls().len():,} papers ({df[c].is_not_null().mean():.1%}); "
                     f"median {df[c].median():.2f}, p10 {df[c].quantile(0.1):.2f}, p90 {df[c].quantile(0.9):.2f}")

    targets = names + [f"{c}_pct" for c in cols]
    rows = []
    for c in reuse:
        sub = df.drop_nulls(c)
        for t in targets:
            rows.append({"reuse": c, "target": t, "n": len(sub),
                         "spearman": sub.select(pl.corr(c, t, method="spearman")).item()})
    sp = pl.DataFrame(rows)
    sp.write_csv(out / "spearman.csv")

    dec = []
    for n in names:
        g = df.with_columns((pl.col(n) * 10).floor().clip(0, 9).cast(pl.Int8).alias("decile")).group_by("decile") \
            .agg([pl.col(c).mean().alias(c) for c in reuse]).sort("decile").with_columns(pl.lit(n).alias("dimension"))
        dec.append(g)
    pl.concat(dec).write_csv(out / "by_decile.csv")

    part = []
    for c in reuse:
        sub = df.drop_nulls(c)
        X = sub.select(names + ["log_citers5_pct", "log_refs_pct"]).to_numpy()
        X = (X - X.mean(0)) / X.std(0)
        y = sub[f"{c}_pct"].to_numpy(); y = (y - y.mean()) / y.std()
        A = np.column_stack([np.ones(len(X)), X])
        beta, *_ = np.linalg.lstsq(A, y, rcond=None)
        r2 = 1 - ((y - A @ beta) ** 2).sum() / (y ** 2).sum()
        for k, nm in enumerate(names + ["log_citers5", "log_refs"]):
            part.append({"reuse": c, "term": nm, "beta": float(beta[k + 1]), "r2": float(r2), "n": len(sub)})
    pl.DataFrame(part).write_csv(out / "partial.csv")

    lm = df.group_by("landmark").agg(pl.len().alias("n"), *[pl.col(c).median().alias(f"median_{c}") for c in reuse],
                                     *[pl.col(f"{c}_pct").median().alias(f"median_{c}_pct") for c in reuse])
    lm.write_csv(out / "landmarks.csv")
    with pl.Config(tbl_rows=60, tbl_width_chars=220, float_precision=3, tbl_cols=20):
        wide = sp.pivot(on="reuse", index="target", values="spearman")
        lines += [str(cov), str(wide), str(pl.read_csv(out / "by_decile.csv")),
                  str(pl.DataFrame(part).pivot(on="reuse", index="term", values="beta")),
                  "R2: " + ", ".join(f"{c} {r:.3f}" for c, r in pl.DataFrame(part).group_by("reuse").agg(pl.col("r2").first()).iter_rows()),
                  str(lm)]
    # Profile (as for problem-openers): papers used in many / few distinct ways vs the average paper. Percentiles are
    # recomputed within year among papers that have the measure, so the average paper sits at 50 and the coverage
    # bias toward cited papers drops out.
    prof_rows = []
    for c, g in config.get("profile", {}).items():
        sub = df.drop_nulls(c)
        targets = names + cols
        sub = sub.with_columns([((pl.col(t if t in names else f"{t}_pct").rank("average").over("year") - 0.5)
                                 / pl.len().over("year")).alias(f"q_{t}") for t in targets])
        sub = sub.with_columns(pl.when(pl.col(c) >= g["many"]).then(pl.lit("many")).when(pl.col(c) <= g["few"])
                               .then(pl.lit("few")).otherwise(pl.lit("middle")).alias("grp"))
        raw_sub = raw.select("openalex_id", "size_H0", "size_H1", "novel_pair_frac", "citers5", "refs") \
            if "citers5" in raw.columns else raw.select("openalex_id", "size_H0", "size_H1", "novel_pair_frac")
        sub = sub.join(raw_sub, on="openalex_id", how="left")
        for grp in ["few", "all", "many"]:
            s_ = sub if grp == "all" else sub.filter(pl.col("grp") == grp)
            row = {"measure": c, "group": grp, "n": len(s_)}
            for t in targets:
                row[t] = float(s_[f"q_{t}"].median())
            row["share_closes_gap"] = float((s_["size_H0"] > 0).mean())
            row["share_closes_loop"] = float((s_["size_H1"] > 0).mean())
            row["share_new_pair"] = float((s_["novel_pair_frac"] > 0).mean())
            if grp != "all":
                rest = sub.filter(pl.col("grp") != grp)
                for t in targets:
                    a, b = s_[f"q_{t}"].to_numpy(), rest[f"q_{t}"].to_numpy()
                    row[f"d_{t}"] = float((a.mean() - b.mean()) / np.sqrt((a.var() + b.var()) / 2))
            prof_rows.append(row)
    if prof_rows:
        prof = pl.DataFrame(prof_rows)
        prof.write_csv(out / "profile.csv")
        with pl.Config(tbl_rows=60, tbl_width_chars=220, float_precision=2, tbl_cols=40):
            for c in config["profile"]:
                t = prof.filter(pl.col("measure") == c).drop("measure")
                lines.append(f"profile {c}")
                lines.append(str(t.select(["group", "n"] + names + cols + ["share_closes_gap", "share_closes_loop", "share_new_pair"])
                                 .transpose(include_header=True, column_names="group")))
                lines.append(str(t.filter(pl.col("group") != "all").select(["group"] + [f"d_{x}" for x in names + cols])
                                 .transpose(include_header=True, column_names="group")))
    (out / "summary.txt").write_text("\n".join(lines) + "\n")
    print((out / "summary.txt").read_text())
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
