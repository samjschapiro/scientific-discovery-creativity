"""Numbers for the website write-up on the 14-metric, five-dimension model (one scoring pass over all 19 fields).

Each field's works are scored as in metrics14.score (four named dimensions as within-field-year percentiles), then:
  dim_corr.csv         Pearson correlations between the four dimension percentiles (equal-weight sample per field)
  surprise_deciles.csv share of papers in the top tenth of citations (within field-year) by surprise decile, and by gap
  landmarks.csv        most-cited 0.01% of each field-year: medians, share above median surprise, convergence thirds, gap share
  named.csv            percentiles of named computer science landmarks (wid given in config)
  paper_types.csv      median percentile - 50 per Fang & Evans title keyword, pooled over fields
  openers.csv          Kedrick et al. groups: share closing a gap, share with a first-time topic pair

    uv run python src/shaky_foundations/scripts/site_numbers14.py configs/shaky_foundations/site_numbers14.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations import metrics14 as m14
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "metrics_path", "loadings_path", "categories_path", "kedrick_path", "fields", "years",
            "corr_n", "named", "seed"]
D = m14.NAMED


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config)
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for k in ["metrics_path", "loadings_path", "categories_path", "kedrick_path"]:
        if not Path(config[k]).exists():
            raise FileNotFoundError(f"FATAL: {config[k]} missing")
    out = Path(config["output_dir"])
    init_directory(out, overwrite=args.overwrite)
    shutil.copy(args.config, out / "config.yaml")

    mets, dims, L = m14.read_loadings(config["loadings_path"])
    cats = pl.read_parquet(config["categories_path"]).drop("oa_type")
    kws = [c for c in cats.columns if c.startswith("kw_")]
    kl = pl.read_parquet(config["kedrick_path"])
    named = {int(w): lab for lab, w in config["named"].items()}

    corr_parts, dec_parts, lm_parts, type_parts, open_parts, named_rows = [], [], [], [], [], []
    for f in config["fields"]:
        d = m14.load_field(config["metrics_path"], f, config["years"], mets)
        sc = (m14.score(d, mets, dims, L).select("wid", "yr", "gap", "all_cites", *D)
              .with_columns(pl.col(D).cast(pl.Float32), newpair=d["novel_pair_frac"] > 0,
                            cpct=(pl.col("all_cites").rank("average").over("yr") - 0.5) / pl.len().over("yr")))
        corr_parts.append(sc.select(D).sample(min(sc.height, config["corr_n"]), seed=config["seed"]))
        dec_parts.append(sc.with_columns(sdec=(pl.col("Surprise") * 10).floor().clip(0, 9).cast(pl.Int8),
                                         top10=pl.col("cpct") >= 0.9)
                         .group_by("sdec", "gap").agg(n=pl.len(), top10=pl.col("top10").sum()))
        lm_parts.append(sc.filter(pl.col("cpct") >= 0.9999).select("gap", *D).with_columns(pl.lit(f).alias("field")))
        t = sc.join(cats, on="wid", how="inner")
        type_parts.append(pl.concat([t.filter(pl.col(k)).select(*D).with_columns(pl.lit(k[3:]).alias("type"))
                                     for k in kws]))
        open_parts.append(sc.join(kl, on="wid", how="left").group_by("kclass")
                          .agg(n=pl.len(), gap=pl.col("gap").sum(), newpair=pl.col("newpair").sum()))
        if f == "computer_science":
            named_rows = (sc.filter(pl.col("wid").is_in(list(named))).with_columns(
                pl.col("wid").replace_strict(named, return_dtype=pl.String).alias("paper")))
        print(f"  {f}: {sc.height:,}", flush=True)

    c = np.corrcoef(pl.concat(corr_parts).to_numpy(), rowvar=False)
    pl.DataFrame(c, schema=D).with_columns(pl.Series("dim", D)).write_csv(out / "dim_corr.csv")

    dec = pl.concat(dec_parts)
    by_dec = dec.group_by("sdec").agg(pl.col("n").sum(), pl.col("top10").sum()).with_columns(
        share=pl.col("top10") / pl.col("n")).sort("sdec")
    by_gap = dec.group_by("gap").agg(pl.col("n").sum(), pl.col("top10").sum()).with_columns(
        share=pl.col("top10") / pl.col("n")).sort("gap")
    pl.concat([by_dec.with_columns(pl.lit("surprise_decile").alias("by"), pl.col("sdec").cast(pl.String).alias("level"))
               .select("by", "level", "n", "top10", "share"),
               by_gap.with_columns(pl.lit("gap").alias("by"), pl.col("gap").cast(pl.String).alias("level"))
               .select("by", "level", "n", "top10", "share")]).write_csv(out / "surprise_deciles.csv")

    lm = pl.concat(lm_parts)

    def lm_summary(x, label):
        return {"set": label, "n": x.height, **{f"{k}_med": float(x[k].median()) for k in D},
                "surprise_above_med": float((x["Surprise"] > 0.5).mean()),
                "conv_top3": float((x["Convergence"] > 2 / 3).mean()),
                "conv_bot3": float((x["Convergence"] < 1 / 3).mean()), "gap_share": float(x["gap"].mean())}
    rows = [lm_summary(lm, "all fields")] + [lm_summary(lm.filter(pl.col("field") == f), f) for f in config["fields"]]
    pl.DataFrame(rows).write_csv(out / "landmarks.csv")

    if len(named_rows):
        named_rows.select("paper", "yr", *[(pl.col(k) * 100).round(0).alias(k) for k in D], "gap").write_csv(
            out / "named.csv")

    ty = pl.concat(type_parts)
    ty.group_by("type").agg(n=pl.len(), **{k: ((pl.col(k).median() - 0.5) * 100).round(1) for k in D}).sort(
        "Disruption", descending=True).write_csv(out / "paper_types.csv")

    op = pl.concat(open_parts).group_by("kclass").agg(pl.col("n").sum(), pl.col("gap").sum(), pl.col("newpair").sum())
    op.with_columns(gap_share=pl.col("gap") / pl.col("n"), newpair_share=pl.col("newpair") / pl.col("n")).sort(
        "kclass").write_csv(out / "openers.csv")

    with pl.Config(tbl_cols=20, tbl_width_chars=200, tbl_rows=40):
        txt = [f"dimension correlations:\n{pl.read_csv(out / 'dim_corr.csv').with_columns(pl.col(D).round(3))}",
               f"top-10% citations by surprise decile / gap:\n{pl.read_csv(out / 'surprise_deciles.csv')}",
               f"landmarks (top 0.01% per field-year):\n{pl.read_csv(out / 'landmarks.csv').with_columns(pl.col(pl.Float64).round(3))}",
               f"named CS landmarks:\n{pl.read_csv(out / 'named.csv') if (out / 'named.csv').exists() else 'none'}",
               f"paper types (median pct - 50):\n{pl.read_csv(out / 'paper_types.csv')}",
               f"Kedrick groups:\n{pl.read_csv(out / 'openers.csv')}"]
    (out / "summary.txt").write_text("\n\n".join(txt) + "\n")
    print("\n\n".join(txt))


if __name__ == "__main__":
    main()
