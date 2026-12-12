"""Factor profiles: many paper-level variables (not used to build the factors) by decile of each of the four factors.

For every paper in the factor sample (with factor-score percentiles, from an eclipse_scan run's papers.parquet), we
compute the variables below from the corpus, then plot the mean of each by decile of each factor (four lines per
panel, one figure per group). Each variable is year-adjusted (paper's value minus its publication year's mean, plus
the overall mean) so that differences in publication year do not drive the profiles. Variables that change
mechanically with a count (breadth, self-citation shares, outside-topic share) are compared with papers with a
similar number of references or citers (log2 bins) within the same year (COUNT_ADJUST).

Team and venue
  log_authors          log number of authors
  career_years         mean years since each author's first corpus paper
  team_prior_papers    mean number of earlier corpus papers per author (log 1 +)
  has_newcomer         at least one author with no earlier corpus paper
  conference           paper_type is conference_paper
  preprint             has an arXiv id
What it builds on (in-corpus references)
  ref_age              median age of references (years)
  old_ref_share        share of references at least 10 years old
  ref_popularity       median number of citers a reference had before the paper (log 1 +)
  ref_breadth          effective number of topics among references, vs papers with as many references
  self_ref_share       share of references sharing an author with the paper
  internal_ref_share   share of the paper's references that are in the corpus
  ref_shrank_share     share of established references whose citers fell in the next five years (eclipse_scan)
Who uses it (citers in the five years after)
  citer_impact         median long-run citations of citing papers (log 1 +)
  citer_top10          share of citing papers in the top 10% of their year by citations
  self_cite_share      share of citing papers sharing an author with the paper
  outside_topic_share  share of citing papers whose main topic differs from the paper's
  citer_breadth        effective number of topics among citers, vs papers with as many citers
How citations unfold (papers at least `dynamics_years` old; years counted from publication)
  early_share          share of the first `dynamics_years` years' citations that came in years 0-2
  late_share           share that came in the second half of that period
  peak_year            year of the most citations within that period
  longrun_pct          long-run citations (2025) as a within-year percentile
Other novelty and content measures
  atypical_pairs       minus the 10th-percentile PMI of the paper's concept pairs (higher = more atypical pairs)
  n_concepts           number of distinct concepts (log)
  analogy              strongest transfer of an established mechanism to a far problem (analogy run)
  new_mech_share       share of the paper's mechanisms not established anywhere before
Eclipses
  eclipser             dominant eclipser of at least one reference (eclipse_catalogue)
Fields (share of papers; OpenAlex field)
  field_<name>         one indicator per field in `fields`

Outputs (output_dir): variables.parquet, deciles.csv, contrasts.csv, summary.txt.
Figures (track figures folder): <run>_<group> for each group, <run>_overview (top minus bottom decile, in SDs).

    uv run python src/shaky_foundations/scripts/factor_profiles.py configs/shaky_foundations/factor_profiles.yaml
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
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.data import open_lacuna
from src.shaky_foundations import nature_style as ns
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "scan_dir", "catalogue_dir", "lacuna_dir", "lacuna_package", "measures_path", "analogy_path",
            "fields_path", "factor_names", "window_years", "dynamics_years", "old_ref_years", "topic_layer", "fields",
            "groups", "duckdb_temp_dir", "duckdb_memory_limit"]
# Variables that change mechanically with a count: compare with papers with a similar count (log2 bins, same year).
COUNT_ADJUST = {"ref_breadth": "n_refs_in", "citer_breadth": "n_citers", "self_ref_share": "n_refs_in",
                "self_cite_share": "n_citers", "outside_topic_share": "n_citers"}


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [Path(config["scan_dir"]) / "papers.parquet", Path(config["scan_dir"]) / "pairs.parquet",
              Path(config["catalogue_dir"]) / "eclipsers.csv", config["measures_path"], config["analogy_path"], config["fields_path"]]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")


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
    t0 = time.time()
    tick = lambda msg: print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)
    names, w, D, layer = config["factor_names"], int(config["window_years"]), int(config["dynamics_years"]), config["topic_layer"]

    scan = Path(config["scan_dir"])
    sample = pl.read_parquet(scan / "papers.parquet").select("pid", "year", "field", *names)
    con = open_lacuna(config["lacuna_dir"], config["lacuna_package"])
    Path(config["duckdb_temp_dir"]).mkdir(parents=True, exist_ok=True)
    con.execute(f"SET temp_directory = '{config['duckdb_temp_dir']}'; SET memory_limit = '{config['duckdb_memory_limit']}'")
    con.register("focal_df", sample.select("pid", "year").to_arrow())
    con.execute("CREATE TEMP TABLE focal AS SELECT pid AS p, year AS T FROM focal_df")
    con.execute(f"""CREATE TEMP TABLE ptopic AS SELECT pid, first({layer} ORDER BY n DESC, {layer}) AS topic FROM
                    (SELECT pid, {layer}, count(*) AS n FROM atoms WHERE run_rank = 1 AND {layer} IS NOT NULL GROUP BY ALL)
                    GROUP BY pid""")
    con.execute("""CREATE TEMP TABLE auth AS SELECT DISTINCT pid, lower(trim(a)) AS author FROM
                   (SELECT pid, unnest(authors) AS a FROM papers) WHERE a IS NOT NULL AND length(trim(a)) > 1""")
    con.execute("CREATE TEMP TABLE ay AS SELECT au.author, p.year, count(*) AS n FROM auth au JOIN papers p ON p.pid = au.pid GROUP BY ALL")
    con.execute("""CREATE TEMP TABLE cpct AS SELECT pid, year, ln(1 + coalesce(cites_total_2025, 0)) AS lc,
                   percent_rank() OVER (PARTITION BY year ORDER BY coalesce(cites_total_2025, 0)) AS pr FROM papers""")
    tick("setup")

    # Team and venue.
    team = con.sql("""
        WITH fa AS (SELECT f.p, f.T, au.author FROM focal f JOIN auth au ON au.pid = f.p),
             hist AS (SELECT fa.p, fa.author, min(ay.year) AS y0, coalesce(sum(ay.n) FILTER (WHERE ay.year < fa.T), 0) AS prior, any_value(fa.T) AS T
                      FROM fa JOIN ay ON ay.author = fa.author GROUP BY fa.p, fa.author)
        SELECT p AS pid, avg(T - y0) AS career_years, avg(ln(1 + prior)) AS team_prior_papers,
               max((prior = 0)::INT) AS has_newcomer FROM hist GROUP BY p
    """).pl()
    meta = con.sql("""SELECT f.p AS pid, ln(greatest(p.n_authors, 1)) AS log_authors, (p.paper_type = 'conference_paper')::INT AS conference,
                      (p.arxiv_id IS NOT NULL)::INT AS preprint, p.n_refs_internal / nullif(p.n_refs_total, 0) AS internal_ref_share
                      FROM focal f JOIN papers p ON p.pid = f.p""").pl()
    tick("team")

    # References.
    con.execute("CREATE TEMP TABLE refs AS SELECT f.p, f.T, c.cited_pid AS r, c.cited_year AS ry FROM focal f JOIN citations c ON c.citing_pid = f.p")
    con.execute("""CREATE TEMP TABLE rcy AS SELECT c.cited_pid AS r, c.citing_year AS y, count(*) AS n FROM citations c
                   WHERE c.cited_pid IN (SELECT DISTINCT r FROM refs) GROUP BY ALL""")
    refs = con.sql(f"""
        WITH pop AS (SELECT rf.p, rf.r, coalesce(sum(rc.n) FILTER (WHERE rc.y < rf.T), 0) AS before
                     FROM refs rf LEFT JOIN rcy rc ON rc.r = rf.r GROUP BY rf.p, rf.r),
             selfr AS (SELECT DISTINCT rf.p, rf.r FROM refs rf JOIN auth a1 ON a1.pid = rf.p JOIN auth a2 ON a2.pid = rf.r AND a2.author = a1.author),
             top AS (SELECT rf.p, pt.topic, count(*) AS n FROM refs rf JOIN ptopic pt ON pt.pid = rf.r GROUP BY ALL),
             ent AS (SELECT p, exp(-sum((n / tot) * ln(n / tot))) AS ref_breadth FROM
                     (SELECT p, n, sum(n) OVER (PARTITION BY p) AS tot FROM top) GROUP BY p)
        SELECT rf.p AS pid, count(*) AS n_refs_in, median(rf.T - rf.ry) AS ref_age,
               avg((rf.T - rf.ry >= {int(config['old_ref_years'])})::INT) AS old_ref_share,
               median(ln(1 + pop.before)) AS ref_popularity, avg((selfr.r IS NOT NULL)::INT) AS self_ref_share,
               any_value(ent.ref_breadth) AS ref_breadth
        FROM refs rf JOIN pop ON pop.p = rf.p AND pop.r = rf.r LEFT JOIN selfr ON selfr.p = rf.p AND selfr.r = rf.r
        LEFT JOIN ent ON ent.p = rf.p GROUP BY rf.p
    """).pl()
    tick("references")

    # Citers in the five years after.
    con.execute(f"""CREATE TEMP TABLE cit AS SELECT DISTINCT f.p, f.T, c.citing_pid AS q, c.citing_year AS y FROM focal f
                    JOIN citations c ON c.cited_pid = f.p WHERE c.citing_year BETWEEN f.T + 1 AND f.T + {w}""")
    citers = con.sql("""
        WITH selfc AS (SELECT DISTINCT ci.p, ci.q FROM cit ci JOIN auth a1 ON a1.pid = ci.p JOIN auth a2 ON a2.pid = ci.q AND a2.author = a1.author),
             top AS (SELECT ci.p, pt.topic, count(*) AS n FROM cit ci JOIN ptopic pt ON pt.pid = ci.q GROUP BY ALL),
             ent AS (SELECT p, exp(-sum((n / tot) * ln(n / tot))) AS citer_breadth FROM
                     (SELECT p, n, sum(n) OVER (PARTITION BY p) AS tot FROM top) GROUP BY p),
             outside AS (SELECT ci.p, avg((qt.topic <> pt.topic)::INT) AS outside_topic_share FROM cit ci
                         JOIN ptopic qt ON qt.pid = ci.q JOIN ptopic pt ON pt.pid = ci.p GROUP BY ci.p)
        SELECT ci.p AS pid, count(*) AS n_citers, median(cp.lc) AS citer_impact, avg((cp.pr >= 0.9)::INT) AS citer_top10,
               avg((selfc.q IS NOT NULL)::INT) AS self_cite_share, any_value(o.outside_topic_share) AS outside_topic_share,
               any_value(ent.citer_breadth) AS citer_breadth
        FROM cit ci JOIN cpct cp ON cp.pid = ci.q LEFT JOIN selfc ON selfc.p = ci.p AND selfc.q = ci.q
        LEFT JOIN outside o ON o.p = ci.p LEFT JOIN ent ON ent.p = ci.p GROUP BY ci.p
    """).pl()
    tick("citers")

    # Citation dynamics for papers at least D years old (corpus citations by year since publication).
    maxy = con.sql("SELECT max(citing_year) FROM citations WHERE citing_year <= 2025").fetchall()[0][0]
    dyn = con.sql(f"""
        WITH k AS (SELECT f.p, c.citing_year - f.T AS k, count(*) AS n FROM focal f JOIN citations c ON c.cited_pid = f.p
                   WHERE f.T + {D} <= {maxy} AND c.citing_year BETWEEN f.T AND f.T + {D} - 1 GROUP BY ALL),
             s AS (SELECT p, sum(n) AS tot, sum(n) FILTER (WHERE k <= 2) AS early, sum(n) FILTER (WHERE k >= {D // 2}) AS late,
                   first(k ORDER BY n DESC, k) AS peak_year FROM k GROUP BY p)
        SELECT p AS pid, coalesce(early, 0) / tot AS early_share, coalesce(late, 0) / tot AS late_share, peak_year FROM s WHERE tot >= 5
    """).pl()
    longrun = con.sql("SELECT f.p AS pid, cp.pr AS longrun_pct FROM focal f JOIN cpct cp ON cp.pid = f.p").pl()
    tick("dynamics")

    # Other measures.
    m = pl.read_parquet(config["measures_path"]).select("pid", atypical_pairs=-pl.col("pmi_p10"),
                                                        n_concepts=pl.col("n_unique_concepts").cast(pl.Float64).log())
    an = pl.read_parquet(config["analogy_path"]).select("pid", analogy=pl.col("analogy_wmean_max"),
                                                        new_mech_share=pl.col("n_mech_new") / pl.col("n_mech_scored"))
    pairs = pl.read_parquet(scan / "pairs.parquet")
    shrank = pairs.group_by("pid").agg(ref_shrank_share=(pl.col("post") < pl.col("pre")).mean())
    ecl = pl.read_csv(Path(config["catalogue_dir"]) / "eclipsers.csv").select("pid").unique().with_columns(eclipser=pl.lit(1))

    df = sample
    for t in [team, meta, refs, citers, dyn, longrun, m, an, shrank, ecl]:
        df = df.join(t, on="pid", how="left")
    df = df.with_columns(pl.col("eclipser").fill_null(0))
    for f in config["fields"]:
        df = df.with_columns(pl.when(pl.col("field").is_null()).then(None).otherwise((pl.col("field") == f).cast(pl.Int8))
                             .alias("field_" + f.lower().replace(" ", "_").replace(",", "")))
    df.write_parquet(out / "variables.parquet")
    tick(f"variables: {df.height:,} papers, {len(df.columns)} columns")

    variables = [v["col"] for g in config["groups"] for v in g["vars"]]
    labels = {v["col"]: v["label"] for g in config["groups"] for v in g["vars"]}
    missing = [v for v in variables if v not in df.columns]
    if missing:
        raise ValueError(f"FATAL: variables not computed: {missing}")

    # Year adjustment (and count adjustment for breadth).
    adj = df
    for v in variables:
        keys = ["year"]
        if v in COUNT_ADJUST:
            adj = adj.with_columns(pl.col(COUNT_ADJUST[v]).cast(pl.Float64).log(2).floor().alias("_bin"))
            keys = ["year", "_bin"]
        adj = adj.with_columns((pl.col(v) - pl.col(v).mean().over(keys) + pl.col(v).mean()).alias(v))
    rows = []
    for n in names:
        a = adj.with_columns(dec=(pl.col(n) * 10).floor().clip(0, 9))
        for v in variables:
            d = a.drop_nulls(v).group_by("dec").agg(mean=pl.col(v).mean(), se=pl.col(v).std() / pl.len().sqrt(), k=pl.len())
            rows.append(d.with_columns(var=pl.lit(v), factor=pl.lit(n)))
    dec = pl.concat(rows).sort("var", "factor", "dec")
    dec.write_csv(out / "deciles.csv")
    sds = {v: adj[v].std() for v in variables}
    con_rows = []
    for v in variables:
        for n in names:
            d = dec.filter((pl.col("var") == v) & (pl.col("factor") == n)).sort("dec")
            con_rows.append({"var": v, "factor": n, "top_minus_bottom": d["mean"][-1] - d["mean"][0],
                             "in_sd": (d["mean"][-1] - d["mean"][0]) / sds[v], "n": int(d["k"].sum())})
    contrasts = pl.DataFrame(con_rows)
    contrasts.write_csv(out / "contrasts.csv")

    # One figure per group: double column, four panels per row, lettered; year-adjusted means with 95% intervals.
    for g in config["groups"]:
        vs = g["vars"]
        ncol = 4
        nrow = int(np.ceil(len(vs) / ncol))
        fig, axes = plt.subplots(nrow, ncol, figsize=(ns.DOUBLE, (38 * nrow + 8) * ns.MM), layout="constrained", squeeze=False)
        for idx, (ax, v) in enumerate(zip(axes.flat, vs)):
            for n in names:
                d = dec.filter((pl.col("var") == v["col"]) & (pl.col("factor") == n)).sort("dec")
                x, y, se = d["dec"].to_numpy() + 1, d["mean"].to_numpy(), d["se"].to_numpy()
                ax.fill_between(x, y - 1.96 * se, y + 1.96 * se, color=ns.FACTOR_COLORS[n], alpha=0.2, lw=0)
                ax.plot(x, y, color=ns.FACTOR_COLORS[n], marker=ns.FACTOR_MARKERS[n], ms=2.2, lw=0.9, mec="white", mew=0.3)
            ns.decile_axis(ax)
            ax.set_ylabel(v["label"])
            ns.panel_label(ax, "abcdefghijkl"[idx], dx_pt=40)
        for ax in axes.flat[len(vs):]:
            ax.axis("off")
        fig.get_layout_engine().set(h_pad=2 * ns.MM, w_pad=1.5 * ns.MM, wspace=0.08, hspace=0.12,
                                    rect=(0, 0, 1, 1 - 6 / (38 * nrow + 8)))
        ns.factor_legend(fig, names, y=1.0)
        ns.save(fig, out, g["key"])

    # Overview: top minus bottom decile in SDs, every variable x factor (1.5 column).
    M = np.array([[contrasts.filter((pl.col("var") == v) & (pl.col("factor") == n))["in_sd"][0] for n in names] for v in variables])
    lim = 1.0   # colour saturates at 1 s.d. so that moderate differences stay visible; the numbers give exact values
    fig, ax = plt.subplots(figsize=(ns.ONE_HALF, min(ns.MAX_HEIGHT, (3.4 * len(variables) + 14) * ns.MM)), layout="constrained")
    im = ax.imshow(M, cmap=LinearSegmentedColormap.from_list("div", ns.DIVERGING), vmin=-lim, vmax=lim, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, f"{M[i, j]:+.2f}".replace("-", "\u2212"), ha="center", va="center", fontsize=5,
                    color=ns.INK, weight="bold" if abs(M[i, j]) >= 0.3 else "normal")
    ax.set_xticks(range(len(names)), names)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(variables)), [labels[v].replace("\n", " ") for v in variables], fontsize=5.5)
    ax.tick_params(length=0)
    for s_ in ax.spines.values():
        s_.set_visible(False)
    y = -0.5
    for g in config["groups"]:
        y += len(g["vars"])
        ax.axhline(y, color="white", lw=1.5)
    cb = fig.colorbar(im, ax=ax, shrink=0.25, aspect=12, pad=0.02, extend="both")
    cb.set_label("Top minus bottom decile (s.d.)", fontsize=5.5)
    cb.ax.tick_params(labelsize=5, width=0.4, length=1.5)
    cb.outline.set_linewidth(0.4)
    ns.save(fig, out, "overview")

    with pl.Config(tbl_rows=300, tbl_width_chars=200, float_precision=3):
        cov = df.select([pl.col(v).is_not_null().mean().round(3).alias(v) for v in variables])
        summ = (f"papers {df.height:,}\ncoverage: {cov.row(0, named=True)}\n\n"
                f"top minus bottom decile (year-adjusted), in SDs:\n{contrasts.pivot(on='factor', index='var', values='in_sd')}\n\n"
                f"top minus bottom decile, raw units:\n{contrasts.pivot(on='factor', index='var', values='top_minus_bottom')}\n")
        (out / "summary.txt").write_text(summ)
        print(summ)
    tick(f"done -> {out}")


if __name__ == "__main__":
    main()
