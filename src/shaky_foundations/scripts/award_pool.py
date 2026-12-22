"""Which papers win awards among those that could have? Award winners against their eligible pool.

Pools (config `pools`): `kind: s2_venue_year` uses Semantic Scholar DBLP venue keys (midway/award_venue_pool.py,
config `s2_pool_path`; preferred for CS, where OpenAlex venues are mostly missing); otherwise papers published in the same venue and year as an award (`kind: venue_year`: the OpenAlex
primary source of each award paper, repositories such as arXiv excluded, and the years in which that source has an
award), or every paper in one journal over the award years (`kind: journal`, e.g. PNAS for the Cozzarelli Prize).
Venue data come from midway/lookup_sources.py (award_sources.parquet, venue_pool.parquet). Awards are the papers
matched by award_profile.py (award_papers.parquet).

Scores: as award_profile.py (19-field data, ranks within field and year, pooled cross-field loadings, the field's own
correlations; percentiles within field and year), plus gap closing (size_H0 > 0). A pool paper is scored in its pool's
`field`, or in the first field of `field_priority` it belongs to.

Per pool:
- model.csv: logistic regression with venue-year (or year) fixed effects, venue-clustered SEs, of winning on disruption, surprise and impact (per SD of a uniform percentile, i.e. 0.29)
  and gap closing, grouped by venue-year (or year); model 2 adds surprise x gap, disruption x impact, disruption x
  surprise and disruption x gap. Odds ratios, 95% intervals, p and Holm-adjusted p over the interaction terms.
- profiles.csv: award rates (per 1,000) with Wilson intervals for: all; the award profile (top third on impact and
  surprise, closes a gap) with and without top-third disruption (risk ratio, Fisher exact p); the profile on surprise,
  gap and disruption with low impact (bottom half); and high surprise, gap and disruption whatever the impact.
- unawarded.parquet: award-profile papers with top-third disruption that did not win, most-cited first.
Outputs also summary.txt and config.yaml.
"""
import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl
from scipy import stats as st
import statsmodels.api as sm

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.scripts.award_profile import COLS, holm, rank_within
from src.shaky_foundations import metrics14 as m14
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "fields_path", "loadings_path", "years", "award_papers_path",
            "award_sources_path", "venue_pool_path", "pools"]
SD = 1 / np.sqrt(12)


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p * 1000, max(0, c - h) * 1000, (c + h) * 1000)


def score_fields(config, fields, wids):
    if "metrics_path" in config:   # 14-metric, five-dimension model; the reference-list method factor is dropped
        mets, all_dims, rot = m14.read_loadings(config["loadings_path"])
        out = []
        for f in fields:
            d = m14.load_field(config["metrics_path"], f, config["years"], mets)
            sc = (m14.score(d, mets, all_dims, rot).select("wid", "yr", "all_cites", pl.col("gap").cast(pl.Int8), *m14.NAMED)
                  .filter(pl.col("wid").is_in(wids.implode())).with_columns(pl.lit(f).alias("field")))
            out.append(sc)
            print(f"{f}: scored {len(d):,}; kept {sc.height:,}", flush=True)
        return pl.concat(out), list(m14.NAMED)
    load = pl.read_csv(config["loadings_path"])
    dims = [c for c in load.columns if c != "measure"]
    rot = load.drop("measure").to_numpy()
    y0, y1 = config["years"]
    meas = (pl.read_parquet(config["measures_path"])
            .select("wid", "cd5", "fang_f", "fang_g", "l_surprise", "l_emergence", "novel_pair_frac", "all_cites",
                    log_citers5=(pl.col("cites5").fill_null(0) + 1).log(), log_refs=(pl.col("nrefs") + 1).log()))
    out = []
    for f in fields:
        d = (pl.scan_parquet(config["fields_path"]).filter((pl.col("field") == f) & pl.col("yr").is_between(y0, y1))
             .select("wid", "yr", "size_H0", "size_H1").collect().join(meas, on="wid", how="inner").drop_nulls(COLS))
        r = rank_within(d, COLS, ["yr"])
        x = r.select(COLS).to_numpy()
        s = ((x - x.mean(0)) / x.std(0)) @ np.linalg.solve(np.corrcoef(x, rowvar=False), rot)
        sc = pl.concat([r.select("wid", "yr", "all_cites"), d.select((pl.col("size_H0") > 0).cast(pl.Int8).alias("gap")),
                        pl.DataFrame({k: s[:, j] for j, k in enumerate(dims)})], how="horizontal") \
            .with_columns([((pl.col(k).rank("average").over("yr") - 0.5) / pl.len().over("yr")).alias(k) for k in dims])
        out.append(sc.filter(pl.col("wid").is_in(wids.implode())).with_columns(pl.lit(f).alias("field")))
        print(f"{f}: scored {len(d):,}; kept {out[-1].height:,}", flush=True)
    return pl.concat(out), dims


