"""Does ICLR peer review favour the four creativity dimensions? Review ratings and decisions vs factor percentiles.

Input: link_iclr submissions (ICLR 2017-2022 submissions matched to corpus papers, with shaky_foundations factor
percentiles where the paper is in the factor sample), the ICLR Database (primary keywords), the corpus (author
histories), shaky_foundations measures (for composites).

Two samples:
  factor     submissions whose paper is in the factor sample: the four varimax factor percentiles.
  composite  submissions whose paper has every measure except the Fang & Evans indices: each dimension is the mean of
             within-year percentiles of its defining measures, re-ranked within year:
               selection = adoption, emergence, prescience; variation = new concept pairs, DSI;
               dispersal = disruption without n_k and (1 - reference count); consolidation = 5-year citations.
             Composite percentiles are computed over every corpus paper with these measures (1990-2019), and checked
             against the factor percentiles where both exist (Spearman, in summary.txt).

Outcomes: mean review rating, z-scored within ICLR year (the rating scale changed in 2020); acceptance (oral,
spotlight or poster = 1; reject or workshop = 0).
Controls: ICLR year, primary keyword (the `top_keywords` most common, else "other"; missing as its own level),
log(1 + number of authors), author prominence = log(1 + most earlier corpus papers by any author before the ICLR
year; names matched lower-cased, so namesakes add noise). Prominence is pre-review; h-indices scraped later are not
used because acceptance raises them.
Models (OLS, standard errors clustered by corpus paper because resubmissions share one):
  A  variation only + controls (variation is measured from content at publication, untouched by the decision)
  B  all four + controls
  C  selection, variation, dispersal + controls (no consolidation: holding fixed citations, which acceptance raises,
     can bias the other citation-linked coefficients)
Samples are also run on the same-year subsample (corpus record dated in the ICLR year): accepted papers are dated
by their proceedings year, most rejected papers by an earlier arXiv preprint, so only the same-year subsample
compares papers dated on the same basis.
Coefficients are the change from the bottom to the top of each percentile. Citation-based dimensions
(consolidation, partly dispersal and selection) are partly consequences of acceptance, so their coefficients mix
reviewer preference with the venue's effect; within-decision correlations (rating vs each dimension among accepted
and among rejected papers, within-year ranks) remove the decision's effect.

Outputs (output_dir): sample.parquet, coefficients.csv, within_decision.csv, all_four.csv, validation.csv, summary.txt.
Figure (track figures folder): <run>_coefficients (model B for the two `figure_samples`).

    uv run python src/peer_review/scripts/review_factors.py configs/peer_review/review_factors.yaml
"""

import argparse
import shutil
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

