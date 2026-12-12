"""Where does a paper's audience come from? Within-reference comparisons of several audience outcomes.

Extends eclipse_audience.py (later citers' topic match with a reference's earlier citers) with more outcomes for the
same paper-reference pairs (focal paper p, year T, in-corpus reference r; pairs from an eclipse_scan run):

  topic_match     cosine similarity of topic mixes: r's citers in [T-w, T-1] vs p's citers in [T+1, T+w]
                  (a paper's topic = its most common concept in `topic_layer`)
  own_match       the same similarity, but between r's earlier citers and p's OWN concepts (all of p's atoms in
                  `topic_layer`): does p itself sit in the reference's area?
  people_match    share of p's later citers with at least one author who cited r in [T-w, T-1] (authors matched by
                  lower-cased name; authors of p and of r excluded on both sides, so self-citation lines do not count)
  breadth         effective number of topics among p's later citers (exp of the topic entropy); log_breadth its log;
                  breadth_adj = log_breadth minus the mean for papers with a similar number of later citers
  newcomers       share of p's later citers none of whose authors had an earlier paper in the corpus
  drift           own_match - topic_match: how much further from r's former audience p's audience sits than p itself

Each outcome is compared among papers citing the SAME reference: by decile of each factor (outcome minus the
reference's mean) and by OLS with reference fixed effects, factor percentiles, log 5-year citations, log later
citers, field and year dummies; model B adds the share of p's later citers who also cite r. SEs clustered by
reference.

Outputs (output_dir): outcomes.parquet (pair-level), coefficients.csv, deciles.csv, summary.txt.
Figure (track figures folder): <run>_deciles.

    uv run python src/shaky_foundations/scripts/audience_outcomes.py configs/shaky_foundations/audience_outcomes.yaml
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
from src.shaky_foundations import nature_style as ns
from src.shaky_foundations.scripts.eclipse_audience import decile_means, within_ols
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "scan_dir", "lacuna_dir", "lacuna_package", "factor_names", "window_years", "topic_layer",
            "min_post_citers", "outcomes", "duckdb_temp_dir", "duckdb_memory_limit"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for f in ["pairs.parquet", "papers.parquet"]:
        if not (Path(config["scan_dir"]) / f).exists():
            raise FileNotFoundError(f"FATAL: {config['scan_dir']}/{f} missing; run eclipse_scan first")
    if not config["topic_layer"].startswith("f"):
        raise ValueError("FATAL: topic_layer must be a frozen (f*) layer")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"] + ("_debug" if args.debug else ""), overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    ns.apply()
    t0 = time.time()
    tick = lambda msg: print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)
    names, w, layer = config["factor_names"], int(config["window_years"]), config["topic_layer"]
    labels = config["outcomes"]   # {column: panel title}
    outcomes = list(labels)

    scan = Path(config["scan_dir"])
    papers = pl.read_parquet(scan / "papers.parquet")
    pairs = (pl.read_parquet(scan / "pairs.parquet").join(papers.select("pid", "field", "log_citers5", *names), on="pid")
             .filter(pl.col("n_post_citers") >= config["min_post_citers"]))
    if args.debug:
        pairs = pairs.filter(pl.col("r").hash(0) % 20 == 0)
    tick(f"pairs: {pairs.height:,}")

    con = open_lacuna(config["lacuna_dir"], config["lacuna_package"])
    Path(config["duckdb_temp_dir"]).mkdir(parents=True, exist_ok=True)
    con.execute(f"SET temp_directory = '{config['duckdb_temp_dir']}'; SET memory_limit = '{config['duckdb_memory_limit']}'")
    con.register("tp_df", pairs.select(p="pid", T="T", r="r").to_arrow())
    con.execute("CREATE TEMP TABLE tp AS SELECT * FROM tp_df")
    con.execute("CREATE TEMP TABLE tr AS SELECT DISTINCT T, r FROM tp")
    con.execute("CREATE TEMP TABLE fp AS SELECT DISTINCT p, T FROM tp")
    con.execute(f"""CREATE TEMP TABLE ptopic AS SELECT pid, first({layer} ORDER BY n DESC, {layer}) AS topic FROM
                    (SELECT pid, {layer}, count(*) AS n FROM atoms WHERE run_rank = 1 AND {layer} IS NOT NULL GROUP BY ALL)
                    GROUP BY pid""")
    # r's earlier citers (and their topic mix); p's later citers (and theirs); p's own concepts.
    con.execute(f"""CREATE TEMP TABLE rpre AS SELECT DISTINCT tr.T, tr.r, c.citing_pid AS q FROM tr
                    JOIN citations c ON c.cited_pid = tr.r AND c.citing_year BETWEEN tr.T - {w} AND tr.T - 1""")
    con.execute(f"""CREATE TEMP TABLE ppost AS SELECT DISTINCT fp.p, c.citing_pid AS q, c.citing_year AS y FROM fp
                    JOIN citations c ON c.cited_pid = fp.p AND c.citing_year BETWEEN fp.T + 1 AND fp.T + {w}""")
    con.execute("CREATE TEMP TABLE aud AS SELECT rp.T, rp.r, pt.topic, count(*) AS n FROM rpre rp JOIN ptopic pt ON pt.pid = rp.q GROUP BY ALL")
    con.execute("CREATE TEMP TABLE paud AS SELECT pp.p, pt.topic, count(*) AS n FROM ppost pp JOIN ptopic pt ON pt.pid = pp.q GROUP BY ALL")
    con.execute(f"""CREATE TEMP TABLE own AS SELECT a.pid AS p, a.{layer} AS topic, count(*) AS n FROM atoms a
                    WHERE a.run_rank = 1 AND a.{layer} IS NOT NULL AND a.pid IN (SELECT p FROM fp) GROUP BY ALL""")
    tick("audiences")

    def cosine(left: str, key: str) -> pl.DataFrame:
        """Cosine between aud(T, r) and a per-paper topic histogram table `left`(p, topic, n), for every pair."""
        return con.sql(f"""
            WITH dot AS (SELECT tp.p, tp.r, sum(a.n * b.n) AS d FROM tp JOIN aud a ON a.T = tp.T AND a.r = tp.r
                         JOIN {left} b ON b.p = tp.p AND b.topic = a.topic GROUP BY ALL),
                 na AS (SELECT T, r, sqrt(sum(n * n)) AS na FROM aud GROUP BY ALL),
                 nb AS (SELECT p, sqrt(sum(n * n)) AS nb FROM {left} GROUP BY p)
            SELECT tp.p AS pid, tp.r, coalesce(dot.d, 0) / (na.na * nb.nb) AS {key}
            FROM tp JOIN na ON na.T = tp.T AND na.r = tp.r JOIN nb ON nb.p = tp.p LEFT JOIN dot ON dot.p = tp.p AND dot.r = tp.r
        """).pl()

    own = cosine("own", "own_match")
    tick("own match")

    # Authors (lower-cased names). Exclude the authors of p and of r from both sides.
    con.execute("""CREATE TEMP TABLE auth AS SELECT DISTINCT pid, lower(trim(a)) AS author FROM
                   (SELECT pid, unnest(authors) AS a FROM papers) WHERE a IS NOT NULL AND length(trim(a)) > 1""")
    con.execute("""CREATE TEMP TABLE pre_auth AS SELECT DISTINCT rp.T, rp.r, au.author FROM rpre rp JOIN auth au ON au.pid = rp.q
                   WHERE au.author NOT IN (SELECT author FROM auth WHERE pid = rp.r)""")
    con.execute("CREATE TEMP TABLE post_auth AS SELECT DISTINCT pp.p, pp.q, au.author FROM ppost pp JOIN auth au ON au.pid = pp.q")
    people = con.sql("""
        WITH hit AS (SELECT DISTINCT tp.p, tp.r, pa.q FROM tp JOIN post_auth pa ON pa.p = tp.p
                     JOIN pre_auth ra ON ra.T = tp.T AND ra.r = tp.r AND ra.author = pa.author
                     WHERE pa.author NOT IN (SELECT author FROM auth WHERE pid = tp.p)
                       AND pa.author NOT IN (SELECT author FROM auth WHERE pid = tp.r)),
             nh AS (SELECT p, r, count(*) AS k FROM hit GROUP BY ALL),
             np AS (SELECT p, count(DISTINCT q) AS n FROM ppost GROUP BY p)
        SELECT tp.p AS pid, tp.r, coalesce(nh.k, 0) / np.n AS people_match
        FROM tp JOIN np ON np.p = tp.p LEFT JOIN nh ON nh.p = tp.p AND nh.r = tp.r
    """).pl()
    tick("people match")

    per_p = con.sql("""
        WITH first AS (SELECT au.author, min(p.year) AS y0 FROM auth au JOIN papers p ON p.pid = au.pid GROUP BY au.author),
             qn AS (SELECT pp.p, pp.q, bool_and(f.y0 >= pp.y) AS new FROM ppost pp JOIN auth au ON au.pid = pp.q
                    JOIN first f ON f.author = au.author GROUP BY ALL),
             nw AS (SELECT p, avg(new::INT) AS newcomers FROM qn GROUP BY p),
             ent AS (SELECT p, exp(-sum((n / tot) * ln(n / tot))) AS breadth FROM
                     (SELECT p, n, sum(n) OVER (PARTITION BY p) AS tot FROM paud) GROUP BY p)
        SELECT fp.p AS pid, ent.breadth, nw.newcomers FROM (SELECT DISTINCT p FROM fp) fp
        LEFT JOIN ent ON ent.p = fp.p LEFT JOIN nw ON nw.p = fp.p
    """).pl()
    tick("breadth, newcomers")

    df = (pairs.rename({"overlap": "topic_match"}).join(own, on=["pid", "r"], how="left").join(people, on=["pid", "r"], how="left")
          .join(per_p, on="pid", how="left")
          .with_columns(share_cite_r=pl.col("co") / pl.col("n_post_citers"), log_post=pl.col("n_post_citers").log(),
                        log_breadth=pl.col("breadth").log(), drift=pl.col("own_match") - pl.col("topic_match"))
          # Breadth grows with the number of citers: compare with papers with a similar number (log2 bins).
          .with_columns(nbin=pl.col("n_post_citers").log(2).floor())
          .with_columns(breadth_adj=pl.col("log_breadth") - pl.col("log_breadth").mean().over("nbin")))
    df.select("pid", "T", "r", "field", *names, "log_citers5", "n_post_citers", "share_cite_r", *outcomes).write_parquet(out / "outcomes.parquet")

    base = names + ["log_citers5", "log_post"]
    coefs, decs = [], []
    for o in outcomes:
        d = df.drop_nulls([o, "field"]).filter(pl.len().over("r") > 1)
        for model, xs in [("A", base), ("B", base + ["share_cite_r"])]:
            coefs.append(within_ols(d.with_columns(pl.col(o).alias("y")), xs, ["T", "field"], y="y")
                         .with_columns(outcome=pl.lit(o), model=pl.lit(model), n=pl.lit(d.height),
                                       sd_within=pl.lit((d[o] - d.select(pl.col(o).mean().over("r")).to_series()).std())))
        dm = d.with_columns(dev=pl.col(o) - pl.col(o).mean().over("r"))
        for n in names:
            decs.append(decile_means(dm, "dev", n).rename({"mean": "dev"}).with_columns(outcome=pl.lit(o), factor=pl.lit(n)))
        tick(f"fitted {o}")
    coef = pl.concat(coefs)
    dec = pl.concat(decs).sort("outcome", "factor", "dec")
    coef.write_csv(out / "coefficients.csv")
    dec.write_csv(out / "deciles.csv")

    # Figure: one row of panels at double-column width; every value is relative to the other papers citing the same
    # reference; bands are 95% intervals clustered by reference.
    k = len(outcomes)
    fig, axes = plt.subplots(1, k, figsize=(ns.DOUBLE, 50 * ns.MM), layout="constrained")
    for idx, (ax, (o, lab)) in enumerate(zip(np.atleast_1d(axes), labels.items())):
        for n in names:
            d = dec.filter((pl.col("outcome") == o) & (pl.col("factor") == n)).sort("dec")
            x, yv, se = d["dec"].to_numpy() + 1, d["dev"].to_numpy(), d["se"].to_numpy()
            ax.fill_between(x, yv - 1.96 * se, yv + 1.96 * se, color=ns.FACTOR_COLORS[n], alpha=0.2, lw=0)
            ax.plot(x, yv, color=ns.FACTOR_COLORS[n], marker=ns.FACTOR_MARKERS[n], ms=2.4, lw=0.9, mec="white", mew=0.3)
        ax.axhline(0, color=ns.MUTED, lw=0.5, ls=ns.DASH, zorder=0)
        ns.decile_axis(ax)
        ax.set_ylabel(lab)
        ns.panel_label(ax, "abcdefgh"[idx], dx_pt=40)
    fig.get_layout_engine().set(h_pad=1.5 * ns.MM, w_pad=1.5 * ns.MM, wspace=0.06, rect=(0, 0, 1, 0.9))
    ns.factor_legend(fig, names, y=1.0)
    ns.save(fig, out, "deciles")

    with pl.Config(tbl_rows=200, tbl_width_chars=200, float_precision=4):
        summ = (f"pairs {df.height:,}; references {df['r'].n_unique():,}; papers {df['pid'].n_unique():,}\n"
                f"outcome means: {df.select([pl.col(o).mean().round(3) for o in outcomes]).row(0, named=True)}\n"
                f"outcome correlations (pair level):\n{df.select(outcomes).drop_nulls().corr()}\n\n"
                f"within-reference OLS (A: factors + log citations + log later citers + year, field; B: + share of later "
                f"citers citing r):\n{coef.filter(pl.col('term').is_in(names + ['share_cite_r']))}\n\n"
                f"deciles:\n{dec}\n")
        (out / "summary.txt").write_text(summ)
        print(summ)
    tick(f"done -> {out}")


if __name__ == "__main__":
    main()
