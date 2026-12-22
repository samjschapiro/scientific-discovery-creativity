"""Link ICLR submissions (with their reviews and decisions) to the Lacuna corpus and to the four creativity factors.

Source: the ICLR Database (Zhang et al. 2022; cogcomp.github.io/iclr_database), an SQLite release of every
non-withdrawn ICLR submission 2017-2022 from OpenReview, accepted and rejected, with reviews and decisions. Only
titles, author names, arXiv IDs, ratings, confidences and decisions are read (no emails or other personal fields).

Matching (each submission to at most one canonical corpus paper published in [year - 1, year + years_after]):
  1. arXiv ID (from the database's submission_arxiv table) equal to the corpus paper's arXiv ID;
  2. otherwise identical normalised title and at least `min_author_overlap` shared author surnames
     (ties: more shared surnames, then more citations, then earlier year).
Then: whether the matched paper is in the shaky_foundations factor sample (all ten measures, 1990-2019) and whether
it has the measures that do not depend on the Fang & Evans indices.

Outputs (output_dir):
  submissions.parquet  one row per submission: year, decision, review aggregates, matched pid, match method,
                       matched paper's year and venue, factor percentiles (if in the factor sample)
  reviews.parquet      one row per review: submission, rating, confidence
  coverage.csv         by year x decision class: submissions, matched, in factor sample, with non-Fang-Evans measures
  summary.txt

    uv run python src/peer_review/scripts/link_iclr.py configs/peer_review/link_iclr.yaml
"""

import argparse
import ast
import json
import shutil
import sqlite3
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.peer_review.link import norm_arxiv, norm_title, surnames
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "db_path", "years", "lacuna_dir", "factor_papers_path", "measures_path", "prescience_path",
            "factor_names", "non_fe_measures", "years_after", "min_author_overlap"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for key in ["db_path", "factor_papers_path", "measures_path", "prescience_path"]:
        if not Path(config[key]).exists():
            raise FileNotFoundError(f"FATAL: {config[key]} missing")
    if not (Path(config["lacuna_dir"]) / "papers.parquet").exists():
        raise FileNotFoundError(f"FATAL: {config['lacuna_dir']}/papers.parquet missing")


def parse_list(s: str | None) -> list[str]:
    """Author list stored as JSON or as a Python-style list literal."""
    if s is None:
        return []
    try:
        v = json.loads(s)
    except json.JSONDecodeError:
        v = ast.literal_eval(s)
    return [str(x) for x in v]


def decision_class(d: pl.Expr) -> pl.Expr:
    return (pl.when(d.str.starts_with("Accept")).then(pl.lit("accept"))
            .when(d.str.contains("Workshop")).then(pl.lit("workshop"))
            .when(d == "Reject").then(pl.lit("reject")).otherwise(pl.lit("other")))


