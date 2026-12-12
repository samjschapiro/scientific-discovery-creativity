"""Measure table for all OpenAlex computer-science works, 2010-2019 (established measures only).

Inputs (config):
  raw_measures_path   Midway build (scripts/shaky_foundations/midway/build_oa_cs.py): one row per CS work with Fang & Evans
                      F/G, CD5, 5-year citations, reference count, Lockhart surprise/prescience/emergence and the share
                      of OpenAlex level 2-5 concept pairs first seen that year (novel_pair_frac).
  notable_path        Top 1% of each year's CS works by all-time citations: rk, n_year, title (landmark rule, case studies).
  holes_per_work_path Luo & Evans hole fillers; size = within-year death percentile / 100, 0 for works filling none.
  kedrick_labels_path Kedrick et al. gap-opener labels (MAG ids; OpenAlex id = 'W' + paperid).

Output: <output_dir>/notable.parquet (pid, year, title, cites_total_2025, rk, n_year) and <output_dir>/measures.parquet with pid (numeric work id), openalex_id, year, title, cites_total_2025,
in_random_sample (all true: no sampling), cd (= cd5, for the pipeline's non-null filter), log_citers5, log_refs,
fang_f, fang_g, cd5, l_surprise, l_prescience, l_emergence, novel_pair_frac, size_H0, size_H1, kedrick_class.
"""
import sys
from pathlib import Path

import polars as pl
import yaml

REQUIRED = ["output_dir", "raw_measures_path", "notable_path", "holes_per_work_path", "kedrick_labels_path"]


def main(config_path: str) -> None:
    config = yaml.safe_load(open(config_path))
    for k in REQUIRED:
        if k not in config:
            raise ValueError(f"FATAL: '{k}' is required in config")
    for k in REQUIRED[1:]:
        if not Path(config[k]).exists():
            raise FileNotFoundError(f"FATAL: {config[k]} missing")
    out = Path(config["output_dir"])
    out.mkdir(parents=True, exist_ok=True)

    raw = pl.read_parquet(config["raw_measures_path"])
    print(f"raw: {raw.height:,} works")
    m = raw.select(
        pl.col("wid").alias("pid"), ("W" + pl.col("wid").cast(pl.Utf8)).alias("openalex_id"), pl.col("yr").alias("year"),
        pl.col("all_cites").alias("cites_total_2025"), pl.lit(True).alias("in_random_sample"),
        pl.col("cd5").alias("cd"), "cd5", (pl.col("cites5").fill_null(0) + 1).log().alias("log_citers5"),
        (pl.col("nrefs") + 1).log().alias("log_refs"), "fang_f", "fang_g",
        "l_surprise", "l_prescience", "l_emergence", "novel_pair_frac")

    notable = pl.read_parquet(config["notable_path"]).select(
        pl.col("wid").alias("pid"), pl.col("yr").alias("year"), "title", pl.col("all_cites").alias("cites_total_2025"),
        "rk", pl.col("n").alias("n_year"))
    notable.write_parquet(out / "notable.parquet")      # landmark rule input (taxonomy_figures corpus_papers_path)
    m = m.join(notable.select("pid", "title"), on="pid", how="left")

    hw = pl.read_parquet(config["holes_per_work_path"])
    for d, name in enumerate(["H0", "H1"]):
        h = hw.filter(pl.col("dimension") == d).select(
            pl.col("work_id").alias("openalex_id"), (pl.col("max_death_pct_year") / 100).alias(f"size_{name}"))
        m = m.join(h, on="openalex_id", how="left").with_columns(pl.col(f"size_{name}").fill_null(0.0))

    ked = (pl.read_csv(config["kedrick_labels_path"])
           .with_columns(cls=pl.when(pl.col("GapOpenersWithNovelPair") == 1).then(pl.lit("gap_opener"))
                         .when(pl.col("NonGapOpenersWithNovelPair") == 1).then(pl.lit("novel_pair_non_opener"))
                         .when(pl.col("NonGapOpenersWithoutNovelPair") == 1).then(pl.lit("neither")))
           .group_by("paperid").agg(pl.col("cls").unique())
           .filter(pl.col("cls").list.len() == 1)          # ids whose duplicate rows disagree are dropped
           .select(("W" + pl.col("paperid").cast(pl.Utf8)).alias("openalex_id"),
                   pl.col("cls").list.first().alias("kedrick_class")))
    m = m.join(ked, on="openalex_id", how="left")

    m.write_parquet(out / "measures.parquet")
    print(f"wrote {out / 'measures.parquet'}: {m.height:,} works")
    print(m.null_count().transpose(include_header=True, column_names=["nulls"]))
    print(f"fill H0 {(m['size_H0'] > 0).mean():.3f}  H1 {(m['size_H1'] > 0).mean():.3f}  "
          f"kedrick labelled {m['kedrick_class'].is_not_null().sum():,}")


if __name__ == "__main__":
    main(sys.argv[1])
