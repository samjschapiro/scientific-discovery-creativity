"""Case studies: notable papers in distinct regions of the variation x selection x dispersal space.

Factor scores come from the published factor solution (factors_v4), applied exactly as in taxonomy_figures.py:
within-year percentile ranks, regression scores, then percentiles across the sample. "Notable" = in the top
`notable_pct` of 2025 total citations within its publication year (OpenAlex counts, not only in-corpus).
Consolidation is not used to define regions: citation volume is one of its two measures, so almost every notable
paper is high on it.

Each paper is placed in a region by its percentile on each of the three factors: high (>= hi), low (<= lo), or
middle. For every region with all three factors high or low (8 octants) the script lists the most-cited
notable papers.

Outputs (output_dir): scores_notable.parquet (all notable papers with factor percentiles and region),
case_studies.csv (top papers per octant), summary.txt

    uv run python src/shaky_foundations/scripts/factor_case_studies.py configs/shaky_foundations/factor_case_studies.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.scripts.analyze_factors import add_derived
from src.shaky_foundations.scripts.factor_robustness import pct
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "extra_measures_paths", "factors_dir", "fields_path", "factor_names",
            "region_factors", "notable_pct", "hi", "lo", "per_region"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for f in ["loadings.csv", "spearman.csv", "config.yaml"]:
        if not (Path(config["factors_dir"]) / f).exists():
            raise FileNotFoundError(f"FATAL: {config['factors_dir']}/{f} missing")
    if len(config["region_factors"]) != 3:
        raise ValueError("FATAL: region_factors must name exactly three factors")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")

    fdir = Path(config["factors_dir"])
    load = pl.read_csv(fdir / "loadings.csv")
    cols = load["measure"].to_list()
    rot = load.drop("measure").to_numpy()
    names = [config["factor_names"][f"F{i + 1}"] for i in range(rot.shape[1])]

    raw = add_derived(pl.read_parquet(config["measures_path"]))
    for extra in config["extra_measures_paths"]:
        raw = raw.join(pl.read_parquet(extra).drop("n_pairs", strict=False), on="pid", how="left")
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()).drop_nulls(cols)
    x = pct(df, cols)
    corr = np.corrcoef(x, rowvar=False)
    if not np.allclose(corr, pl.read_csv(fdir / "spearman.csv").drop("measure").to_numpy(), atol=1e-6):
        raise ValueError("FATAL: rebuilt correlation matrix differs from the saved factor run")
    s = ((x - x.mean(0)) / x.std(0)) @ np.linalg.solve(corr, rot)
    s_pct = (np.argsort(np.argsort(s, axis=0), axis=0) + 0.5) / len(s)
    df = df.with_columns([pl.Series(n, s_pct[:, j]) for j, n in enumerate(names)])
    if Path(config["fields_path"]).exists():
        df = df.join(pl.read_parquet(config["fields_path"]).unique("openalex_id").select("openalex_id", "field", "subfield"),
                     on="openalex_id", how="left")

    df = df.with_columns(cite_pct=(pl.col("cites_total_2025").rank("average").over("year") - 0.5)
                         / pl.col("cites_total_2025").count().over("year"))
    notable = df.filter(pl.col("cite_pct") >= 1 - config["notable_pct"])
    hi, lo = config["hi"], config["lo"]
    rf = config["region_factors"]

    def band(c):
        return pl.when(pl.col(c) >= hi).then(pl.lit("high")).when(pl.col(c) <= lo).then(pl.lit("low")).otherwise(pl.lit("mid"))

    notable = notable.with_columns([band(f).alias(f"{f}_band") for f in rf]).with_columns(
        region=pl.concat_str([pl.lit(f"{f[:3]}:") + pl.col(f"{f}_band") for f in rf], separator=" "))
    keep = ["title", "year", "venue", "field", "subfield", "cites_total_2025", "cite_pct", *names, "region"]
    notable.select([c for c in keep if c in notable.columns]).write_parquet(out / "scores_notable.parquet")

    octants = notable.filter(pl.all_horizontal([pl.col(f"{f}_band") != "mid" for f in rf]))
    cases = (octants.sort("cites_total_2025", descending=True).group_by("region", maintain_order=True)
             .head(config["per_region"]).sort(["region", "cites_total_2025"], descending=[False, True]))
    cases.select([c for c in keep if c in cases.columns]).write_csv(out / "case_studies.csv")

    counts = notable.group_by("region").len().sort("region")
    with pl.Config(tbl_rows=200, tbl_width_chars=260, fmt_str_lengths=90, float_precision=2):
        summ = (f"notable papers (top {config['notable_pct']:.0%} of 2025 citations within year): {notable.height:,} of {df.height:,}\n"
                f"high >= {hi}, low <= {lo}\n{counts}\n\n"
                f"{cases.select(['region', 'title', 'year', 'cites_total_2025', *rf])}\n")
    (out / "summary.txt").write_text(summ)
    print(summ + f"done -> {out}")


if __name__ == "__main__":
    main()