REQUIRED = ["output_dir", "link_dir", "db_path", "lacuna_dir", "measures_path", "prescience_path", "factor_names",
            "composites", "top_keywords", "all_four_threshold", "decision_classes", "figure_samples"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for key in ["db_path", "measures_path", "prescience_path"]:
        if not Path(config[key]).exists():
            raise FileNotFoundError(f"FATAL: {config[key]} missing")
    if not (Path(config["link_dir"]) / "submissions.parquet").exists():
        raise FileNotFoundError("FATAL: run link_iclr first")
    if set(config["composites"]) != set(config["factor_names"]):
        raise ValueError("FATAL: composites must define every factor")


def composites(measures_path: str, prescience_path: str, spec: dict) -> pl.DataFrame:
    """Composite percentile per dimension for every paper with all component measures."""
    m = pl.read_parquet(measures_path).join(pl.read_parquet(prescience_path).drop("n_pairs"), on="pid", how="left")
    cited = pl.col("n_i") + pl.col("n_j")
    m = m.with_columns(log_citers5=(cited + 1).log(), neg_log_refs=-(pl.col("n_refs_total") + 1).log(),
                       cd_nok=pl.when(cited > 0).then((pl.col("n_i") - pl.col("n_j")) / cited).otherwise(None))
    comps = sorted({c for cs in spec.values() for c in cs})
    m = m.select("pid", "year", *comps).drop_nulls()
    m = year_pct(m, comps)
    m = m.with_columns([pl.mean_horizontal([pl.col(c) for c in cs]).alias(n) for n, cs in spec.items()])
    return year_pct(m.select("pid", "year", *spec), list(spec))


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
    names = config["factor_names"]

    subs = prepare_submissions(config["link_dir"], config["db_path"], config["lacuna_dir"], config["decision_classes"],
                               config["top_keywords"])

    comp = composites(config["measures_path"], config["prescience_path"], config["composites"])
    comp = comp.rename({n: f"{n}_c" for n in names}).rename({"pid": "cpid", "year": "comp_year"})
    subs = subs.join(comp, on="cpid", how="left")
    subs.drop("authors").write_parquet(out / "sample.parquet")

    fs = subs.filter("in_factor_sample")
    cs = subs.filter(pl.col(f"{names[0]}_c").is_not_null())
    val = pl.DataFrame([{"factor": n, "spearman": fs.select(pl.corr(pl.col(n), pl.col(f"{n}_c"), method="spearman")).item(),
                         "n": fs.height} for n in names])
    val.write_csv(out / "validation.csv")

    controls, cats = ["log_authors", "prominence"], ["iclr_year", "keyword"]
    rows = []
    # Same-year subsamples: the paper's corpus record is dated in the ICLR year. Accepted papers are dated by their
    # proceedings (ICLR) year even when an arXiv preprint appeared a year earlier, while most rejected papers are
    # dated by their earlier preprint; within-year percentiles then compare papers dated on different bases (an
    # accepted paper's ideas may already have been taken up from its preprint before its dated year, lowering its
    # novelty and selection). Restricting to papers dated in the ICLR year puts both groups on the same basis.
    same = lambda d: d.filter(pl.col("c_year") == pl.col("year"))
    samples = [("factor", fs, ""), ("composite", cs, "_c"), ("factor, same-year", same(fs), ""),
               ("composite, same-year", same(cs), "_c")]
    for sample, d, sfx in samples:
        xs4 = [n + sfx for n in names]
        for y in ["z_rating", "accept"]:
            for model, xs in [("A", [names[1] + sfx]), ("B", xs4), ("C", xs4[:3])]:
                rows.append(ols(d, y, xs + controls, cats, "cpid").filter(pl.col("term").is_in(xs))
                            .with_columns(sample=pl.lit(sample), outcome=pl.lit(y), model=pl.lit(model),
                                          factor=pl.col("term").str.replace("_c$", "")))
    coef = pl.concat(rows)
    coef.write_csv(out / "coefficients.csv")

    # Within decision: Spearman of rating with each dimension among accepted and among rejected (within-year ranks).
    wrows = []
    for sample, d, sfx in samples:
        d = year_pct(d, ["rating_mean"] + [n + sfx for n in names], by="iclr_year")
        for grp, g in [("accepted", d.filter(pl.col("accept") == 1)), ("not accepted", d.filter(pl.col("accept") == 0))]:
            for n in names:
                r = g.select(pl.corr(pl.col("rating_mean"), pl.col(n + sfx))).item()
                k = g.height
                wrows.append({"sample": sample, "group": grp, "factor": n, "rho": r, "se": (1 - r ** 2) / np.sqrt(k - 3), "n": k})
    within = pl.DataFrame(wrows)
    within.write_csv(out / "within_decision.csv")

    # Papers high on all four.
    t = config["all_four_threshold"]
    a4 = []
    for sample, d, sfx in samples:
        d = d.with_columns(all4=pl.all_horizontal([pl.col(n + sfx) >= t for n in names]),
                           rating_pct=(pl.col("rating_mean").rank("average").over("iclr_year") - 0.5) / pl.len().over("iclr_year"))
        h = d.filter("all4")
        a4.append({"sample": sample, "n": d.height, "n_all4": h.height, "accept_rate_all4": h["accept"].mean(),
                   "accept_rate_others": d.filter(~pl.col("all4"))["accept"].mean(), "rating_pct_all4": h["rating_pct"].mean()})
    all4 = pl.DataFrame(a4)
    all4.write_csv(out / "all_four.csv")

    # Figure: model B coefficients, rating (a) and acceptance (b); factor sample filled, composite sample hollow.
    fig, axes = plt.subplots(1, 2, figsize=(st.ONE_HALF, 50 * st.MM), layout="constrained", sharey=True)
    for ax, y, lab, letter in [(axes[0], "z_rating", "Effect on review rating (s.d.)", "a"),
                               (axes[1], "accept", "Effect on acceptance probability", "b")]:
        for j, (sample, off, fill) in enumerate([(config["figure_samples"][0], -0.13, True), (config["figure_samples"][1], 0.13, False)]):
            d = coef.filter((pl.col("outcome") == y) & (pl.col("model") == "B") & (pl.col("sample") == sample))
            for i, n in enumerate(names):
                r = d.filter(pl.col("factor") == n).row(0, named=True)
                c = st.FACTOR_COLORS[n]
                ax.plot([r["coef"] - 1.96 * r["se"], r["coef"] + 1.96 * r["se"]], [i + off] * 2, color=c, lw=0.9)
                ax.plot(r["coef"], i + off, marker=st.FACTOR_MARKERS[n], color=c, mfc=c if fill else "white", mec=c, ms=3.4, mew=0.7)
        ax.axvline(0, color=st.MUTED, lw=0.5, ls=st.DASH, zorder=0)
        ax.set_xlabel(lab)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        st.panel_label(ax, letter, dx_pt=8 if letter == "b" else 52)
    axes[0].set_yticks(range(len(names)), names)
    axes[0].invert_yaxis()
    hs = [plt.Line2D([], [], color=st.INK, marker="o", ls="", ms=3.4, mfc=st.INK),
          plt.Line2D([], [], color=st.INK, marker="o", ls="", ms=3.4, mfc="white")]
    nfig = {k: d.height for k, d, _ in samples}
    fig.legend(hs, [f"Factor scores (n = {nfig[config['figure_samples'][0]]:,})", f"Composite scores (n = {nfig[config['figure_samples'][1]]:,})"],
               loc="outside upper center", ncol=2)
    st.save(fig, out, "coefficients")

    with pl.Config(tbl_rows=80, tbl_width_chars=220, float_precision=3):
        summ = (f"submissions with ratings {subs.height:,}; factor sample {fs.height:,} ({fs['cpid'].n_unique():,} papers); "
                f"composite sample {cs.height:,} ({cs['cpid'].n_unique():,} papers)\n"
                f"factor sample by decision: {fs['decision_class'].value_counts().sort('decision_class').rows()}\n"
                f"composite sample by decision: {cs['decision_class'].value_counts().sort('decision_class').rows()}\n"
                f"composite sample by ICLR year: {cs['year'].value_counts().sort('year').rows()}\n\n"
                f"composite vs factor percentile (factor sample):\n{val}\n\n"
                f"coefficients (bottom-to-top of each percentile; SE clustered by paper):\n{coef.select('sample', 'outcome', 'model', 'factor', 'coef', 'se', 'n', 'clusters')}\n\n"
                f"within decision (Spearman of rating with each dimension, within-year ranks):\n{within}\n\n"
                f"high on all four (>= {t}):\n{all4}\n")
        (out / "summary.txt").write_text(summ)
        print(summ)
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
