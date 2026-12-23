"""Where do award-winning papers sit on the four dimensions, by field and over time?

Data: the 19-field OpenAlex measures (measures_path, fields_path; 1993-2019). For each field that an award set needs,
the ten metrics are ranked within field and publication year, and dimension scores are regression scores with the
pooled cross-field loadings (config `loadings_path`, cross_field_rigor pooled_loadings.csv; equal loadings across
fields are supported by the invariance tests) and that field's own correlation matrix. Scores are reported as
percentiles within field and year.

Award sets (config `award_sets`: name -> {path, field or class_fields, optional where {col: [values]} and class_column}): CSVs with title, pub_year and optional
award_type, venue, class, doi. Papers are found through lookups of the OpenAlex works snapshot (config
`lookup_paths`, from midway/lookup_oa_works.py: key, wid, yr, doi, cited_by_count): by DOI, else by normalised title
with publication year within +-1. Among candidate works in the field data with all ten metrics, the most-cited is kept
(OpenAlex keeps preprint and published versions separately). `field` names one field for the whole set; `class_fields`
maps a class to preferred fields in order (first field the paper belongs to wins; otherwise any field it belongs to).

Gap closing (size_H0 > 0) is also reported as a share, against the same field-year base rate and against the
most-cited papers of each field-year (config `top_cited`: shares), because ~89% of papers close no gap and the
convergence percentile is mostly ties.

Significance (tests.csv): per award group, sign tests of each dimension's median against 50, gap closing against
field-year base rates and against the most-cited papers of the same fields, bootstrap 95% intervals, and Holm
adjustment within the group. Trends (trends.csv): yearly slopes with venue fixed effects and venue-clustered SEs
where venues exist (else HC1), Holm-adjusted across outcomes.

Outputs (output_dir): award_papers.parquet (one row per award row with its match and percentiles), summary.csv
(per set and award_type: n, median percentiles, shares in top/bottom third), periods.csv (per set, award_type and
period), trends.csv (yearly change in each percentile, with venue fixed effects where venues exist),
summary.txt, config.yaml.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl
from scipy import stats as st

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations import metrics14 as m14
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "fields_path", "loadings_path", "years", "award_sets", "lookup_paths",
            "periods"]
COLS = ["novel_pair_frac", "l_surprise", "l_emergence", "cd5", "fang_g", "log_refs", "fang_f", "log_citers5",
        "size_H0", "size_H1"]


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def rank_within(df, cols, by):
    return df.with_columns([((pl.col(c).rank("average").over(by) - 0.5) / pl.col(c).count().over(by)).alias(c) for c in cols])


def trend(d, outcomes, fe):
    """OLS slope of each outcome on publication year (per year; percentiles in points, shares in percentage points),
    with optional fixed effects. SEs are cluster-robust by `fe` (CR1) when given, else heteroskedasticity-robust (HC1)."""
    out = {}
    x = d["pub_year"].to_numpy().astype(float)
    x = x - x.mean()
    use_fe = bool(fe) and d[fe].n_unique() > 1
    F = d.select(fe).to_dummies().to_numpy().astype(float) if use_fe else np.ones((len(d), 1))
    A = np.column_stack([x, F])
    bread = np.linalg.pinv(A.T @ A)
    n, k_ = len(d), np.linalg.matrix_rank(A)
    for k in outcomes:
        v = d[k].cast(pl.Float64).to_numpy() * 100
        beta = bread @ A.T @ v
        e = v - A @ beta
        if use_fe:
            cl = d[fe].to_numpy()
            G = len(np.unique(cl))
            meat = sum(np.outer(A[cl == g].T @ e[cl == g], A[cl == g].T @ e[cl == g]) for g in np.unique(cl))
            V = bread @ meat @ bread * (G / (G - 1)) * ((n - 1) / (n - k_))
        else:
            V = bread @ ((A * e[:, None] ** 2).T @ A) @ bread * n / (n - k_)
        se = float(np.sqrt(V[0, 0]))
        out[k] = (float(beta[0]), se, float(2 * st.norm.sf(abs(beta[0]) / se)) if se > 0 else np.nan)
    return out


def holm(ps):
    """Holm-adjusted p-values (same order as input)."""
    ps = np.asarray(ps, float)
    order = np.argsort(ps)
    adj = np.empty_like(ps)
    run = 0.0
    for i, j in enumerate(order):
        run = max(run, min(1.0, (len(ps) - i) * ps[j]))
        adj[j] = run
    return adj


def tests(g, dims, tops, rng, n_boot):
    """Significance tests for one award group: each dimension's median against 50 (sign test: share above the
    within-year median), gap closing against the same field-year base rates (sum of Bernoullis, normal
    approximation) and against the most-cited papers of the same fields (two-proportion z), with bootstrap 95%
    intervals for medians and the gap ratio, and Holm adjustment across the group's tests."""
    rows = []
    n = len(g)
    idx = rng.integers(0, n, (n_boot, n))
    for k in dims:
        v = g[k].to_numpy()
        meds = np.median(v[idx], axis=1)
        above = int((v > 0.5).sum())
        rows.append({"test": f"{k} median vs 50", "estimate": round(float(np.median(v)) * 100, 1),
                     "ci_lo": round(float(np.percentile(meds, 2.5)) * 100, 1), "ci_hi": round(float(np.percentile(meds, 97.5)) * 100, 1),
                     "comparison": 50.0, "p": float(st.binomtest(above, n, 0.5).pvalue)})
    gap = g["gap"].cast(pl.Float64).to_numpy()
    base = g["gap_base"].to_numpy()
    z = (gap.sum() - base.sum()) / np.sqrt((base * (1 - base)).sum())
    ratios = gap[idx].mean(1) / base[idx].mean(1)
    rows.append({"test": "gap share vs field-year base (ratio)", "estimate": round(float(gap.mean() / base.mean()), 2),
                 "ci_lo": round(float(np.percentile(ratios, 2.5)), 2), "ci_hi": round(float(np.percentile(ratios, 97.5)), 2),
                 "comparison": 1.0, "p": float(2 * st.norm.sf(abs(z)))})
    if tops is not None and len(tops):
        w = g.group_by("field").len()
        for q in sorted(tops["top_cited"].unique().to_list()):
            t = tops.filter(pl.col("top_cited") == q).join(w, on="field", how="inner")
            if t.is_empty():
                continue
            p_top = float((t["gap_share"] * t["len"]).sum() / t["len"].sum())
            n_top = int(t["n"].sum())
            p1 = gap.mean()
            pp = (p1 * n + p_top * n_top) / (n + n_top)
            zz = (p1 - p_top) / np.sqrt(pp * (1 - pp) * (1 / n + 1 / n_top))
            rows.append({"test": f"gap share vs most-cited {q * 100:g}% of same fields", "estimate": round(p1, 3),
                         "ci_lo": None, "ci_hi": None, "comparison": round(p_top, 3), "p": float(2 * st.norm.sf(abs(zz)))})
    adj = holm([r["p"] for r in rows])
    for r, a in zip(rows, adj):
        r["p_holm"] = float(a)
        r["n"] = n
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config_path")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    config = load_config(args.config_path)
    missing = [k for k in REQUIRED if k not in config]
    if missing:
        raise ValueError(f"FATAL: config missing {missing}")
    for p in [config["measures_path"], config["fields_path"], config["loadings_path"], *config["lookup_paths"],
              *[s["path"] for s in config["award_sets"].values()]]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    y0, y1 = config["years"]

    load = pl.read_csv(config["loadings_path"])
    use14 = "metrics_path" in config     # 14-metric, five-dimension model (metrics14.parquet + pooled14 loadings)
    if use14:
        mets, all_dims, rot = m14.read_loadings(config["loadings_path"])
        dims = m14.NAMED
    else:
        if load["measure"].to_list() != COLS:
            raise ValueError(f"FATAL: loadings measures {load['measure'].to_list()} != {COLS}")
        dims = [c for c in load.columns if c != "measure"]
        rot = load.drop("measure").to_numpy()

    # award rows and candidate works
    awards = []
    for name, spec in config["award_sets"].items():
        a = pl.read_csv(spec["path"], infer_schema_length=0).with_columns(pl.col("pub_year").cast(pl.Int64))
        for col, vals in spec.get("where", {}).items():     # optional row filter, e.g. {prize: [...]}
            a = a.filter(pl.col(col).is_in(vals))
        if "class_column" in spec:                          # optional: use another column as the class
            a = a.drop("class", strict=False).rename({spec["class_column"]: "class"})
        for c in ["award_type", "venue", "class", "doi", "title", "mag"]:
            if c not in a.columns:
                a = a.with_columns(pl.lit(None, pl.Utf8).alias(c))
        a = a.with_columns(pl.col("mag").cast(pl.Int64))
        a = a.with_columns(pl.lit(name).alias("set"), pl.col("award_type").fill_null(name),
                           pl.col("title").map_elements(norm, return_dtype=pl.Utf8).alias("key"),
                           pl.col("doi").str.to_lowercase().str.strip_chars().alias("doi"))
        awards.append(a.select("set", "award_type", "venue", "class", "pub_year", "title", "key", "doi", "mag"))
    aw = pl.concat(awards).with_row_index("row")
    lk = pl.concat([pl.read_parquet(p).select("wid", "key", "yr", "doi", "mag", "cited_by_count") for p in config["lookup_paths"]]) \
        .unique("wid").with_columns(pl.col("doi").str.to_lowercase().str.replace("https://doi.org/", "").alias("doi"))
    by_doi = aw.drop_nulls("doi").join(lk.drop_nulls("doi").select("wid", "doi", "cited_by_count"), on="doi").select("row", "wid", "cited_by_count")
    by_title = aw.join(lk.select("wid", "key", "yr", "cited_by_count"), on="key") \
        .filter((pl.col("yr") - pl.col("pub_year")).abs() <= 1).select("row", "wid", "cited_by_count")
    by_mag = aw.drop_nulls("mag").join(lk.drop_nulls("mag").select("wid", "mag", "cited_by_count"), on="mag").select("row", "wid", "cited_by_count")
    cand = pl.concat([by_doi, by_title.drop_nulls("wid"), by_mag]).unique(["row", "wid"])

    # field membership of candidates, and the fields to score
    fm = pl.scan_parquet(config["fields_path"]).filter(pl.col("wid").is_in(cand["wid"].unique().implode())) \
        .select("wid", "field").collect()
    want = []
    for r in aw.select("row", "set", "class").iter_rows(named=True):
        spec = config["award_sets"][r["set"]]
        if "field" in spec:
            want.append({"row": r["row"], "pref": [spec["field"]], "any": False})
        else:
            want.append({"row": r["row"], "pref": spec["class_fields"].get(r["class"], []), "any": True})
    fields_needed = sorted({f for w in want for f in w["pref"]} | (set(fm["field"].unique().to_list()) if any(w["any"] for w in want) else set()))

    meas = (pl.read_parquet(config["measures_path"])
            .select("wid", "cd5", "fang_f", "fang_g", "l_surprise", "l_emergence", "novel_pair_frac", "all_cites",
                    log_citers5=(pl.col("cites5").fill_null(0) + 1).log(), log_refs=(pl.col("nrefs") + 1).log()))
    scores, bases, tops = [], [], []
    lines = []
    for f in fields_needed:
        if use14:
            d = m14.load_field(config["metrics_path"], f, config["years"], mets)
            sc = m14.score(d, mets, all_dims, rot).select("wid", "yr", "all_cites", "gap", *dims)
            g = d.select("wid", "yr", "all_cites", "gap")
            bases.append(g.group_by("yr").agg(pl.col("gap").mean().alias("gap_base")).with_columns(pl.lit(f).alias("field")))
            g = g.with_columns(((pl.col("all_cites").rank("min", descending=True).over("yr") - 1) / pl.len().over("yr")).alias("crank"))
            for q in config.get("top_cited", []):
                t = g.filter(pl.col("crank") < q)
                tops.append({"field": f, "top_cited": q, "n": len(t), "gap_share": float(t["gap"].mean())})
            keep = sc.filter(pl.col("wid").is_in(cand["wid"].unique().implode())).with_columns(pl.lit(f).alias("field"))
            scores.append(keep)
            lines.append(f"{f}: {len(d):,} papers scored; {len(keep)} candidate award works")
            print(lines[-1], flush=True)
            continue
        d = (pl.scan_parquet(config["fields_path"]).filter((pl.col("field") == f) & pl.col("yr").is_between(y0, y1))
             .select("wid", "yr", "size_H0", "size_H1").collect().join(meas, on="wid", how="inner").drop_nulls(COLS))
        r = rank_within(d, COLS, ["yr"])
        x = r.select(COLS).to_numpy()
        corr = np.corrcoef(x, rowvar=False)
        s = ((x - x.mean(0)) / x.std(0)) @ np.linalg.solve(corr, rot)
        sc = pl.DataFrame({k: s[:, j] for j, k in enumerate(dims)})
        g = d.select("wid", "yr", "all_cites", (pl.col("size_H0") > 0).alias("gap"))
        bases.append(g.group_by("yr").agg(pl.col("gap").mean().alias("gap_base")).with_columns(pl.lit(f).alias("field")))
        g = g.with_columns(((pl.col("all_cites").rank("min", descending=True).over("yr") - 1) / pl.len().over("yr")).alias("crank"))
        for q in config.get("top_cited", []):
            t = g.filter(pl.col("crank") < q)
            tops.append({"field": f, "top_cited": q, "n": len(t), "gap_share": float(t["gap"].mean())})
        # gap from the raw metric (rank_within replaced size_H0 with its percentile); r keeps d's row order
        sc = pl.concat([r.select("wid", "yr", "all_cites"), d.select((pl.col("size_H0") > 0).alias("gap")), sc], how="horizontal") \
            .with_columns([((pl.col(k).rank("average").over("yr") - 0.5) / pl.len().over("yr")).alias(k) for k in dims])
        keep = sc.filter(pl.col("wid").is_in(cand["wid"].unique().implode())).with_columns(pl.lit(f).alias("field"))
        scores.append(keep)
        lines.append(f"{f}: {len(d):,} papers scored; {len(keep)} candidate award works")
        print(lines[-1], flush=True)
    sc = pl.concat(scores)

    # choose one work and one field per award row
    c = cand.join(sc, on="wid", how="inner")
    chosen = []
    for w in want:
        cr = c.filter(pl.col("row") == w["row"])
        if cr.is_empty():
            continue
        pick = None
        for f in w["pref"]:
            sub = cr.filter(pl.col("field") == f)
            if not sub.is_empty():
                pick = sub.sort("all_cites", descending=True).head(1)
                break
        if pick is None and w["any"]:
            pick = cr.sort("all_cites", descending=True).head(1)
        if pick is not None:
            chosen.append(pick)
    ch = pl.concat(chosen).select("row", "wid", "field", "yr", "gap", *dims)
    res = aw.join(ch, on="row", how="left")
    res.write_parquet(out / "award_papers.parquet")

    base = pl.concat(bases)
    m = res.drop_nulls("wid").unique(["set", "award_type", "wid"]).join(base, on=["field", "yr"], how="left")
    if tops:
        pl.DataFrame(tops).write_csv(out / "top_cited_gap.csv")
    for t in res.select("set", "award_type").unique().sort("set", "award_type").iter_rows():
        n_all = res.filter((pl.col("set") == t[0]) & (pl.col("award_type") == t[1])).height
        n_m = m.filter((pl.col("set") == t[0]) & (pl.col("award_type") == t[1])).height
        lines.append(f"{t[0]} / {t[1]}: {n_all} award rows, {n_m} distinct papers scored")

    def summarise(g):
        return g.agg(pl.len().alias("n"), pl.col("gap").mean().round(3).alias("gap_share"),
                     pl.col("gap_base").mean().round(3).alias("gap_base"),
                     (pl.col("gap").mean() / pl.col("gap_base").mean()).round(2).alias("gap_ratio"), *[(pl.col(k).median() * 100).round(0).alias(k) for k in dims],
                     *[(pl.col(k) >= 2 / 3).mean().round(2).alias(f"{k}_top3") for k in ["Convergence"]],
                     *[(pl.col(k) < 1 / 3).mean().round(2).alias(f"{k}_bot3") for k in ["Convergence"]],
                     (pl.col("Impact") >= 0.9).mean().round(2).alias("Impact_top10"))

    summ = summarise(m.group_by("set", "award_type")).sort("set", "award_type")
    summ.write_csv(out / "summary.csv")
    bysetfield = summarise(m.group_by("set", "award_type", "field")).filter(pl.col("n") >= 5).sort("set", "award_type", "n", descending=[False, False, True])
    bysetfield.write_csv(out / "summary_by_field.csv")
    per = m.with_columns(pl.col("pub_year").cut(config["periods"], left_closed=True).cast(pl.Utf8).alias("period"))
    pers = summarise(per.group_by("set", "award_type", "period")).sort("set", "award_type", "period")
    pers.write_csv(out / "periods.csv")
    tr = []
    for t in m.select("set", "award_type").unique().iter_rows():
        g = m.filter((pl.col("set") == t[0]) & (pl.col("award_type") == t[1])).drop_nulls("pub_year")
        if len(g) < 20:
            continue
        fe = "venue" if g["venue"].null_count() == 0 else None
        res_t = trend(g, dims + ["gap"], fe)
        adj = holm([v[2] for v in res_t.values()])
        for (k, (b, se, pv)), a in zip(res_t.items(), adj):
            tr.append({"set": t[0], "award_type": t[1], "n": len(g), "fixed_effects": fe or "none",
                       "se_type": "cluster by venue" if fe else "HC1", "outcome": k, "slope_per_year": round(b, 2),
                       "se": round(se, 2), "p": pv, "p_holm": float(a)})
    trs = pl.DataFrame(tr)
    rng = np.random.default_rng(config.get("seed", 0))
    tops_df = pl.DataFrame(tops) if tops else None
    trows = []
    for t in m.select("set", "award_type").unique().sort("set", "award_type").iter_rows():
        g = m.filter((pl.col("set") == t[0]) & (pl.col("award_type") == t[1]))
        if len(g) < 10:
            continue
        for r in tests(g, dims, tops_df, rng, config.get("n_boot", 2000)):
            trows.append({"set": t[0], "award_type": t[1], **r})
    stt = pl.DataFrame(trows)
    stt.write_csv(out / "tests.csv")
    trs.write_csv(out / "trends.csv")
    with pl.Config(tbl_rows=80, tbl_width_chars=220, tbl_cols=20):
        lines += [str(summ), str(bysetfield), str(pers), str(trs), str(stt)] + ([str(pl.DataFrame(tops))] if tops else [])
    (out / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[-4:]))
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