def load_iclr(db_path: str, years: list[int]) -> tuple[pl.DataFrame, pl.DataFrame]:
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    q = lambda sql: pl.read_database(sql, con)
    yrs = ",".join(f"'{y}'" for y in years)
    subs = q(f"SELECT id AS sid, title, authors, conf_year FROM submissions WHERE conf_year IN ({yrs})")
    dec = q("SELECT forum AS sid, decision FROM decision")
    rev = q("SELECT forum AS sid, id AS rid, rating_int, confidence_int FROM reviews")
    arx = q("SELECT submission_id AS sid, arxiv_id FROM submission_arxiv")
    con.close()
    subs = (subs.with_columns(year=pl.col("conf_year").cast(pl.Int32), authors=pl.col("authors").map_elements(parse_list, return_dtype=pl.List(pl.String)))
            .drop("conf_year"))
    if dec["sid"].n_unique() != dec.height:
        raise ValueError("FATAL: more than one decision per submission")
    rev = (rev.join(subs.select("sid", "year"), on="sid", how="semi")
           .with_columns(rating=pl.col("rating_int").cast(pl.Float64), confidence=pl.col("confidence_int").cast(pl.Float64))
           .drop("rating_int", "confidence_int"))
    agg = rev.group_by("sid").agg(n_reviews=pl.len(), rating_mean=pl.col("rating").mean(), rating_sd=pl.col("rating").std(),
                                  rating_min=pl.col("rating").min(), rating_max=pl.col("rating").max(),
                                  confidence_mean=pl.col("confidence").mean())
    arx = arx.with_columns(arxiv=norm_arxiv(pl.col("arxiv_id"))).drop_nulls("arxiv").group_by("sid").agg(pl.col("arxiv").first())
    subs = (subs.join(dec, on="sid", how="left").with_columns(decision_class=decision_class(pl.col("decision")))
            .join(agg, on="sid", how="left").join(arx, on="sid", how="left"))
    return subs, rev


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    names = config["factor_names"]

    subs, rev = load_iclr(config["db_path"], config["years"])
    subs = subs.with_columns(tnorm=norm_title(pl.col("title")), snames=surnames(pl.col("authors")))

    corpus = (pl.read_parquet(Path(config["lacuna_dir"]) / "papers.parquet",
                              columns=["pid", "canonical_pid", "title", "year", "venue", "authors", "arxiv_id", "cites_total_2025"])
              .filter(pl.col("year").is_between(min(config["years"]) - 1, max(config["years"]) + config["years_after"]))
              .drop_nulls("title"))
    canon = corpus.filter(pl.col("pid") == pl.col("canonical_pid")).select("pid", c_year="year", c_venue="venue", c_cites="cites_total_2025")

    # 1. arXiv ID.
    ca = corpus.with_columns(arxiv=norm_arxiv(pl.col("arxiv_id"))).drop_nulls("arxiv").select("arxiv", cpid="canonical_pid")
    m_arx = (subs.drop_nulls("arxiv").join(ca, on="arxiv").join(canon.rename({"pid": "cpid"}), on="cpid")
             .filter(pl.col("c_year").is_between(pl.col("year") - 1, pl.col("year") + config["years_after"]))
             .sort("sid", "c_cites", descending=[False, True]).unique("sid", keep="first", maintain_order=True)
             .select("sid", "cpid", method=pl.lit("arxiv")))

    # 2. Normalised title + shared surnames.
    ct = corpus.with_columns(tnorm=norm_title(pl.col("title")), c_snames=surnames(pl.col("authors"))).select("tnorm", "c_snames", cpid="canonical_pid")
    cand = (subs.join(m_arx, on="sid", how="anti").join(ct, on="tnorm").join(canon.rename({"pid": "cpid"}), on="cpid")
            .filter(pl.col("c_year").is_between(pl.col("year") - 1, pl.col("year") + config["years_after"]))
            .with_columns(overlap=pl.col("snames").list.set_intersection("c_snames").list.len()))
    n_title_only = cand.filter(pl.col("overlap") < config["min_author_overlap"])["sid"].n_unique()
    m_tit = (cand.filter(pl.col("overlap") >= config["min_author_overlap"])
             .sort(["sid", "overlap", "c_cites", "c_year"], descending=[False, True, True, False])
             .unique("sid", keep="first", maintain_order=True).select("sid", "cpid", method=pl.lit("title")))

    links = pl.concat([m_arx, m_tit])
    if links["sid"].n_unique() != links.height:
        raise ValueError("FATAL: a submission matched twice")

    fp = (pl.read_parquet(config["factor_papers_path"]).select("pid", "in_factor_sample", *names)
          .rename({"pid": "cpid"}))
    meas = pl.read_parquet(config["measures_path"]).join(pl.read_parquet(config["prescience_path"]).drop("n_pairs"), on="pid", how="left")
    have = meas.select(cpid="pid", has_non_fe=pl.all_horizontal([pl.col(c).is_not_null() for c in config["non_fe_measures"]]))
    subs = (subs.join(links, on="sid", how="left").join(canon.rename({"pid": "cpid"}), on="cpid", how="left")
            .join(fp, on="cpid", how="left").join(have, on="cpid", how="left")
            .with_columns(matched=pl.col("cpid").is_not_null(), in_factor_sample=pl.col("in_factor_sample").fill_null(False),
                          has_non_fe=pl.col("has_non_fe").fill_null(False)))
    subs.drop("tnorm", "snames").write_parquet(out / "submissions.parquet")
    rev.write_parquet(out / "reviews.parquet")

    cov = (subs.group_by("year", "decision_class").agg(submissions=pl.len(), matched=pl.col("matched").sum(),
                                                        in_factor_sample=pl.col("in_factor_sample").sum(),
                                                        has_non_fe=pl.col("has_non_fe").sum(),
                                                        published_iclr=(pl.col("c_venue") == "iclr").sum())
           .sort("year", "decision_class"))
    cov.write_csv(out / "coverage.csv")
    rej = subs.filter((pl.col("decision_class") != "accept") & pl.col("matched"))
    with pl.Config(tbl_rows=60, tbl_width_chars=200):
        summ = (f"submissions {subs.height:,}; with reviews {subs['n_reviews'].is_not_null().sum():,}; reviews {rev.height:,}\n"
                f"matched {subs['matched'].sum():,} (arXiv {subs.filter(pl.col('method') == 'arxiv').height:,}, "
                f"title+authors {subs.filter(pl.col('method') == 'title').height:,}); "
                f"title matches rejected for no shared surname: {n_title_only:,}\n\n"
                f"coverage:\n{cov}\n\n"
                f"rejected/workshop matched papers: venue counts\n{rej['c_venue'].value_counts().sort('count', descending=True).head(15)}\n"
                f"year offset (corpus year - ICLR year)\n{rej.with_columns(off=pl.col('c_year') - pl.col('year'))['off'].value_counts().sort('off')}\n")
        (out / "summary.txt").write_text(summ)
        print(summ)
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