def clogit(df, terms, group, cluster):
    """Logistic regression of winning with group (venue-year or year) fixed effects; groups are large, so the
    incidental-parameter bias of the unconditional estimator is negligible. SEs clustered by `cluster` (venue) when it
    has at least 10 levels, else heteroskedasticity-robust."""
    X = df.select(terms).to_numpy().astype(float)
    D = df.select(group).to_dummies(drop_first=True).to_numpy().astype(float)
    A = sm.add_constant(np.column_stack([X, D]), has_constant="add")
    y = df["award"].to_numpy().astype(float)
    cl = df[cluster].to_numpy()
    if len(np.unique(cl)) >= 10:
        res = sm.Logit(y, A).fit(disp=False, maxiter=200, cov_type="cluster", cov_kwds={"groups": pl.Series(cl).rank("dense").to_numpy()})
    else:
        res = sm.Logit(y, A).fit(disp=False, maxiter=200, cov_type="HC1")
    ci = res.conf_int()
    return [{"term": t, "odds_ratio": float(np.exp(res.params[i + 1])), "ci_lo": float(np.exp(ci[i + 1, 0])),
             "ci_hi": float(np.exp(ci[i + 1, 1])), "p": float(res.pvalues[i + 1])} for i, t in enumerate(terms)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config_path")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    config = load_config(args.config_path)
    missing = [k for k in REQUIRED if k not in config]
    if missing:
        raise ValueError(f"FATAL: config missing {missing}")
    for k in ["measures_path", "fields_path", "loadings_path", "award_papers_path", "award_sources_path", "venue_pool_path"] + (["s2_pool_path"] if "s2_pool_path" in config else []):
        if not Path(config[k]).exists():
            raise FileNotFoundError(f"FATAL: {config[k]} missing")
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")

    aw = pl.read_parquet(config["award_papers_path"]).drop_nulls("wid")
    asrc = pl.read_parquet(config["award_sources_path"])
    vp = pl.read_parquet(config["venue_pool_path"])
    pools = {}
    for name, spec in config["pools"].items():
        a = aw.filter((pl.col("set") == spec["set"]) & (pl.col("award_type") == spec["award_type"]))
        if spec["kind"] == "s2_venue_year":
            # pool and award flags from midway/award_venue_pool.py (S2 DBLP venue keys); one row per S2 paper and
            # OpenAlex work, deduplicated after scoring
            s2 = pl.read_parquet(config["s2_pool_path"]).drop_nulls("wid")
            pool = s2.select("wid", pl.col("year").alias("yr"), pl.col("prefix").alias("source_id"),
                             pl.col("prefix").alias("source_name"), "corpusid",
                             pl.col("awards").list.contains(spec["award_type"]).fill_null(False).cast(pl.Int8).alias("award"))
            pool = pool.with_columns(pl.concat_str([pl.col("source_id"), pl.col("yr").cast(pl.Utf8)], separator="_").alias("venue_year"))
            pools[name] = (spec, pool, None)
            print(f"{name}: S2 pool {pool['corpusid'].n_unique():,} papers, awards {pool.filter(pl.col('award') == 1)['corpusid'].n_unique()}", flush=True)
            continue
        if spec["kind"] == "venue_year":
            a_src = a.select("wid").join(vp.select("wid", "yr", "source_id"), on="wid", how="inner")
            elig = a_src.select("source_id", "yr").unique()
            pool = vp.join(elig, on=["source_id", "yr"], how="inner")
            n_lost = a["wid"].n_unique() - a_src["wid"].n_unique()
        else:
            pool = vp.filter(pl.col("source_name").str.to_lowercase().str.starts_with(spec["journal"].lower())
                             & pl.col("yr").is_between(*spec["years"]))
            n_lost = a["wid"].n_unique() - a.filter(pl.col("wid").is_in(pool["wid"].implode()))["wid"].n_unique()
        pool = pool.with_columns(pl.col("wid").is_in(a["wid"].unique().implode()).cast(pl.Int8).alias("award"),
                                 pl.concat_str([pl.col("source_id"), pl.col("yr").cast(pl.Utf8)], separator="_").alias("venue_year"))
        pools[name] = (spec, pool, n_lost)
        print(f"{name}: pool {pool.height:,}, awards in pool {pool['award'].sum()}, award papers outside the pool {n_lost}", flush=True)

    fields = sorted({spec.get("field") for spec, _, _ in pools.values() if spec.get("field")}
                    | {f for spec, _, _ in pools.values() for f in spec.get("field_priority", [])})
    all_wids = pl.concat([p.select("wid") for _, p, _ in pools.values()]).unique()["wid"]
    sc, dims = score_fields(config, fields, all_wids)

    lines, model_rows, prof_rows, unaw = [], [], [], []
    for name, (spec, pool, n_lost) in pools.items():
        if spec.get("field"):
            d = pool.join(sc.filter(pl.col("field") == spec["field"]).drop("yr"), on="wid", how="inner")
            if "corpusid" in d.columns:   # one OpenAlex record per S2 paper: the most-cited scored one
                d = d.sort("all_cites", descending=True).unique("corpusid", keep="first")
        else:
            pr = {f: i for i, f in enumerate(spec["field_priority"])}
            d = pool.join(sc.drop("yr"), on="wid", how="inner").with_columns(pl.col("field").replace_strict(pr, default=99).alias("_p")) \
                .sort("_p").unique("wid", keep="first").drop("_p")
        group = "yr" if spec["kind"] == "journal" else "venue_year"
        # groups with no award carry no information in a conditional logit
        d = d.filter(pl.col("award").sum().over(group) > 0)
        d = d.with_columns([((pl.col(k) - 0.5) / SD).alias(f"z_{k}") for k in ["Disruption", "Surprise", "Impact"]])
        d = d.with_columns((pl.col("z_Surprise") * pl.col("gap")).alias("Surprise_x_gap"),
                           (pl.col("z_Disruption") * pl.col("z_Impact")).alias("Disruption_x_Impact"),
                           (pl.col("z_Disruption") * pl.col("z_Surprise")).alias("Disruption_x_Surprise"),
                           (pl.col("z_Disruption") * pl.col("gap")).alias("Disruption_x_gap"))
        lines.append(f"{name}: {d.height:,} pool papers scored in {d[group].n_unique()} groups, {d['award'].sum()} awards"
                     + (f" ({n_lost} award papers not in the pool)" if n_lost is not None else ""))
        base = ["z_Disruption", "z_Surprise", "z_Impact", "gap"]
        inter = ["Surprise_x_gap", "Disruption_x_Impact", "Disruption_x_Surprise", "Disruption_x_gap"]
        for mname, terms in [("main", base), ("interactions", base + inter)]:
            rows = clogit(d, terms, group, "source_id" if spec["kind"] != "journal" else group)
            adj = holm([r["p"] for r in rows if r["term"] in inter]) if mname == "interactions" else []
            it = iter(adj)
            for r in rows:
                r.update({"pool": name, "model": mname, "n": d.height, "awards": int(d["award"].sum()),
                          "p_holm_interactions": float(next(it)) if r["term"] in inter else None})
                model_rows.append(r)

        hiI, hiS, hiD = pl.col("Impact") >= 2 / 3, pl.col("Surprise") >= 2 / 3, pl.col("Disruption") >= 2 / 3
        prof = hiI & hiS & (pl.col("gap") == 1)
        cells = {"all papers": pl.lit(True),
                 "award profile (high impact, high surprise, closes a gap)": prof,
                 "award profile, not high disruption": prof & ~hiD,
                 "award profile + high disruption": prof & hiD,
                 "high surprise, closes a gap, high disruption, low impact (bottom half)": hiS & (pl.col("gap") == 1) & hiD & (pl.col("Impact") < 0.5),
                 "high surprise, closes a gap, high disruption (any impact)": hiS & (pl.col("gap") == 1) & hiD}
        for lab, cond in cells.items():
            c = d.filter(cond)
            k, n = int(c["award"].sum()), c.height
            r, lo, hi = wilson(k, n)
            prof_rows.append({"pool": name, "cell": lab, "papers": n, "awards": k, "per_1000": r, "ci_lo": lo, "ci_hi": hi})
        a1 = d.filter(prof & hiD)
        a0 = d.filter(prof & ~hiD)
        tab = [[int(a1["award"].sum()), a1.height - int(a1["award"].sum())], [int(a0["award"].sum()), a0.height - int(a0["award"].sum())]]
        orr, pf = st.fisher_exact(tab)
        rr = (tab[0][0] / max(a1.height, 1)) / (tab[1][0] / a0.height) if a0.height and tab[1][0] else np.nan
        prof_rows.append({"pool": name, "cell": "risk ratio: profile + high disruption vs profile without", "papers": None,
                          "awards": None, "per_1000": rr, "ci_lo": None, "ci_hi": pf})
        unaw.append(d.filter(prof & hiD & (pl.col("award") == 0)).sort("all_cites", descending=True)
                    .select("wid", "yr", "source_name", "all_cites", *dims, "gap").head(200).with_columns(pl.lit(name).alias("pool")))

    md = pl.DataFrame(model_rows)
    md.write_csv(out / "model.csv")
    pf_ = pl.DataFrame(prof_rows)
    pf_.write_csv(out / "profiles.csv")
    pl.concat(unaw).write_parquet(out / "unawarded.parquet")
    with pl.Config(tbl_rows=80, tbl_width_chars=220, tbl_cols=20, float_precision=3):
        lines += [str(md), str(pf_)]
    (out / "summary.txt").write_text("\n".join(lines) + "\n")
    print((out / "summary.txt").read_text())
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
