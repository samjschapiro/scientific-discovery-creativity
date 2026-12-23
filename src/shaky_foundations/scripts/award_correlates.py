"""Which established paper and team correlates set award winners apart, alone and beyond the Big Four?

Winners: award_papers.parquet from award_profile (v5), runners-up left out, one row per (field, wid), scored in the
field the prize is for. For each such field, every paper of 1993-2019 is scored on the four dimensions (metrics14
model) and joined to the correlates; continuous correlates become percentiles within field and year (among papers
where the correlate is known). Each winner gets `n_controls` non-winning papers drawn at random from its own field and
year.

Correlates (columns of `correlates_path` and `team_path`), chosen from measures common in the science-of-science
literature. Career measures that take the maximum over all authors (career_age_max, prior_pubs_max) are not used:
OpenAlex author merging inflates them (9% of papers have an author with more than 50 career years).

Outputs (output_dir):
  univariate.csv     per correlate: winners' median percentile (continuous; 95% bootstrap interval) or winners' share
                     against the share expected from their field-years (binary), all winners pooled
  by_discipline.csv  the same per discipline (fields with at least min_n winners)
  clogit.csv         conditional logit on the matched sets (one winner + its controls): odds ratios per 10 percentile
                     points (continuous) or for yes vs no (binary), for the Big Four alone, correlates alone, and both
  fit.csv            per model: matched sets, log-likelihood, McFadden pseudo-R2 against chance, and how often the
                     winner gets the highest predicted score in its matched set (chance 1 / (n_controls + 1))
  summary.txt

Usage:
    uv run python src/shaky_foundations/scripts/award_correlates.py configs/shaky_foundations/award_correlates_v1.yaml
"""

import argparse
import shutil
from pathlib import Path

import numpy as np
import polars as pl
from statsmodels.discrete.conditional_models import ConditionalLogit

from src.shaky_foundations import metrics14 as m14
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "award_papers_path", "metrics_path", "loadings_path", "correlates_path", "team_path",
            "years", "load_columns", "continuous", "binary", "n_controls", "min_n", "n_boot", "seed"]


def pct_within_year(d, cols):
    return d.with_columns([((pl.col(c).rank("average").over("yr") - 0.5) / pl.col(c).count().over("yr")).alias(c)
                           for c in cols])


def boot_median(x, rng, n_boot):
    meds = np.median(rng.choice(x, size=(n_boot, len(x)), replace=True), axis=1)
    return float(np.median(x)), float(np.percentile(meds, 2.5)), float(np.percentile(meds, 97.5))


def univariate(w, cont, binary, rng, n_boot):
    rows = []
    for c in cont:
        x = w[c].drop_nulls().to_numpy()
        med, lo, hi = boot_median(x, rng, n_boot)
        rows.append({"correlate": c, "kind": "percentile", "n": len(x), "value": round(med * 100, 1),
                     "ci_lo": round(lo * 100, 1), "ci_hi": round(hi * 100, 1)})
    for c in binary:
        g = w.drop_nulls([c, f"{c}_base"])
        obs, exp = float(g[c].cast(pl.Float64).mean()), float(g[f"{c}_base"].mean())
        idx = rng.integers(0, len(g), size=(n_boot, len(g)))
        o, e = g[c].cast(pl.Float64).to_numpy(), g[f"{c}_base"].to_numpy()
        ratios = o[idx].mean(1) / e[idx].mean(1)
        rows.append({"correlate": c, "kind": "share_ratio", "n": len(g), "value": round(obs / exp, 2),
                     "ci_lo": round(float(np.percentile(ratios, 2.5)), 2), "ci_hi": round(float(np.percentile(ratios, 97.5)), 2),
                     "winner_share": round(obs * 100, 1), "expected_share": round(exp * 100, 1)})
    return rows


