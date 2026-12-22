"""Do the landmark results depend on how a landmark is defined?

Landmark sets (all computer science, published sample, ranked within publication year):
- cites2025_<q>: the most-cited q share by citations to 2025 (the report's definition at q = 0.0001);
- citers5_<q>: the same by citing papers within five years of publication (fixed window);
- award sets from a CSV (config `awards_path`; columns award_type, venue, award_year, pub_year, title), matched by
  normalised title (lowercase, letters and digits only) through a lookup of the OpenAlex works snapshot
  (`title_lookup_path`), with publication year within +-1. Each
  award_type is its own set; awards are defined without citations.

For each set: n, median percentile on the four dimensions (scores as in analyze_factors.py, regression weights on
within-year percentile ranks), share above the median on surprise, share in the top and bottom third of
convergence. Impact is reported but is circular for the citation-defined sets.

Outputs (output_dir): sets.csv (one row per set), award_matches.csv (each award row with its match or none),
summary.txt, config.yaml.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.scripts.analyze_factors import add_derived, year_pct
from src.utils import init_directory, load_config

# optional: corpus_papers_path (the report landmark rule, ranked among all CS works)
REQUIRED = ["output_dir", "measures_path", "factors_dir", "factor_names", "quantiles", "awards_path", "title_lookup_path"]


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config_path")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    config = load_config(args.config_path)
    missing = [k for k in REQUIRED if k not in config]
    if missing:
        raise ValueError(f"FATAL: config missing {missing}")
    fdir = Path(config["factors_dir"])
    for p in [Path(config["measures_path"]), Path(config["awards_path"]), fdir / "loadings.csv", fdir / "spearman.csv"]:
        if not p.exists():
            raise FileNotFoundError(f"FATAL: {p} missing")
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")

    load = pl.read_csv(fdir / "loadings.csv")
    cols, rot, names = load["measure"].to_list(), load.drop("measure").to_numpy(), config["factor_names"]
    raw = add_derived(pl.read_parquet(config["measures_path"]))
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()).drop_nulls(cols)
    p = year_pct(df, cols)
    x = p.select(cols).to_numpy()
    corr = np.corrcoef(x, rowvar=False)
    if np.abs(corr - pl.read_csv(fdir / "spearman.csv").drop("measure").to_numpy()).max() > 1e-6:
        raise ValueError("FATAL: rebuilt correlation matrix does not match the saved run")
    s = ((x - x.mean(0)) / x.std(0)) @ np.linalg.solve(corr, rot)
    df = pl.concat([df.select("pid", "openalex_id", "year", "title", "cites_total_2025", "log_citers5"),
                    pl.DataFrame({n: s[:, j] for j, n in enumerate(names)})], how="horizontal")
    df = df.with_columns([((pl.col(n).rank() - 0.5) / pl.len()).alias(n) for n in names])
    for src in ["cites_total_2025", "log_citers5"]:
        df = df.with_columns(((pl.col(src).rank("min", descending=True).over("year") - 1) / pl.len().over("year")).alias(f"r_{src}"))

    sets = {}
    for q in config["quantiles"]:
        sets[f"cites2025_top{q * 100:g}%"] = df.filter(pl.col("r_cites_total_2025") < q)
        sets[f"citers5_top{q * 100:g}%"] = df.filter(pl.col("r_log_citers5") < q)
    # The report's definition: ranked among all CS works of the year (pre-ranked extract with rank rk and year size
    # n_year), not only the analysed sample.
    if config.get("corpus_papers_path"):
        corp = pl.read_parquet(config["corpus_papers_path"])
        for q in config["quantiles"]:
            top = corp.filter(pl.col("rk") <= (pl.col("n_year") * q).ceil())["pid"]
            sets[f"report_corpus_cites2025_top{q * 100:g}%"] = df.filter(pl.col("pid").is_in(top.implode()))

    # Titles in measures_path exist only for the most-cited works, so award titles are matched through a lookup of
    # the OpenAlex works snapshot (config `title_lookup_path`, from midway/lookup_oa_works.py: key, wid, yr,
    # cited_by_count), allowing a year either way; among matching works in the sample the most-cited is kept
    # (OpenAlex keeps preprint and published versions as separate works).
    aw = pl.read_csv(config["awards_path"]).with_columns(pl.col("title").map_elements(norm, return_dtype=pl.Utf8).alias("key"))
    df = df.with_columns(pl.col("openalex_id").str.extract(r"W(\d+)$").cast(pl.Int64).alias("wid"))
    lk = pl.read_parquet(config["title_lookup_path"]).select("key", "wid", "yr").join(
        df.select("wid", "openalex_id", "cites_total_2025"), on="wid", how="inner")
    m = aw.join(lk, on="key", how="inner").filter((pl.col("yr") - pl.col("pub_year")).abs() <= 1) \
        .sort("cites_total_2025", descending=True).unique(["award_type", "venue", "award_year", "title"], keep="first")
    m = aw.select("award_type", "venue", "award_year", "pub_year", "title") \
        .join(m.select("award_type", "venue", "award_year", "title", "openalex_id", pl.col("yr").alias("oa_year")),
              on=["award_type", "venue", "award_year", "title"], how="left")
    m.write_csv(out / "award_matches.csv")
    lines = []
    for t in sorted(aw["award_type"].unique().to_list()):
        sub = m.filter(pl.col("award_type") == t)
        ids = sub.drop_nulls("openalex_id")["openalex_id"].unique()
        lines.append(f"{t}: {len(sub)} award rows, {sub['openalex_id'].is_not_null().sum()} matched, {len(ids)} distinct papers")
        sets[f"award_{t}"] = df.filter(pl.col("openalex_id").is_in(ids.implode()))
    sets["all_papers"] = df

    rows = []
    for nm, s_ in sets.items():
        r = {"set": nm, "n": len(s_)}
        for n in names:
            r[f"median_{n}"] = float(s_[n].median()) if len(s_) else None
        r["share_surprise_above_median"] = float((s_["Surprise"] > 0.5).mean()) if len(s_) else None
        r["share_convergence_top_third"] = float((s_["Convergence"] >= 2 / 3).mean()) if len(s_) else None
        r["share_convergence_bottom_third"] = float((s_["Convergence"] < 1 / 3).mean()) if len(s_) else None
        rows.append(r)
    res = pl.DataFrame(rows)
    res.write_csv(out / "sets.csv")
    with pl.Config(tbl_rows=40, tbl_width_chars=220, float_precision=2, tbl_cols=20):
        lines.append(str(res))
    (out / "summary.txt").write_text("\n".join(lines) + "\n")
    print((out / "summary.txt").read_text())
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
