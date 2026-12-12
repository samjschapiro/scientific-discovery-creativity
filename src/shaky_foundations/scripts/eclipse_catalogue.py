"""Catalogue of eclipses: references whose audience one later paper took over, and the profile of those papers.

Input: an eclipse_scan run with focal_set: corpus (every canonical corpus paper can be credited). Each eclipse-
flagged pair (reference's citers fell, short of expected, and the citing paper's later citers match its former
audience) has a claim = topic overlap x the citing paper's later citers. Review-like papers are not credited.

  credit share    claim of the primary eclipser / sum of claims of all non-review papers flagged for that reference
  DOMINANT        primary eclipser with credit share >= min_share and the reference had >= min_pre earlier citers:
                  one paper took over the audience, not a wave of many papers

Outputs (output_dir):
  catalogue.csv        every dominant eclipse with reference, eclipser, citers before/after, overlap, credit share
  eclipsers.csv        papers with >= 1 dominant eclipse (count, factor percentiles where available)
  profile.csv          dominant eclipsers vs factor-sample papers of the same publication year, citation decile and
                       testable-reference quintile: mean difference in each factor percentile, bootstrap 95% CI,
                       for the main thresholds and each variant in `variants`
  timeline.csv         dominant eclipses per 1,000 references with an established audience, by eclipse year
  summary.txt
Figures (track figures folder): <run>_profile, <run>_timeline.

    uv run python src/shaky_foundations/scripts/eclipse_catalogue.py configs/shaky_foundations/eclipse_catalogue.yaml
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

from src.shaky_foundations import nature_style as ns
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "scan_dir", "factor_names", "min_share", "min_pre", "variants", "n_boot", "seed", "top_n"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    scan = Path(config["scan_dir"])
    for f in ["pairs.parquet", "papers.parquet", "config.yaml"]:
        if not (scan / f).exists():
            raise FileNotFoundError(f"FATAL: {scan}/{f} missing; run eclipse_scan first")
    if load_config(scan / "config.yaml")["focal_set"] != "corpus":
        raise ValueError("FATAL: scan_dir must be an eclipse_scan run with focal_set: corpus")


def dominant(cand: pl.DataFrame, min_share: float, min_pre: int, min_overlap: float) -> pl.DataFrame:
    """Primary eclipse per reference among candidates with overlap >= min_overlap; keep dominant ones."""
    c = cand.filter(pl.col("overlap") >= min_overlap)
    c = c.with_columns(share=pl.col("claim") / pl.col("claim").sum().over("r"), n_cand=pl.len().over("r"))
    prim = c.sort(["claim", "pid"], descending=[True, False]).unique("r", keep="first", maintain_order=True)
    return prim.filter((pl.col("share") >= min_share) & (pl.col("pre") >= min_pre))


def profile(fs: pl.DataFrame, ecl_pids: pl.Series, names: list[str], n_boot: int, seed: int) -> pl.DataFrame:
    """Mean factor percentile of eclipsers minus the mean of their matching cell (year x citation decile x refs quintile)."""
    d = fs.with_columns(e=pl.col("pid").is_in(ecl_pids.implode()))
    d = d.with_columns([(pl.col(n) - pl.col(n).mean().over("cell")).alias(n + "_dm") for n in names]).filter("e")
    rng = np.random.default_rng(seed)
    rows = []
    for n in names:
        v = d[n + "_dm"].to_numpy()
        boots = [rng.choice(v, len(v)).mean() for _ in range(n_boot)]
        rows.append({"factor": n, "diff": v.mean(), "lo": np.quantile(boots, 0.025), "hi": np.quantile(boots, 0.975), "n": len(v)})
    return pl.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    ns.apply()
    names = config["factor_names"]
    scan = Path(config["scan_dir"])
    scan_overlap = load_config(scan / "config.yaml")["min_overlap"]

    pairs = pl.read_parquet(scan / "pairs.parquet")
    papers = pl.read_parquet(scan / "papers.parquet")
    cand = pairs.filter(pl.col("eclipse") & ~pl.col("review_like")).with_columns(claim=pl.col("overlap") * pl.col("n_post_citers"))
    dom = dominant(cand, config["min_share"], config["min_pre"], scan_overlap)

    meta = papers.select("pid", "title", "year", "cites_total_2025", *names)
    cat = (dom.join(meta, on="pid").with_columns(change=pl.col("post") / pl.col("pre") - 1,
                                                 expected_change=(pl.col("expected") + pl.col("shift")).exp() - 1)
           .sort("cites_total_2025", descending=True))
    cat.select("title", "year", "cites_total_2025", "r_title", "r_year", "pre", "post", "change", "expected_change",
               "overlap", "share", "n_cand", *names).write_csv(out / "catalogue.csv")
    ecl = (dom.group_by("pid").agg(n_eclipsed=pl.len(), refs=pl.col("r_title").str.join(" | "))
           .join(meta, on="pid").sort("cites_total_2025", descending=True))
    ecl.write_csv(out / "eclipsers.csv")

    # Profile against matched factor-sample papers.
    fs = papers.filter(pl.col("in_factor_sample") & (pl.col("n_elig") > 0))
    fs = fs.with_columns(cd=(pl.col("log_citers5").rank().over("year") / pl.len().over("year") * 10).floor(),
                         rq=(pl.col("n_elig").rank().over("year") / pl.len().over("year") * 5).floor())
    fs = fs.with_columns(cell=pl.concat_str(["year", "cd", "rq"], separator="_"))
    specs = [{"label": "main", "min_share": config["min_share"], "min_pre": config["min_pre"], "min_overlap": scan_overlap}]
    specs += [{"label": v["label"], "min_share": v.get("min_share", config["min_share"]), "min_pre": v.get("min_pre", config["min_pre"]),
               "min_overlap": v.get("min_overlap", scan_overlap)} for v in config["variants"]]
    prof = pl.concat([profile(fs, dominant(cand, s["min_share"], s["min_pre"], s["min_overlap"])["pid"].unique(), names,
                              config["n_boot"], config["seed"]).with_columns(spec=pl.lit(s["label"])) for s in specs])
    prof.write_csv(out / "profile.csv")

    # Timeline: dominant eclipses per 1,000 references with an established audience at that year.
    tl = (pairs.group_by("T").agg(n_refs=pl.col("r").n_unique())
          .join(dom.group_by("T").agg(n_dom=pl.len()), on="T", how="left")
          .with_columns(pl.col("n_dom").fill_null(0)).with_columns(per1000=pl.col("n_dom") / pl.col("n_refs") * 1000).sort("T"))
    tl.write_csv(out / "timeline.csv")

    # Figure: profile (single column). Main thresholds in the factor's colour; alternative thresholds in grey.
    fig, ax = plt.subplots(figsize=(ns.SINGLE, 58 * ns.MM), layout="constrained")
    labels = [s["label"] for s in specs]
    for k, lab in enumerate(labels):
        d = prof.filter(pl.col("spec") == lab)
        y = np.arange(len(names)) + (k - (len(labels) - 1) / 2) * 0.15
        main = lab == "main"
        for j, n in enumerate(names):
            r = d.filter(pl.col("factor") == n).row(0, named=True)
            col = ns.FACTOR_COLORS[n] if main else ns.CONTEXT
            ax.plot([r["lo"], r["hi"]], [y[j]] * 2, color=col, lw=1.0 if main else 0.7, solid_capstyle="butt", zorder=3 if main else 2)
            ax.plot(r["diff"], y[j], marker=ns.FACTOR_MARKERS[n], color=col, ms=3.5 if main else 2.2, mec="white", mew=0.3,
                    zorder=4 if main else 2)
    ax.axvline(0, color=ns.MUTED, lw=0.5, ls=ns.DASH)
    ax.set_yticks(range(len(names)), names)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.invert_yaxis()
    ax.set_xlabel("Eclipsers' mean percentile minus that of matched papers")
    ns.save(fig, out, "profile")

    # Figure: timeline (single column).
    t = tl.filter(pl.col("T") >= 1995)
    fig, ax = plt.subplots(figsize=(ns.SINGLE, 45 * ns.MM), layout="constrained")
    half = 1.96 * np.sqrt(t["n_dom"].to_numpy()) / t["n_refs"].to_numpy() * 1000   # Poisson 95% interval
    ax.fill_between(t["T"], np.clip(t["per1000"].to_numpy() - half, 0, None), t["per1000"].to_numpy() + half,
                    color=ns.INK, alpha=0.12, lw=0)
    ax.plot(t["T"], t["per1000"], color=ns.INK, lw=1.0, marker="o", ms=2.4, mec="white", mew=0.3)
    ax.set_ylim(bottom=0)
    ax.set_xlim(1994, 2020)
    ax.set_xlabel("Year of the eclipsing paper")
    ax.set_ylabel("Eclipses per 1,000 references\nwith an established audience")
    ns.save(fig, out, "timeline")

    n_refs = pairs["r"].n_unique()
    n_refs_pre = pairs.filter(pl.col("pre") >= config["min_pre"])["r"].n_unique()
    with pl.Config(tbl_rows=80, tbl_width_chars=260, fmt_str_lengths=60, float_precision=3):
        summ = (f"testable references {n_refs:,} (with >= {config['min_pre']} earlier citers at some focal year: {n_refs_pre:,})\n"
                f"eclipse-flagged non-review candidate pairs {cand.height:,}; references with a candidate {cand['r'].n_unique():,}\n"
                f"dominant eclipses (share >= {config['min_share']}, pre >= {config['min_pre']}): {dom.height:,} references "
                f"({dom.height / n_refs_pre:.3f} of references with that audience); eclipsers {ecl.height:,}; "
                f"eclipsers in factor sample {ecl.filter(pl.col(names[0]).is_not_null()).height:,}\n"
                f"median reference change in citers {cat['change'].median():.3f}; median expected {cat['expected_change'].median():.3f}; "
                f"median age of reference {(dom['T'] - dom['r_year']).median()}; median credit share {dom['share'].median():.2f}\n"
                f"eclipsers with >= 3 eclipses: {ecl.filter(pl.col('n_eclipsed') >= 3).height}\n\n"
                f"profile vs matched factor-sample papers:\n{prof}\n\ntimeline:\n{tl}\n\n"
                f"top {config['top_n']} by eclipser citations:\n"
                f"{cat.select('title', 'year', 'r_title', 'r_year', 'pre', 'post', 'change', 'expected_change', 'share').head(config['top_n'])}\n\n"
                f"eclipsers with most eclipses:\n{ecl.sort('n_eclipsed', 'cites_total_2025', descending=True).select('title', 'year', 'cites_total_2025', 'n_eclipsed').head(config['top_n'])}\n")
        (out / "summary.txt").write_text(summ)
        print(summ)
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
