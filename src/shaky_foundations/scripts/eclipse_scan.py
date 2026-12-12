"""Reference eclipsing across the whole factor sample: which papers took over the audience of work they cited?

Focal papers are the factor sample (focal_set: factor_sample) or every canonical corpus paper published in
focal_years (focal_set: corpus); in the second case any corpus paper can be credited with an eclipse, and factor
scores are attached where the paper is in the factor sample.

For focal paper p (year T) and each reference r of p inside the corpus (outside references have no year or
citation history here):

  pre_r, post_r   corpus papers citing r in [T - w, T - 1] and [T + 1, T + w]
  growth          log((post_r + 1) / (pre_r + 1))
  expected        median growth of all corpus papers from r's year with a similar pre count (floor(log2(pre)) bin),
                  over the same windows (removes ageing and corpus growth)
  topic shift     median (growth - expected) of all corpus papers with the same audience topic (the most common
                  topic among their pre-window citers; a citer's topic is its most common concept in the frozen
                  `topic_layer`). Removes rises and falls of whole areas. Cells under `min_topic_cell` get no shift.
  excess          growth - expected - topic shift   (excess_global omits the topic shift)
  overlap         cosine similarity between the topic mix of r's pre-window citers and of p's post-window citers:
                  does p serve r's former audience? (No shared-citer requirement: a complete takeover leaves none.)
  co, absorption  descriptive only: papers citing both after T, and co / post_r

A pair is TESTABLE if pre_r >= min_pre. It is an ECLIPSE if testable, r's audience actually shrank (post_r < pre_r),
it fell short of expected by more than `shortfall`, and overlap >= min_overlap. Each eclipsed reference is credited
to one PRIMARY eclipser: the focal paper citing it with the largest overlap x number of post-window citers, among
papers that are not review-like (review_types, a title matching review_title_pattern, or >= review_min_refs
references): surveys cite everything in a declining area and share its audience, but they record a shift rather
than cause it.

Per paper: testable references, eclipses, primary eclipses; joined with factor-score percentiles (recomputed from
the published factor run), year, field and citations.

Outputs (output_dir): pairs.parquet (every testable pair), papers.parquet, primary_eclipses.csv, summary.txt.
Figures (track figures folder): <run>_by_dimension, <run>_by_year.

    uv run python src/shaky_foundations/scripts/eclipse_scan.py configs/shaky_foundations/eclipse_scan.yaml
"""

import argparse
import shutil
import sys
import time
from pathlib import Path

import matplotlib
import numpy as np
import polars as pl

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.data import open_lacuna
from src.shaky_foundations.figures import figure_path
from src.shaky_foundations.scripts.analyze_factors import add_derived
from src.shaky_foundations.scripts.factor_robustness import pct
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "lacuna_dir", "lacuna_package", "measures_path", "extra_measures_paths", "factors_dir",
            "fields_path", "factor_names", "window_years", "min_pre", "min_overlap", "shortfall", "min_topic_cell",
            "topic_layer", "duckdb_temp_dir", "duckdb_memory_limit", "top_n", "top_min_pre", "focal_set", "focal_years", "review_types",
            "review_title_pattern", "review_min_refs"]
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e6e5e1"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [config["measures_path"], *config["extra_measures_paths"]]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")
    if config["focal_set"] not in ("factor_sample", "corpus"):
        raise ValueError("FATAL: focal_set must be 'factor_sample' or 'corpus'")
    if not config["topic_layer"].startswith("f"):
        raise ValueError("FATAL: topic_layer must be a frozen (f*) layer")


def factor_sample(config: dict) -> pl.DataFrame:
    """The published factor sample with factor-score percentiles (must reproduce the factor run)."""
    fdir = Path(config["factors_dir"])
    load = pl.read_csv(fdir / "loadings.csv")
    cols, rot = load["measure"].to_list(), load.drop("measure").to_numpy()
    names = [config["factor_names"][f"F{i + 1}"] for i in range(rot.shape[1])]
    raw = add_derived(pl.read_parquet(config["measures_path"]))
    for extra in config["extra_measures_paths"]:
        raw = raw.join(pl.read_parquet(extra).drop("n_pairs"), on="pid", how="left")
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()).drop_nulls(cols)
    x = pct(df, cols)
    corr = np.corrcoef(x, rowvar=False)
    if not np.allclose(corr, pl.read_csv(fdir / "spearman.csv").drop("measure").to_numpy(), atol=1e-6):
        raise ValueError("FATAL: rebuilt correlation matrix differs from the saved factor run")
    s = ((x - x.mean(0)) / x.std(0)) @ np.linalg.solve(corr, rot)
    s_pct = (np.argsort(np.argsort(s, axis=0), axis=0) + 0.5) / len(s)
    df = df.with_columns([pl.Series(n, s_pct[:, j]) for j, n in enumerate(names)])
    if Path(config["fields_path"]).exists():
        df = df.join(pl.read_parquet(config["fields_path"]).unique("openalex_id").select("openalex_id", "field"),
                     on="openalex_id", how="left")
    else:
        df = df.with_columns(field=pl.lit(None, pl.Utf8))
    return df.select("pid", "year", "title", "field", "cites_total_2025", "log_citers5", *names)


