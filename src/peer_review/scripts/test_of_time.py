"""Test-of-time awards vs the four creativity dimensions.

A test-of-time (retrospective, classic-paper) award is a committee's judgement, ten or more years on, that a paper
defined its area. It is an outcome that is not a citation count. Awarded papers (awards_path, compiled from the
official award pages) are linked to canonical corpus papers by normalised title plus at least one shared author
surname, corpus year within `year_tolerance` of the published year. Then:
  levels   mean within-year factor percentile of awarded papers in the factor sample, share in the top third of
           each factor and of all four
  matched  each awarded paper against the `k_controls` factor-sample papers of the same year nearest to it in
           log total citations to 2025 (awarded papers excluded), so the comparison asks what
           distinguishes an awarded paper from one cited as much. Differences in factor percentiles and in the
           percentiles of the ten measures; bootstrap 95% intervals over awarded papers. Repeated matching on
           five-year citations instead.
Consolidation is built partly from five-year citations, so its matched difference reflects the rest of it: the
Foundation share (citers who cite each other rather than the paper's references) and early vs late citations.

Outputs (output_dir): awards_linked.csv, levels.csv, matched.csv, summary.txt. Figure: <run>_main.

    uv run python src/peer_review/scripts/test_of_time.py configs/peer_review/test_of_time.yaml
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
from src.peer_review.link import norm_title, surname, surnames
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "awards_path", "lacuna_dir", "factor_papers_path", "measures_path", "prescience_path",
            "factor_names", "measures", "measure_labels", "year_range", "year_tolerance", "min_author_overlap",
            "k_controls", "high", "n_boot", "seed"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for key in ["awards_path", "factor_papers_path", "measures_path", "prescience_path"]:
        if not Path(config[key]).exists():
            raise FileNotFoundError(f"FATAL: {config[key]} missing")


def author_surnames(names: str) -> list[str]:
    """'A. Krizhevsky, I. Sutskever and G. E. Hinton' (also ';'-separated) -> distinct surnames."""
    parts = [p.strip() for chunk in names.replace(";", ",").split(",") for p in chunk.split(" and ")]
    return sorted({surname(p) for p in parts if p and surname(p)})


def pct_within_year(df: pl.DataFrame, cols: list[str]) -> pl.DataFrame:
    return df.with_columns([((pl.col(c).rank("average").over("year") - 0.5) / pl.col(c).count().over("year")).alias(f"p_{c}")
                            for c in cols])


def boot_ci(x: np.ndarray, n: int, rng) -> tuple[float, float]:
    b = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(n)]
    return tuple(np.percentile(b, [2.5, 97.5]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    rng = np.random.default_rng(config["seed"])
    st.apply()
    names, meas_cols = config["factor_names"], config["measures"]
    y0, y1 = config["year_range"]
    tol = config["year_tolerance"]

    # Awarded papers: one row per paper (a paper can win more than one award).
    aw = pl.read_csv(config["awards_path"], infer_schema_length=None)
    aw = aw.filter(pl.col("paper_year").is_between(y0, y1)).with_columns(
        tnorm=norm_title(pl.col("paper_title")),
        snames=pl.col("authors").fill_null(pl.col("first_author")).map_elements(author_surnames, return_dtype=pl.List(pl.String)))
    papers = (aw.group_by("tnorm").agg(pl.col("paper_title").first(), pl.col("paper_year").min(),
                                       pl.col("first_author").first(), pl.col("snames").explode().unique(),
                                       awards=pl.concat_str(["award", "award_year"], separator=" ").unique().sort().str.join("; "),
                                       venue=pl.col("venue").first())
              .with_columns(aid=pl.int_range(pl.len())))

    corpus = (pl.read_parquet(Path(config["lacuna_dir"]) / "papers.parquet", columns=["pid", "canonical_pid", "title", "year", "authors"])
              .filter(pl.col("year").is_between(y0 - tol, y1 + tol)).drop_nulls("title")
              .with_columns(tnorm=norm_title(pl.col("title")), c_snames=surnames(pl.col("authors"))))
    canon = corpus.filter(pl.col("pid") == pl.col("canonical_pid")).select(cpid="pid", c_year="year")
    fp = pl.read_parquet(config["factor_papers_path"]).select("pid", "title", "year", "cites_total_2025", "log_citers5",
                                                              "in_factor_sample", *names)
    cand = (papers.join(corpus.select("tnorm", "c_snames", cpid="canonical_pid"), on="tnorm")
            .join(canon, on="cpid").filter((pl.col("c_year") - pl.col("paper_year")).abs() <= tol)
            .with_columns(overlap=pl.col("snames").list.set_intersection("c_snames").list.len())
            .filter(pl.col("overlap") >= config["min_author_overlap"])
            .join(fp.select("pid", "cites_total_2025").rename({"pid": "cpid"}), on="cpid", how="left")
            .sort(["aid", "overlap", "cites_total_2025"], descending=[False, True, True], nulls_last=True)
            .unique("aid", keep="first", maintain_order=True).select("aid", "cpid"))
    linked = papers.join(cand, on="aid", how="left").join(fp.rename({"pid": "cpid"}), on="cpid", how="left")
    linked.drop("snames").sort("paper_year").write_csv(out / "awards_linked.csv")

    # Factor sample with measure percentiles (within year).
    meas = (pl.read_parquet(config["measures_path"]).join(pl.read_parquet(config["prescience_path"]).drop("n_pairs"), on="pid", how="left")
            .with_columns(log_citers5=(pl.col("n_i") + pl.col("n_j") + 1).log(), log_refs=(pl.col("n_refs_total") + 1).log(),
                          cd_nok=pl.when(pl.col("n_i") + pl.col("n_j") > 0).then((pl.col("n_i") - pl.col("n_j")) / (pl.col("n_i") + pl.col("n_j")))))
    fs = (fp.filter("in_factor_sample").drop("log_citers5").join(meas.select("pid", *meas_cols), on="pid", how="left"))
    fs = pct_within_year(fs, meas_cols).with_columns(log_total=pl.col("cites_total_2025").log1p(),
                                                      log_c5=pl.col("log_citers5"))
    awarded = set(linked.drop_nulls("cpid")["cpid"].to_list())
    fs = fs.with_columns(awarded=pl.col("pid").is_in(list(awarded)))
    A = fs.filter("awarded")

    # Levels.
    lev = []
    for n in names:
        x = A[n].to_numpy()
        lo, hi = boot_ci(x, config["n_boot"], rng)
        lev.append({"factor": n, "mean_pct": x.mean(), "ci_lo": lo, "ci_hi": hi, "share_high": (x >= config["high"]).mean()})
    levels = pl.DataFrame(lev)
    levels.write_csv(out / "levels.csv")
    all4 = A.select(pl.all_horizontal([pl.col(n) >= config["high"] for n in names]).mean()).item()

    # Matched comparison.
    rows = []
    pool = fs.filter(~pl.col("awarded"))
    for match_on in ["log_total", "log_c5"]:
        diffs = {c: [] for c in names + [f"p_{m}" for m in meas_cols]}
        for r in A.iter_rows(named=True):
            c = (pool.filter(pl.col("year") == r["year"]).with_columns(d=(pl.col(match_on) - r[match_on]).abs())
                 .sort(["d", "pid"]).head(config["k_controls"]))
            for col in diffs:
                if r[col] is not None and c[col].drop_nulls().len():
                    diffs[col].append(r[col] - c[col].drop_nulls().mean())
        for col, v in diffs.items():
            v = np.array(v)
            lo, hi = boot_ci(v, config["n_boot"], rng)
            rows.append({"match_on": match_on, "variable": col, "label": col if col in names else config["measure_labels"][col[2:]],
                         "diff": v.mean(), "ci_lo": lo, "ci_hi": hi, "n": len(v)})
    matched = pl.DataFrame(rows)
    matched.write_csv(out / "matched.csv")

    # Figure: a, factor percentiles of awarded papers (dots, mean +- CI); b, matched differences (total citations).
    fig, axes = plt.subplots(1, 2, figsize=(st.DOUBLE * 0.85, 62 * st.MM), layout="constrained", gridspec_kw={"width_ratios": [1, 1.5]})
    ax = axes[0]
    for i, n in enumerate(names):
        x = A[n].to_numpy()
        jit = rng.uniform(-0.18, 0.18, len(x))
        ax.scatter(x, i + jit, s=3, color=st.FACTOR_COLORS[n], alpha=0.45, lw=0)
        r = levels.filter(pl.col("factor") == n).row(0, named=True)
        ax.plot([r["ci_lo"], r["ci_hi"]], [i, i], color=st.INK, lw=1.2, zorder=4)
        ax.plot(r["mean_pct"], i, marker=st.FACTOR_MARKERS[n], color=st.FACTOR_COLORS[n], mec=st.INK, mew=0.6, ms=4.5, zorder=5)
    ax.axvline(0.5, color=st.MUTED, lw=0.5, ls=st.DASH, zorder=0)
    ax.set_yticks(range(len(names)), names)
    ax.set_ylim(len(names) - 0.5, -0.5)
    ax.set_xlim(0, 1)
    ax.set_xlabel("Within-year percentile")
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    st.panel_label(ax, "a", dx_pt=50)
    ax = axes[1]
    mm = matched.filter(pl.col("match_on") == "log_total")
    order = names + [f"p_{m}" for m in meas_cols]
    for i, v in enumerate(order):
        r = mm.filter(pl.col("variable") == v).row(0, named=True)
        col = st.FACTOR_COLORS.get(v, st.MUTED)
        ax.plot([r["ci_lo"], r["ci_hi"]], [i, i], color=col, lw=1.0)
        ax.plot(r["diff"], i, marker=st.FACTOR_MARKERS.get(v, "o"), color=col, mec="white", mew=0.3, ms=3.6 if v in names else 3)
    ax.axvline(0, color=st.MUTED, lw=0.5, ls=st.DASH, zorder=0)
    ax.axhline(len(names) - 0.5, color="#e6e5e1", lw=0.6)
    ax.set_yticks(range(len(order)), [r if r in names else config["measure_labels"][r[2:]] for r in order])
    ax.set_ylim(len(order) - 0.5, -0.5)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Awarded minus equally cited papers (percentile points)")
    st.panel_label(ax, "b", dx_pt=80)
    st.save(fig, out, "main")

    cov = linked.select(n_awarded=pl.len(), linked=pl.col("cpid").is_not_null().sum(),
                        in_factor_sample=pl.col("in_factor_sample").fill_null(False).sum())
    with pl.Config(tbl_rows=200, tbl_width_chars=220, float_precision=3, fmt_str_lengths=60):
        summ = (f"awarded papers {y0}-{y1} (deduplicated): {cov}\n"
                f"by award (rows in awards file, {y0}-{y1}): {aw.group_by('award').len().sort('len', descending=True).rows()}\n\n"
                f"levels (factor sample, n = {A.height}):\n{levels}\nshare high (>= {config['high']}) on all four: {all4:.3f}\n\n"
                f"matched on same year and citations (k = {config['k_controls']}):\n{matched}\n\n"
                f"unlinked awarded papers:\n{linked.filter(pl.col('cpid').is_null()).select('paper_year', 'paper_title', 'venue')}\n\n"
                f"linked but outside the factor sample:\n{linked.filter(pl.col('cpid').is_not_null() & ~pl.col('in_factor_sample').fill_null(False)).select('paper_year', 'paper_title')}\n\n"
                f"awarded papers in the factor sample:\n{A.sort(names[3], descending=True).select('year', 'title', *names)}\n")
    (out / "summary.txt").write_text(summ)
    print(summ + f"done -> {out}")


if __name__ == "__main__":
    main()