def clogit(s, preds, cont):
    g = s.drop_nulls(preds)
    g = g.filter((pl.col("winner").sum().over("stratum") == 1) & (pl.len().over("stratum") > 1))
    X = g.select([(pl.col(p) * 10).alias(p) if p in cont else pl.col(p).cast(pl.Float64) for p in preds]).to_numpy()
    y, grp = g["winner"].cast(pl.Int64).to_numpy(), g["stratum"].to_numpy()
    res = ConditionalLogit(y, X, groups=grp).fit(disp=False, method="bfgs", maxiter=500)
    sizes = g.group_by("stratum").len()["len"].to_numpy()
    ll0 = -float(np.log(sizes).sum())
    eta = X @ res.params
    top = (pl.DataFrame({"stratum": grp, "eta": eta, "y": y})
           .with_columns((pl.col("eta") == pl.col("eta").max().over("stratum")).alias("is_top"))
           .filter(pl.col("y") == 1)["is_top"].mean())
    ci = res.conf_int()
    coefs = [{"predictor": p, "odds_ratio": round(float(np.exp(res.params[j])), 3),
              "ci_lo": round(float(np.exp(ci[j, 0])), 3), "ci_hi": round(float(np.exp(ci[j, 1])), 3),
              "p": float(res.pvalues[j])} for j, p in enumerate(preds)]
    fit = {"sets": int(len(sizes)), "loglik": round(float(res.llf), 1), "pseudo_r2": round(1 - float(res.llf) / ll0, 3),
           "winner_top_share": round(float(top) * 100, 1), "chance": round(100 / float(np.mean(sizes)), 1)}
    return coefs, fit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config_path")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    cfg = load_config(args.config_path)
    missing = [k for k in REQUIRED if k not in cfg]
    if missing:
        raise ValueError(f"FATAL: config missing {missing}")
    for p in ["award_papers_path", "metrics_path", "loadings_path", "correlates_path", "team_path"]:
        if not Path(cfg[p]).exists():
            raise FileNotFoundError(f"FATAL: {cfg[p]} missing")
    out = init_directory(cfg["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    rng = np.random.default_rng(cfg["seed"])
    cont, binary, dims = cfg["continuous"], cfg["binary"], m14.NAMED

    winners = (pl.read_parquet(cfg["award_papers_path"]).drop_nulls("wid")
               .filter(~pl.col("award_type").str.contains("runnerup")).unique(["field", "wid"])
               .select("field", "wid", "yr"))
    corr = pl.read_parquet(cfg["correlates_path"], columns=["wid", *cfg["load_columns"]])
    for new, expr in cfg.get("derived", {}).items():     # e.g. funded: n_grants > 0
        corr = corr.with_columns(pl.sql_expr(expr).alias(new))
    team = pl.read_parquet(cfg["team_path"])
    mets, all_dims, rot = m14.read_loadings(cfg["loadings_path"])

    win_rows, ctrl_rows = [], []
    for f in sorted(winners["field"].unique().to_list()):
        wf = winners.filter(pl.col("field") == f)
        d = m14.load_field(cfg["metrics_path"], f, cfg["years"], mets)
        sc = m14.score(d, mets, all_dims, rot).select("wid", "yr", *dims)
        sc = sc.join(corr, on="wid", how="left").join(team, on="wid", how="left")
        base = sc.group_by("yr").agg([pl.col(c).cast(pl.Float64).mean().alias(f"{c}_base") for c in binary])
        sc = pct_within_year(sc, cont).join(base, on="yr", how="left").with_columns(pl.lit(f).alias("field"))
        is_w = pl.col("wid").is_in(wf["wid"].implode())
        w = sc.filter(is_w).with_columns(pl.lit(True).alias("winner"))
        w = w.with_columns((pl.lit(f) + "_" + pl.col("wid").cast(pl.Utf8)).alias("stratum"))
        pool = sc.filter(~is_w)
        for r in w.select("yr", "stratum").iter_rows(named=True):
            cands = pool.filter(pl.col("yr") == r["yr"])
            take = cands[rng.choice(len(cands), size=min(cfg["n_controls"], len(cands)), replace=False)]
            ctrl_rows.append(take.with_columns(pl.lit(False).alias("winner"), pl.lit(r["stratum"]).alias("stratum")))
        win_rows.append(w)
        print(f"{f}: {len(sc):,} papers, {len(w)} winners", flush=True)
    W = pl.concat(win_rows, how="diagonal_relaxed")
    S = pl.concat([W, *ctrl_rows], how="diagonal_relaxed")

    uni = pl.DataFrame(univariate(W, cont + dims, binary, rng, cfg["n_boot"]), infer_schema_length=None)
    uni.write_csv(out / "univariate.csv")
    by = []
    for f in W["field"].unique().sort().to_list():
        wf = W.filter(pl.col("field") == f)
        if len(wf) < cfg["min_n"]:
            continue
        by += [{"field": f, **r} for r in univariate(wf, cont + dims, binary, rng, cfg["n_boot"])]
    pl.DataFrame(by, infer_schema_length=None).write_csv(out / "by_discipline.csv")

    models = {"big_four": dims, "correlates": cont + binary, "big_four_plus_correlates": dims + cont + binary}
    coefs, fits = [], []
    for name, preds in models.items():
        c, fit = clogit(S, preds, set(cont) | set(dims))
        coefs += [{"model": name, **x} for x in c]
        fits.append({"model": name, **fit})
    pl.DataFrame(coefs).write_csv(out / "clogit.csv")
    pl.DataFrame(fits).write_csv(out / "fit.csv")

    with pl.Config(tbl_rows=200, tbl_cols=20, tbl_width_chars=200):
        txt = "\n\n".join([f"winners: {len(W)}; matched controls: {len(S) - len(W)}",
                           str(uni), str(pl.DataFrame(fits)), str(pl.DataFrame(coefs))])
    (out / "summary.txt").write_text(txt)
    print(txt)


if __name__ == "__main__":
    main()