def style(ax):
    ax.tick_params(labelsize=6.5, colors=MUTED, length=0)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]:
        ax.spines[s].set_color(GRID)
    ax.grid(axis="y", color=GRID, lw=0.5)
    ax.set_axisbelow(True)


def save(fig, out, name):
    b = figure_path(out, name)
    for ext, dpi in [("pdf", None), ("png", 300)]:
        fig.savefig(b.with_suffix(f".{ext}"), dpi=dpi, facecolor="white")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    w, min_pre, layer = int(config["window_years"]), int(config["min_pre"]), config["topic_layer"]
    t0 = time.time()
    tick = lambda msg: print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)

    sample = factor_sample(config)
    names = list(config["factor_names"].values())
    tick(f"factor sample: {sample.height:,}")

    con = open_lacuna(config["lacuna_dir"], config["lacuna_package"])
    Path(config["duckdb_temp_dir"]).mkdir(parents=True, exist_ok=True)
    con.execute(f"SET temp_directory = '{config['duckdb_temp_dir']}'; SET memory_limit = '{config['duckdb_memory_limit']}'")
    y0, y1 = config["focal_years"]
    if config["focal_set"] == "corpus":
        con.execute(f"""CREATE TEMP TABLE focal AS SELECT pid, year FROM papers
                        WHERE year BETWEEN {int(y0)} AND {int(y1)} AND (canonical_pid IS NULL OR canonical_pid = pid)""")
    else:
        con.register("focal_df", sample.filter(pl.col("year").is_between(y0, y1)).select("pid", "year").to_arrow())
        con.execute("CREATE TEMP TABLE focal AS SELECT * FROM focal_df")
    meta = con.sql("SELECT f.pid, p.title, f.year, p.cites_total_2025, p.paper_type, p.n_refs_total FROM focal f JOIN papers p USING (pid)").pl()
    meta = meta.with_columns(review_like=pl.col("paper_type").is_in(config["review_types"])
                             | pl.col("title").str.to_lowercase().str.contains(config["review_title_pattern"]).fill_null(False)
                             | (pl.col("n_refs_total").fill_null(0) >= config["review_min_refs"]))
    tick(f"focal papers: {meta.height:,}")

    # Each paper's topic: its most common concept (best extraction run).
    con.execute(f"""
        CREATE TEMP TABLE ptopic AS
        SELECT pid, first({layer} ORDER BY n DESC, {layer}) AS topic FROM
          (SELECT pid, {layer}, count(*) AS n FROM atoms WHERE run_rank = 1 AND {layer} IS NOT NULL GROUP BY ALL)
        GROUP BY pid
    """)
    tick("paper topics")

    # Per focal year T: pre/post citer counts and audience topic for every corpus paper published before T.
    con.execute(f"""
        CREATE TEMP TABLE counts AS
        WITH T AS (SELECT DISTINCT year AS T FROM focal),
             e AS (SELECT T.T, c.cited_pid AS r, c.cited_year AS r_year, c.citing_pid AS q, c.citing_year AS y
                   FROM T JOIN citations c ON c.citing_year BETWEEN T.T - {w} AND T.T + {w} AND c.cited_year <= T.T - 1)
        SELECT T, r, any_value(r_year) AS r_year,
               count(DISTINCT q) FILTER (WHERE y <= T - 1) AS pre,
               count(DISTINCT q) FILTER (WHERE y >= T + 1) AS post
        FROM e GROUP BY T, r
    """)
    tick(f"counts: {con.sql('SELECT count(*) FROM counts').fetchall()[0][0]:,} rows")
    con.execute(f"""
        CREATE TEMP TABLE aud_dist AS
        WITH T AS (SELECT DISTINCT year AS T FROM focal)
        SELECT T.T, c.cited_pid AS r, pt.topic, count(DISTINCT c.citing_pid) AS n FROM T
        JOIN citations c ON c.citing_year BETWEEN T.T - {w} AND T.T - 1 AND c.cited_year <= T.T - 1
        JOIN ptopic pt ON pt.pid = c.citing_pid
        GROUP BY ALL
    """)
    con.execute("CREATE TEMP TABLE audience AS SELECT T, r, first(topic ORDER BY n DESC, topic) AS atopic FROM aud_dist GROUP BY T, r")
    tick("audience topics")
    con.execute(f"""
        CREATE TEMP TABLE base AS
        WITH k AS (SELECT k.*, a.atopic, floor(log2(k.pre))::INT AS bin, ln((k.post + 1.0) / (k.pre + 1.0)) AS growth
                   FROM counts k LEFT JOIN audience a USING (T, r) WHERE k.pre >= {min_pre}),
             g AS (SELECT T, r_year, bin, median(growth) AS expected FROM k GROUP BY ALL),
             kg AS (SELECT k.*, g.expected FROM k JOIN g USING (T, r_year, bin)),
             ts AS (SELECT T, atopic, median(growth - expected) AS shift, count(*) AS n_topic FROM kg
                    WHERE atopic IS NOT NULL GROUP BY ALL HAVING count(*) >= {int(config['min_topic_cell'])})
        SELECT kg.T, kg.r, kg.r_year, kg.pre, kg.post, kg.growth, kg.expected, kg.atopic,
               coalesce(ts.shift, 0) AS shift, ts.n_topic
        FROM kg LEFT JOIN ts USING (T, atopic)
    """)
    tick("baselines")

    # Focal-reference pairs with shared audience.
    con.execute(f"""
        CREATE TEMP TABLE fr AS
        SELECT f.pid AS p, f.year AS T, c.cited_pid AS r FROM focal f JOIN citations c ON c.citing_pid = f.pid
    """)
    con.execute(f"""
        CREATE TEMP TABLE pc AS
        SELECT DISTINCT f.pid AS p, c.citing_pid AS q FROM focal f JOIN citations c ON c.cited_pid = f.pid
        WHERE c.citing_year BETWEEN f.year + 1 AND f.year + {w}
    """)
    con.execute("CREATE TEMP TABLE paud AS SELECT pc.p, pt.topic, count(*) AS n FROM pc JOIN ptopic pt ON pt.pid = pc.q GROUP BY ALL")
    con.execute(f"""
        CREATE TEMP TABLE tp AS
        SELECT fr.p, fr.T, fr.r FROM fr JOIN base b ON b.T = fr.T AND b.r = fr.r
    """)
    con.execute("""
        CREATE TEMP TABLE overlap AS
        WITH dot AS (SELECT tp.p, tp.r, sum(a.n * pa.n) AS d FROM tp
                     JOIN aud_dist a ON a.T = tp.T AND a.r = tp.r JOIN paud pa ON pa.p = tp.p AND pa.topic = a.topic
                     GROUP BY ALL),
             na AS (SELECT tp.p, tp.r, sqrt(sum(a.n * a.n)) AS na FROM tp JOIN aud_dist a ON a.T = tp.T AND a.r = tp.r GROUP BY ALL),
             np2 AS (SELECT p, sqrt(sum(n * n)) AS nb FROM paud GROUP BY p)
        SELECT na.p, na.r, coalesce(dot.d, 0) / (na.na * np2.nb) AS overlap
        FROM na JOIN np2 ON np2.p = na.p LEFT JOIN dot ON dot.p = na.p AND dot.r = na.r
    """)
    tick("audience overlap")
    pairs = con.sql(f"""
        WITH co AS (SELECT tp.p, tp.r, count(DISTINCT pc.q) AS co
                    FROM tp JOIN pc ON pc.p = tp.p JOIN citations c ON c.citing_pid = pc.q AND c.cited_pid = tp.r
                    GROUP BY ALL),
             np AS (SELECT p, count(*) AS n_post_citers FROM pc GROUP BY p)
        SELECT tp.p AS pid, tp.T, tp.r, pr.title AS r_title, b.r_year, b.pre, b.post, b.growth, b.expected, b.shift,
               b.n_topic, coalesce(o.overlap, 0) AS overlap, coalesce(co.co, 0) AS co, coalesce(np.n_post_citers, 0) AS n_post_citers
        FROM tp JOIN base b ON b.T = tp.T AND b.r = tp.r
        JOIN papers pr ON pr.pid = tp.r
        LEFT JOIN overlap o ON o.p = tp.p AND o.r = tp.r
        LEFT JOIN co ON co.p = tp.p AND co.r = tp.r
        LEFT JOIN np ON np.p = tp.p
    """).pl().with_columns(excess_global=pl.col("growth") - pl.col("expected"),
                            excess=pl.col("growth") - pl.col("expected") - pl.col("shift"),
                            absorption=pl.col("co") / pl.col("post").clip(lower_bound=1))
    sf, mo = config["shortfall"], config["min_overlap"]
    shrank = pl.col("post") < pl.col("pre")
    pairs = pairs.with_columns(
        relative=pl.col("excess") < -sf,
        strict=(pl.col("excess") < -sf) & shrank,
        same_audience=pl.col("overlap") >= mo,
        eclipse=(pl.col("excess") < -sf) & shrank & (pl.col("overlap") >= mo),
        eclipse_global=(pl.col("excess_global") < -sf) & shrank & (pl.col("overlap") >= mo))
    pairs = pairs.join(meta.select("pid", "review_like"), on="pid", how="left")
    prim = (pairs.filter(pl.col("eclipse") & ~pl.col("review_like")).with_columns(claim=pl.col("overlap") * pl.col("n_post_citers"))
            .sort(["claim", "pid"], descending=[True, False]).unique("r", keep="first", maintain_order=True).select("pid", "r", primary=pl.lit(True)))
    pairs = pairs.join(prim, on=["pid", "r"], how="left").with_columns(pl.col("primary").fill_null(False))
    pairs.write_parquet(out / "pairs.parquet")
    tick(f"testable pairs: {pairs.height:,}")

    per = pairs.group_by("pid").agg(n_elig=pl.len(), n_eclipsed=pl.col("eclipse").sum(), n_primary=pl.col("primary").sum(),
                                    n_eclipsed_global=pl.col("eclipse_global").sum(), median_excess=pl.col("excess").median())
    papers = (meta.join(sample.drop("title", "year", "cites_total_2025"), on="pid", how="left").join(per, on="pid", how="left")
              .with_columns(pl.col("n_elig").fill_null(0), pl.col("n_primary").fill_null(0), in_factor_sample=pl.col(names[0]).is_not_null())
              .with_columns(any_eclipse=pl.col("n_primary") > 0))
    papers.write_parquet(out / "papers.parquet")
    cov = papers.filter((pl.col("n_elig") > 0) & pl.col("in_factor_sample"))

    # Linear probability model: primary eclipser ~ four dimensions (percentiles) + log(1 + testable refs)
    # + log 5-year citations + year dummies.
    yrs = sorted(cov["year"].unique().to_list())[1:]
    X = np.column_stack([cov[n].to_numpy() for n in names] + [np.log1p(cov["n_elig"].to_numpy()), cov["log_citers5"].to_numpy()]
                        + [(cov["year"] == y).to_numpy().astype(float) for y in yrs] + [np.ones(cov.height)])
    yv = cov["any_eclipse"].to_numpy().astype(float)
    beta, *_ = np.linalg.lstsq(X, yv, rcond=None)
    resid = yv - X @ beta
    XtX_inv = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(XtX_inv @ (X.T * resid ** 2) @ X @ XtX_inv))   # heteroskedasticity-robust (HC0)
    lpm = pl.DataFrame({"term": names + ["log(1 + testable refs)", "log 5-year citations"], "coef": beta[:len(names) + 2],
                        "se": se[:len(names) + 2]})

    # Figure 1: eclipse rate by decile of each dimension (papers with >= 1 eligible reference).
    fig, axes = plt.subplots(1, len(names), figsize=(7.4, 2.2), sharey=True, facecolor="white")
    dec = {}
    for ax, n, col in zip(axes, names, SERIES):
        d = (cov.with_columns(dec=(pl.col(n) * 10).floor().clip(0, 9))
             .group_by("dec").agg(rate=pl.col("any_eclipse").mean(), k=pl.len()).sort("dec"))
        dec[n] = d
        p_, k_ = d["rate"].to_numpy(), d["k"].to_numpy()
        ci = 1.96 * np.sqrt(p_ * (1 - p_) / k_)
        x_ = d["dec"].to_numpy() * 10 + 5
        ax.fill_between(x_, p_ - ci, p_ + ci, color=col, alpha=0.18, lw=0)
        ax.plot(x_, p_, color=col, lw=1.8, marker="o", ms=3)
        ax.set_title(n, fontsize=7.5, color=INK, loc="left")
        ax.set_xticks([0, 50, 100])
        ax.set_xlabel("percentile", fontsize=6.5, color=MUTED)
        style(ax)
    axes[0].set_ylabel("share of papers that are the\nprimary eclipser of a reference", fontsize=7, color=INK)
    fig.tight_layout()
    save(fig, out, "by_dimension")

    # Figure 2: share of eligible references eclipsed, by publication year (topic-matched and corpus-wide baselines).
    by_year = (pairs.group_by("T").agg(n=pl.len(), topic=pl.col("eclipse").mean(), corpus=pl.col("eclipse_global").mean())
               .sort("T"))
    fig, ax = plt.subplots(figsize=(4.6, 2.4), facecolor="white")
    ax.plot(by_year["T"], by_year["topic"], color=SERIES[0], lw=1.8, label="topic-matched baseline")
    ax.plot(by_year["T"], by_year["corpus"], color=SERIES[1], lw=1.4, ls="--", label="corpus-wide baseline")
    ax.set_ylabel("share of testable references\neclipsed", fontsize=7, color=INK)
    ax.set_ylim(bottom=0)
    ax.legend(fontsize=6.5, frameon=False)
    style(ax)
    fig.tight_layout()
    save(fig, out, "by_year")

    # Primary eclipses, most-cited eclipsers first.
    top = (pairs.filter("primary").join(papers.select("pid", "title", "year", "cites_total_2025", *names), on="pid")
           .with_columns(change=pl.col("growth").exp() - 1,
                         expected_change=(pl.col("expected") + pl.col("shift")).exp() - 1)
           .sort("cites_total_2025", descending=True))
    top_cited = top.filter(pl.col("pre") >= config["top_min_pre"]).head(config["top_n"])
    top.select("title", "year", "cites_total_2025", *names, "r_title", "r_year", "pre", "post", "change",
               "expected_change", "overlap", "absorption", "co").write_csv(out / "primary_eclipses.csv")

    by_field = (cov.filter(pl.col("field").is_not_null()).group_by("field")
                .agg(n=pl.len(), rate=pl.col("any_eclipse").mean()).filter(pl.col("n") >= 1500).sort("rate", descending=True))
    oq = pairs["overlap"].quantile
    with pl.Config(tbl_rows=80, tbl_width_chars=260, fmt_str_lengths=60, float_precision=3):
        summ = (f"focal set {config['focal_set']}: {meta.height:,} papers; factor sample {sample.height:,}, "
                f"with >= 1 testable reference {cov.height:,} ({cov.height / sample.height:.1%})\n"
                f"testable pairs {pairs.height:,}; distinct references {pairs['r'].n_unique():,}; review-like focal papers {meta['review_like'].mean():.3f}\n"
                f"overlap quantiles 10/25/50/75/90: {[round(oq(q), 3) for q in (0.1, 0.25, 0.5, 0.75, 0.9)]}\n"
                f"share of pairs: relative shortfall {pairs['relative'].mean():.3f}; + audience shrank {pairs['strict'].mean():.3f}; "
                f"+ same audience = eclipse {pairs['eclipse'].mean():.3f}; corpus-wide baseline eclipse {pairs['eclipse_global'].mean():.3f}\n"
                f"eclipsed references (distinct) {pairs.filter('eclipse')['r'].n_unique():,}; primary eclipsers {cov['any_eclipse'].sum():,}"
                f" ({cov['any_eclipse'].mean():.3f} of papers with a testable reference)\n"
                f"pairs with a topic shift: {pairs['n_topic'].is_not_null().mean():.3f}\n\n"
                f"LPM primary eclipser ~ dimensions + log(1+testable) + log citations + year FE (n = {cov.height:,}):\n{lpm}\n\n"
                + "\n".join(f"{n} deciles:\n{d}" for n, d in dec.items())
                + f"\n\nby field:\n{by_field}\n\nby year:\n{by_year}\n\n"
                f"top {config['top_n']} most-cited primary eclipsers (reference pre >= {config['top_min_pre']}):\n"
                f"{top_cited.select('title', 'year', 'r_title', 'r_year', 'pre', 'post', 'change', 'expected_change', 'overlap', 'co')}\n")
    (out / "summary.txt").write_text(summ)
    print(summ)
    tick(f"done -> {out}")


if __name__ == "__main__":
    main()
