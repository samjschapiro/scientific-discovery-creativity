"""One table of all 14 metrics per (work, field), 19 fields, 1993-2019, for the factor model and the paper figures.

Ten original metrics as before (measures.parquet + fields.parquet), plus four established metrics built on Midway
(scripts/shaky_foundations/midway/build_oa_fields_extra.py, _uzzi.py, _sourati.py):
  context_surprise     Shi & Evans (2023) surprise of the cited-journal mix (Lockhart's oaj model)   } ranked within
  uzzi_novelty         minus Uzzi et al. (2013) 10th-percentile journal-pair z (our method)         } field-year x
                                                                                                     } reference-count
                                                                                                     } vigintile
  expert_coverage      Sourati & Evans (2023): median over the work's concept pairs of log(1 + authors who had
                       published on both concepts before)
  delayed_recognition  log(1 + max(0, sleeping-beauty coefficient)) (Ke et al. 2015), citations to 2022
Raw context surprise and Uzzi novelty grow with the number of cited journals (rho .81 with references for context
surprise), so they are compared only among works of the same field and year with similar reference counts.
Rows missing any of the 14 metrics are dropped (logged per field).
Also kept: gap (size_H0 > 0, the raw gap-closing flag), all_cites.
Output: metrics14.parquet (wid, field, yr, gap, all_cites, 14 metric columns)

    uv run python src/shaky_foundations/scripts/build_metrics14.py configs/shaky_foundations/build_metrics14.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "fields_path", "extra_path", "uzzi_path", "sourati_path", "years",
            "ref_bins", "fields"]
METRICS14 = ["novel_pair_frac", "l_surprise", "l_emergence", "cd5", "fang_g", "log_refs", "fang_f", "log_citers5",
             "size_H0", "size_H1", "context_surprise", "uzzi_novelty", "expert_coverage", "delayed_recognition"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config)
    for k in REQUIRED:
        if k not in config:
            raise ValueError(f"FATAL: '{k}' is required in config")
    for k in ["measures_path", "fields_path", "extra_path", "uzzi_path", "sourati_path"]:
        if not Path(config[k]).exists():
            raise FileNotFoundError(f"FATAL: {config[k]} missing")
    out = Path(config["output_dir"])
    init_directory(out, overwrite=args.overwrite)
    shutil.copy(args.config, out / "config.yaml")
    y0, y1 = config["years"]
    nb = config["ref_bins"]

    work = (pl.scan_parquet(config["measures_path"])
            .select("wid", "cd5", "fang_f", "fang_g", "l_surprise", "l_emergence", "novel_pair_frac", "all_cites",
                    log_citers5=(pl.col("cites5").fill_null(0) + 1).log(), log_refs=(pl.col("nrefs") + 1).log())
            .join(pl.scan_parquet(config["extra_path"]).select(
                "wid", ctx_raw="context_surprise",
                delayed_recognition=(pl.col("sb_B").clip(0, None) + 1).log()), on="wid", how="left")
            .join(pl.scan_parquet(config["uzzi_path"]).select("wid", uzzi_raw=-pl.col("uzzi_z10")), on="wid", how="left")
            .join(pl.scan_parquet(config["sourati_path"]).select("wid", expert_coverage="bridge_med"), on="wid", how="left"))
    parts, lines = [], []
    for f in config["fields"]:
        d = (pl.scan_parquet(config["fields_path"]).filter((pl.col("field") == f) & pl.col("yr").is_between(y0, y1))
             .select("wid", "field", "yr", "size_H0", "size_H1").join(work, on="wid", how="inner").collect())
        n0 = d.height
        d = d.drop_nulls([c for c in METRICS14 if c not in ("context_surprise", "uzzi_novelty")] + ["ctx_raw", "uzzi_raw"])
        rb = (pl.col("log_refs").rank("dense").over("yr") * nb // (pl.col("log_refs").rank("dense").max().over("yr") + 1))
        d = (d.with_columns(_rb=rb)
             .with_columns([(pl.col(r).rank("average").over(["yr", "_rb"]) / pl.len().over(["yr", "_rb"])).alias(c)
                            for r, c in [("ctx_raw", "context_surprise"), ("uzzi_raw", "uzzi_novelty")]])
             .select("wid", "field", "yr", (pl.col("size_H0") > 0).alias("gap"), "all_cites", *METRICS14))
        parts.append(d)
        lines.append(f"{f}: {n0:,} works, {d.height:,} with all 14 metrics ({d.height / n0:.1%})")
        print(lines[-1], flush=True)
    pl.concat(parts).write_parquet(out / "metrics14.parquet")
    (out / "summary.txt").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
