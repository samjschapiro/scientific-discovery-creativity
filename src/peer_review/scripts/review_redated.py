"""Peer review vs the creativity dimensions with every ICLR paper dated by first public appearance (stage 2, fixed),
and reviewers' own novelty scores vs variation (stage 3).

Input: redate_measures (measures for ICLR-linked papers at min(first ICLR year - 1, corpus year), plus a reference
population for years beyond measures_v4), link_iclr submissions, the ICLR Database, shaky_foundations measures_v4 /
prescience_v2 as the reference population for 1990-2019.

Percentiles: each component measure of an ICLR paper is ranked against the corpus papers of the same year (ECDF, ties
counted half; ICLR-linked papers are removed from the reference so they are not ranked against themselves under
another date). Each dimension is the mean of its components' percentiles, itself ranked against the reference
papers' composites (composites as in review_factors.py; the Fang & Evans indices cannot be re-dated, so only
composites are used). Forward-window dimensions (selection, dispersal, consolidation) need year <= `max_full_year`;
variation (content at publication) is available for every year.

Analyses (controls and OLS as in review_factors.py: ICLR year, primary keyword, log authors, prominence; SEs
clustered by paper):
  four       ICLR submissions with all four dimensions: models A (variation), B (all four), C (no consolidation) for
             rating (z within year) and acceptance; within-decision Spearman; papers high on all four.
  variation  every ICLR submission with variation: variation (and its two components separately) + controls, all
             years and by period (`periods`).
  novelty    ICLR 2022 reviews also score technical and empirical novelty (1-4): mean per submission vs variation
             (Spearman; OLS with controls), and how much those scores move ratings and acceptance.

Outputs (output_dir): sample.parquet, coefficients.csv, within_decision.csv, all_four.csv, novelty.csv,
novelty_deciles.csv, summary.txt. Figure (track figures folder): <run>_main.

    uv run python src/peer_review/scripts/review_redated.py configs/peer_review/review_redated.yaml
"""

import argparse
import shutil
import sqlite3
import sys
from pathlib import Path

import matplotlib
import numpy as np
import polars as pl

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.peer_review import style as st
from src.peer_review.analysis import ols, prepare_submissions, year_pct
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "redate_dir", "link_dir", "db_path", "lacuna_dir", "ref_measures_path", "ref_prescience_path",
            "factor_names", "composites", "max_full_year", "top_keywords", "decision_classes", "all_four_threshold",
            "periods", "n_boot", "seed"]
