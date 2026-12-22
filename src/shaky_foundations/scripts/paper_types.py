"""Four-dimension profiles of paper types (Fang & Evans' title-keyword proxies), 19 fields, 1993-2019.

Paper types: Fang & Evans (arXiv 2510.03240, Fig. 2d) title keywords, matched as lowercase substrings
(openalex_fields_extra/categories.parquet, from build_oa_fields_categories.py). Every work in each field is scored as
in award_profile.py: within-field-year percentile ranks of the ten measures, regression scores with the pooled
loadings, then percentile within field-year. Added measures (sleeping beauty, team size, reference-adjusted context
surprise) are percentiles within field-year (context surprise within field-year x reference-count vigintile).
Per keyword (paper-field rows pooled over fields): n, and median percentile minus 50 on each dimension / measure with a
bootstrap 95% CI over works. Awards: keyword share among award papers (award_profile_v2) vs all works.
Outputs: profiles.csv, awards.csv, summary.txt

    uv run python src/shaky_foundations/scripts/paper_types.py configs/shaky_foundations/paper_types.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.scripts.cross_field_rigor import rank_within
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "fields_path", "extra_path", "categories_path", "loadings_path",
            "award_papers_path", "fields", "years", "keywords", "n_boot", "seed"]
COLS = ["novel_pair_frac", "l_surprise", "l_emergence", "cd5", "fang_g", "log_refs", "fang_f", "log_citers5",
        "size_H0", "size_H1"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for k in ["measures_path", "fields_path", "extra_path", "categories_path", "loadings_path", "award_papers_path"]:
        if not Path(config[k]).exists():
            raise FileNotFoundError(f"FATAL: {config[k]} missing")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config)
    validate_config(config)
    out = Path(config["output_dir"])
    init_directory(out, overwrite=args.overwrite)
    shutil.copy(args.config, out / "config.yaml")
    y0, y1 = config["years"]
    kws = config["keywords"]
    kwc = [f"kw_{k}" for k in kws]

    load = pl.read_csv(config["loadings_path"])
    if load["measure"].to_list() != COLS:
        raise ValueError(f"FATAL: loadings order {load['measure'].to_list()} != {COLS}")
    dims = [c for c in load.columns if c != "measure"]
    rot = load.drop("measure").to_numpy()
    extra = ["sleeping_beauty", "team_size", "context_surprise"]

    meas = (pl.scan_parquet(config["measures_path"])
            .select("wid", "cd5", "fang_f", "fang_g", "l_surprise", "l_emergence", "novel_pair_frac",
                    log_citers5=(pl.col("cites5").fill_null(0) + 1).log(), log_refs=(pl.col("nrefs") + 1).log())
            .join(pl.scan_parquet(config["extra_path"]).select("wid", sleeping_beauty="sb_B", team_size="authors_count",
                                                                context_surprise="context_surprise"), on="wid", how="left")
            .join(pl.scan_parquet(config["categories_path"]).select("wid", *kwc), on="wid", how="left"))
    keep = []
    for f in config["fields"]:
        d = (pl.scan_parquet(config["fields_path"]).filter((pl.col("field") == f) & pl.col("yr").is_between(y0, y1))
             .select("wid", "yr", "size_H0", "size_H1").join(meas, on="wid", how="inner").drop_nulls(COLS).collect())
        r = rank_within(d.select("yr", *COLS), COLS, ["yr"])
        x = r.select(COLS).to_numpy()
        s = ((x - x.mean(0)) / x.std(0)) @ np.linalg.solve(np.corrcoef(x, rowvar=False), rot)
        rb = (pl.col("log_refs").rank("dense").over("yr") * 20 // (pl.col("log_refs").rank("dense").max().over("yr") + 1))
        sc = (pl.concat([d.select("wid", "yr", "log_refs", *extra, *kwc),
                         pl.DataFrame({k: s[:, j] for j, k in enumerate(dims)})], how="horizontal")
              .with_columns(_rb=rb)
              .with_columns([(100 * pl.col(k).rank("average").over("yr") / pl.col(k).count().over("yr")).alias(k)
                             for k in [*dims, "sleeping_beauty", "team_size"]])
              .with_columns((100 * pl.col("context_surprise").rank("average").over(["yr", "_rb"])
                             / pl.col("context_surprise").count().over(["yr", "_rb"])).alias("context_surprise"))
              .drop("_rb", "log_refs").with_columns(pl.lit(f).alias("field")))
        keep.append(sc)
        print(f"  {f}: {d.height:,} works", flush=True)
    allw = pl.concat(keep)

    rng = np.random.default_rng(config["seed"])
    rows = []
    for k, c in zip(kws, kwc):
        g = allw.filter(pl.col(c).fill_null(False))
        for m in [*dims, *extra]:
            v = g[m].drop_nulls().to_numpy()
            if len(v) == 0:
                continue
            bs = [np.median(rng.choice(v, len(v))) for _ in range(config["n_boot"])]
            rows.append({"keyword": k, "measure": m, "n": len(v), "median_minus_50": float(np.median(v) - 50),
                         "lo": float(np.percentile(bs, 2.5) - 50), "hi": float(np.percentile(bs, 97.5) - 50)})
    prof = pl.DataFrame(rows)
    prof.write_csv(out / "profiles.csv")

    aw = (pl.read_parquet(config["award_papers_path"]).drop_nulls("wid").unique(["set", "wid"])
          .join(pl.read_parquet(config["categories_path"]).select("wid", *kwc), on="wid", how="left"))
    base = allw.unique("wid").select(kwc).fill_null(False).mean()
    arows = []
    for st in aw["set"].unique().sort().to_list():
        a = aw.filter(pl.col("set") == st)
        for k, c in zip(kws, kwc):
            arows.append({"set": st, "keyword": k, "n_awards": a.height, "k": int(a[c].fill_null(False).sum()),
                          "share": float(a[c].fill_null(False).mean()), "base_share": float(base[c][0])})
    awd = pl.DataFrame(arows)
    awd.write_csv(out / "awards.csv")

    piv = prof.pivot(on="measure", index="keyword", values="median_minus_50")
    ns = prof.group_by("keyword").agg(pl.col("n").max())
    txt = ["Median percentile minus 50 (paper-field rows pooled over 19 fields)",
           str(piv.join(ns, on="keyword").sort("keyword").with_columns(pl.exclude("keyword", "n").round(1))),
           "\nAward papers with each keyword (k of n) vs share of all works",
           str(awd.filter(pl.col("k") > 0).with_columns((pl.col("share") * 100).round(2), (pl.col("base_share") * 100).round(2)))]
    (out / "summary.txt").write_text("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    main()
