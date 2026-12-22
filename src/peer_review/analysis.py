"""Shared analysis helpers for the peer_review track: submission preparation, percentiles, OLS with clustered SEs."""

import sqlite3
from pathlib import Path

import numpy as np
import polars as pl


def year_pct(df: pl.DataFrame, cols: list[str], by: str = "year") -> pl.DataFrame:
    return df.with_columns([((pl.col(c).rank("average").over(by) - 0.5) / pl.col(c).count().over(by)).alias(c) for c in cols])



def prominence(subs: pl.DataFrame, lacuna_dir: str) -> pl.DataFrame:
    """log(1 + max over a submission's authors of their corpus papers published before the ICLR year)."""
    corp = (pl.read_parquet(Path(lacuna_dir) / "papers.parquet", columns=["pid", "canonical_pid", "year", "authors"])
            .filter(pl.col("pid") == pl.col("canonical_pid")).explode("authors").drop_nulls("authors")
            .with_columns(name=pl.col("authors").str.to_lowercase().str.strip_chars()).group_by("name", "year").len())
    a = subs.select("sid", "year", "authors").explode("authors").drop_nulls("authors").with_columns(
        name=pl.col("authors").str.to_lowercase().str.strip_chars())
    prior = (a.join(corp.rename({"year": "py"}), on="name", how="left")
             .filter(pl.col("py").is_null() | (pl.col("py") < pl.col("year")))
             .group_by("sid", "name").agg(n=pl.col("len").fill_null(0).sum())
             .group_by("sid").agg(prominence=(pl.col("n").max() + 1).log()))
    return prior



def ols(df: pl.DataFrame, y: str, xs: list[str], cats: list[str], cluster: str) -> pl.DataFrame:
    D = df.select(y, cluster, *xs, *cats).drop_nulls().to_dummies(columns=cats, drop_first=True)
    cols = [c for c in D.columns if c not in (y, cluster)]
    X = np.column_stack([D.select(cols).to_numpy().astype(float), np.ones(D.height)])
    keep = np.r_[X[:, :-1].std(axis=0) > 0, True]
    X, cols = X[:, keep], [c for c, k in zip(cols + ["const"], keep) if k]
    Y = D[y].to_numpy().astype(float)
    inv = np.linalg.pinv(X.T @ X)
    b = inv @ X.T @ Y
    e = Y - X @ b
    idx = np.unique(D[cluster].to_numpy(), return_inverse=True)[1]
    S = np.zeros((idx.max() + 1, X.shape[1]))
    np.add.at(S, idx, X * e[:, None])
    G, n, k = idx.max() + 1, len(Y), X.shape[1]
    se = np.sqrt(np.diag(inv @ (S.T @ S) @ inv) * G / (G - 1) * (n - 1) / (n - k))
    return pl.DataFrame({"term": cols, "coef": b, "se": se}).filter(pl.col("term").is_in(xs)).with_columns(n=pl.lit(n), clusters=pl.lit(G))




def prepare_submissions(link_dir: str, db_path: str, lacuna_dir: str, decision_classes: list[str], top_keywords: int) -> pl.DataFrame:
    """Linked submissions with ratings, plus outcome and control columns:
    accept (oral/spotlight/poster = 1), z_rating (mean rating z-scored within ICLR year), keyword (the `top_keywords`
    most common primary keywords, else "other"; "missing" if none), log_authors, prominence, iclr_year (string)."""
    subs = (pl.read_parquet(Path(link_dir) / "submissions.parquet")
            .filter(pl.col("decision_class").is_in(decision_classes) & pl.col("rating_mean").is_not_null()))
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    kw = pl.read_database("SELECT submission_id AS sid, primary_keyword FROM submission_main_keyword", con).unique("sid")
    con.close()
    top = kw["primary_keyword"].value_counts().sort("count", descending=True).head(top_keywords)["primary_keyword"]
    subs = (subs.join(kw, on="sid", how="left")
            .with_columns(keyword=pl.when(pl.col("primary_keyword").is_null()).then(pl.lit("missing"))
                          .when(pl.col("primary_keyword").is_in(top.implode())).then(pl.col("primary_keyword")).otherwise(pl.lit("other")),
                          accept=(pl.col("decision_class") == "accept").cast(pl.Float64),
                          z_rating=(pl.col("rating_mean") - pl.col("rating_mean").mean().over("year")) / pl.col("rating_mean").std().over("year"),
                          log_authors=(pl.col("authors").list.len() + 1).log(), iclr_year=pl.col("year").cast(pl.String)))
    subs = subs.join(prominence(subs, lacuna_dir), on="sid", how="left").with_columns(pl.col("prominence").fill_null(0.0))
    return subs