FORWARD = ["Selection", "Dispersal", "Consolidation"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for key in ["db_path", "ref_measures_path", "ref_prescience_path"]:
        if not Path(config[key]).exists():
            raise FileNotFoundError(f"FATAL: {config[key]} missing")
    for d, f in [("redate_dir", "measures.parquet"), ("link_dir", "submissions.parquet")]:
        if not (Path(config[d]) / f).exists():
            raise FileNotFoundError(f"FATAL: {config[d]}/{f} missing")
    if set(config["composites"]) != set(config["factor_names"]):
        raise ValueError("FATAL: composites must define every factor")


def derive(m: pl.DataFrame) -> pl.DataFrame:
    cited = pl.col("n_i") + pl.col("n_j")
    return m.with_columns(log_citers5=(cited + 1).log(), neg_log_refs=-(pl.col("n_refs_total") + 1).log(),
                          cd_nok=pl.when(cited > 0).then((pl.col("n_i") - pl.col("n_j")) / cited).otherwise(None))


def ecdf_pct(x: pl.DataFrame, ref: pl.DataFrame, col: str) -> pl.Series:
    """Percentile of each x[col] among ref[col] of the same year (ties half); null if x is null or the year has no ref."""
    out = np.full(x.height, np.nan)
    xs, xy = x[col].to_numpy().astype(float), x["year"].to_numpy()
    for y in np.unique(xy):
        r = np.sort(ref.filter((pl.col("year") == y) & pl.col(col).is_not_null())[col].to_numpy().astype(float))
        idx = np.where((xy == y) & ~np.isnan(xs))[0]
        if len(r) == 0 or len(idx) == 0:
            continue
        lo, hi = np.searchsorted(r, xs[idx], "left"), np.searchsorted(r, xs[idx], "right")
        out[idx] = (lo + 0.5 * (hi - lo)) / len(r)
    return pl.Series(col, out).fill_nan(None)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    st.apply()
    names, spec, maxy = config["factor_names"], config["composites"], config["max_full_year"]
    comps = sorted({c for cs in spec.values() for c in cs})

    red = derive(pl.read_parquet(Path(config["redate_dir"]) / "measures.parquet"))
    iclr = red.filter(pl.col("group") == "iclr")
    refm = derive(pl.read_parquet(config["ref_measures_path"]).join(pl.read_parquet(config["ref_prescience_path"]).drop("n_pairs"), on="pid", how="left"))
    ref = pl.concat([refm.join(iclr.select("pid"), on="pid", how="anti").select("pid", "year", *comps),
                     red.filter(pl.col("group") == "population").select("pid", "year", *comps)], how="vertical_relaxed")
    if ref.group_by("year").agg(pl.col("pid").n_unique() == pl.len())["pid"].not_().any():
        raise ValueError("FATAL: duplicate reference papers within a year")

    # Component percentiles, composites, composite percentiles (forward dimensions only up to max_full_year).
    def score(df: pl.DataFrame, against: pl.DataFrame) -> pl.DataFrame:
        d = df.select("pid", "year", *comps).with_columns([ecdf_pct(df, against, c).alias(c) for c in comps])
        d = d.with_columns([pl.mean_horizontal([pl.col(c) for c in cs]).alias(n) * pl.when(pl.all_horizontal([pl.col(c).is_not_null() for c in cs])).then(1.0).otherwise(None)
                            for n, cs in spec.items()])
        return d.with_columns([pl.when(pl.col("year") <= maxy).then(pl.col(n)).otherwise(None).alias(n) for n in FORWARD])
    ref_s = score(ref, ref)
    ic_s = score(iclr, ref)
    ic_s = ic_s.with_columns([ecdf_pct(ic_s, ref_s, n).alias(n) for n in names])
    ic_s = ic_s.rename({c: f"pct_{c}" for c in comps})

    subs = prepare_submissions(config["link_dir"], config["db_path"], config["lacuna_dir"], config["decision_classes"], config["top_keywords"])
    # Drop the corpus-dated factor scores from linking; the redated composites replace them.
    subs = subs.drop(names, "first_year", strict=False).join(ic_s.rename({"pid": "cpid", "year": "first_year"}), on="cpid", how="left")
    subs.drop("authors").write_parquet(out / "sample.parquet")

    controls, cats = ["log_authors", "prominence"], ["iclr_year", "keyword"]
    four = subs.filter(pl.all_horizontal([pl.col(n).is_not_null() for n in names]))
    var = subs.filter(pl.col("Variation").is_not_null())
    rows = []
    for y in ["z_rating", "accept"]:
        for model, xs in [("A", ["Variation"]), ("B", names), ("C", names[:3])]:
            rows.append(ols(four, y, xs + controls, cats, "cpid").filter(pl.col("term").is_in(xs)).with_columns(analysis=pl.lit("four"), model=pl.lit(model), outcome=pl.lit(y)))
        lo, hi = config["periods"][0][0], config["periods"][-1][1]
        for label, (a, b) in [(f"{lo}-{hi}", (lo, hi))] + [(f"{a}-{b}", (a, b)) for a, b in config["periods"]]:
            d = var.filter(pl.col("year").is_between(a, b))
            rows.append(ols(d, y, ["Variation"] + controls, cats, "cpid").filter(pl.col("term") == "Variation")
                        .with_columns(analysis=pl.lit(f"variation {label}"), model=pl.lit("A"), outcome=pl.lit(y)))
            rows.append(ols(d, y, ["pct_novel_pair_frac", "pct_dsi"] + controls, cats, "cpid").filter(pl.col("term").str.starts_with("pct_"))
                        .with_columns(analysis=pl.lit(f"variation {label}"), model=pl.lit("components"), outcome=pl.lit(y)))
    coef = pl.concat(rows).select("analysis", "outcome", "model", "term", "coef", "se", "n", "clusters")
    coef.write_csv(out / "coefficients.csv")

    d = year_pct(four, ["rating_mean"] + names, by="iclr_year")
    wrows = []
    for grp, g in [("accepted", d.filter(pl.col("accept") == 1)), ("not accepted", d.filter(pl.col("accept") == 0))]:
        for n in names:
            r = g.select(pl.corr(pl.col("rating_mean"), pl.col(n))).item()
            wrows.append({"group": grp, "factor": n, "rho": r, "se": (1 - r ** 2) / np.sqrt(g.height - 3), "n": g.height})
    within = pl.DataFrame(wrows)
    within.write_csv(out / "within_decision.csv")

    t = config["all_four_threshold"]
    a = four.with_columns(all4=pl.all_horizontal([pl.col(n) >= t for n in names]),
                          rating_pct=(pl.col("rating_mean").rank("average").over("iclr_year") - 0.5) / pl.len().over("iclr_year"))
    h = a.filter("all4")
    all4 = pl.DataFrame([{"n": a.height, "n_all4": h.height, "accept_rate_all4": h["accept"].mean(),
                          "accept_rate_others": a.filter(~pl.col("all4"))["accept"].mean(), "rating_pct_all4": h["rating_pct"].mean()}])
    all4.write_csv(out / "all_four.csv")
    a.filter("all4").select("title", "year", "decision", "rating_mean", *names).sort("rating_mean").write_csv(out / "all_four_papers.csv")

    # Stage 3: reviewers' novelty scores (ICLR 2022).
    con = sqlite3.connect(f"file:{config['db_path']}?mode=ro", uri=True)
    nov = pl.read_database("SELECT submission_id AS sid, technical_int, empirical_int, correctness_int FROM review_iclr2022_special", con)
    con.close()
    nov = (nov.with_columns([pl.col(c).cast(pl.Float64, strict=False) for c in ["technical_int", "empirical_int", "correctness_int"]])
           .group_by("sid").agg(technical=pl.col("technical_int").mean(), empirical=pl.col("empirical_int").mean(),
                                correctness=pl.col("correctness_int").mean(), n_special=pl.len()))
    n22 = subs.join(nov, on="sid", how="inner")
    n22v = n22.filter(pl.col("Variation").is_not_null())
    nrows = []
    for score_col in ["technical", "empirical", "correctness"]:
        for x in ["Variation", "pct_novel_pair_frac", "pct_dsi", "rating_mean"]:
            dd = n22v.drop_nulls([score_col, x])
            r = dd.select(pl.corr(pl.col(score_col), pl.col(x), method="spearman")).item()
            nrows.append({"score": score_col, "against": x, "spearman": r, "se": (1 - r ** 2) / np.sqrt(dd.height - 3), "n": dd.height})
    novt = pl.DataFrame(nrows)
    nreg = []
    for score_col in ["technical", "empirical"]:
        nreg.append(ols(n22v, score_col, ["Variation"] + controls, ["keyword"], "cpid").filter(pl.col("term") == "Variation").with_columns(outcome=pl.lit(score_col)))
        for y in ["z_rating", "accept"]:
            nreg.append(ols(n22, y, [score_col] + controls, ["keyword"], "cpid").filter(pl.col("term") == score_col).with_columns(outcome=pl.lit(y)))
    novt.write_csv(out / "novelty.csv")
    nreg = pl.concat(nreg).select("outcome", "term", "coef", "se", "n")
    nreg.write_csv(out / "novelty_regressions.csv")
    # Deciles within the ICLR 2022 sample (ICLR papers sit low in the corpus-wide variation distribution).
    dec = (n22v.with_columns(dec=((pl.col("Variation").rank("ordinal") - 1) * 10 // pl.len()).cast(pl.Int32) + 1)
           .group_by("dec").agg([pl.col(c).mean().alias(c) for c in ["technical", "empirical"]]
                                + [(pl.col(c).std() / pl.len().sqrt()).alias(c + "_se") for c in ["technical", "empirical"]] + [pl.len().alias("n")])
           .sort("dec"))
    dec.write_csv(out / "novelty_deciles.csv")

    # Figure: a, rating; b, acceptance (four dimensions, re-dated; model B filled, model C open); c, novelty scores by decile.
    fig, axes = plt.subplots(1, 3, figsize=(st.DOUBLE, 55 * st.MM), layout="constrained", gridspec_kw={"width_ratios": [1, 1, 1.1]})
    for ax, y, lab, letter in [(axes[0], "z_rating", "Effect on review rating (s.d.)", "a"), (axes[1], "accept", "Effect on acceptance probability", "b")]:
        for model, off, fill in [("B", -0.15, True), ("C", 0.15, False)]:
            dd = coef.filter((pl.col("analysis") == "four") & (pl.col("model") == model) & (pl.col("outcome") == y))
            for i, n in enumerate(names):
                if dd.filter(pl.col("term") == n).height == 0:
                    continue
                r = dd.filter(pl.col("term") == n).row(0, named=True)
                c = st.FACTOR_COLORS[n]
                ax.plot([r["coef"] - 1.96 * r["se"], r["coef"] + 1.96 * r["se"]], [i + off] * 2, color=c, lw=1.0)
                ax.plot(r["coef"], i + off, marker=st.FACTOR_MARKERS[n], color=c if fill else "white", mec=c if not fill else "white",
                        ms=3.6, mew=0.3 if fill else 0.8)
        if letter == "a":
            ax.annotate("filled: all four\nopen: without consolidation", (0.98, 0.98), xycoords="axes fraction", ha="right", va="top",
                        fontsize=5.5, color=st.MUTED)
        ax.axvline(0, color=st.MUTED, lw=0.5, ls=st.DASH, zorder=0)
        ax.set_yticks(range(len(names)), names if letter == "a" else [""] * len(names))
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        ax.set_ylim(len(names) - 0.5, -0.5)
        ax.set_xlabel(lab)
        st.panel_label(ax, letter, dx_pt=48 if letter == "a" else 8)
    ax = axes[2]
    for c, lab, ls in [("technical", "Technical novelty", "-"), ("empirical", "Empirical novelty", (0, (2, 1.2)))]:
        x, m, se = dec["dec"].to_numpy(), dec[c].to_numpy(), dec[c + "_se"].to_numpy()
        ax.fill_between(x, m - 1.96 * se, m + 1.96 * se, color=st.FACTOR_COLORS["Variation"], alpha=0.15, lw=0)
        ax.plot(x, m, color=st.FACTOR_COLORS["Variation"], ls=ls, lw=1.0, marker="s", ms=2.6, mec="white", mew=0.3)
        ax.annotate(lab, (10, m[-1]), xytext=(4, 0), textcoords="offset points", va="center", fontsize=5.5, color=st.INK)
    ax.set_xlim(0.5, 13.8)
    ax.spines["bottom"].set_bounds(1, 10)
    ax.set_xticks([1, 5, 10])
    ax.set_xlabel("Decile of variation within ICLR 2022")
    ax.set_ylabel("Reviewers' mean novelty score (1-4)")
    st.panel_label(ax, "c", dx_pt=30)
    st.save(fig, out, "main")

    with pl.Config(tbl_rows=80, tbl_width_chars=220, float_precision=3, fmt_str_lengths=70):
        summ = (f"submissions with ratings {subs.height:,}; with all four dimensions (re-dated) {four.height:,} "
                f"(ICLR years {four['year'].value_counts().sort('year').rows()}; decisions {four['decision_class'].value_counts().sort('decision_class').rows()})\n"
                f"with variation {var.height:,} (ICLR years {var['year'].value_counts().sort('year').rows()})\n"
                f"first-appearance year minus ICLR year (four): {four.with_columns(d=pl.col('first_year') - pl.col('year'))['d'].value_counts().sort('d').rows()}\n\n"
                f"coefficients (bottom-to-top of each percentile; SE clustered by paper):\n{coef}\n\n"
                f"within decision (Spearman of rating with each dimension, within-year ranks):\n{within}\n\n"
                f"high on all four (>= {t}):\n{all4}\n{a.filter('all4').select('title', 'year', 'decision', 'rating_mean').sort('rating_mean')}\n\n"
                f"ICLR 2022 novelty scores: submissions {n22.height:,}, with variation {n22v.height:,}\n{novt}\n{nreg}\n\n"
                f"novelty scores by variation decile:\n{dec}\n")
        (out / "summary.txt").write_text(summ)
        print(summ)
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
