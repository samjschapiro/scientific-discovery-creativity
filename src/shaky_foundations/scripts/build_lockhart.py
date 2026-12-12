"""Per-paper Lockhart et al. measures (Jeff Lockhart's own OpenAlex scores) joined to our papers.

Inputs (lockhart_raw_dir, extracted on Midway3; see SOURCE.txt there):
  prescience_oa_ours.parquet  rows UID x subject; raw surprise/prescience are per paper (constant across subjects)
  emergence_oa_ours.parquet   one row per paper: distance of its keyword to emerging clusters, and emergence_pct
                              (reversed percent rank within year x subject over his full population)
Versions (Lockhart's model12_all_oa): oac26s = OpenAlex concepts, oajs = journals within subject, oaj = journals.

Each of our papers is matched on its OpenAlex ID, else on the duplicate record holding its Fang & Evans data.

Outputs (output_dir): lockhart.parquet (pid, l_surprise, l_prescience [concepts], l_surprise_j, l_prescience_j
[journals within subject], l_emergence), summary.txt

    uv run python src/shaky_foundations/scripts/build_lockhart.py configs/shaky_foundations/build_lockhart.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "lockhart_raw_dir", "measures_path"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config_path)
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    raw = Path(config["lockhart_raw_dir"])

    pres = (pl.read_parquet(raw / "prescience_oa_ours.parquet")
            .group_by("UID").agg(l_surprise=pl.col("oac26s_surprise").first(), l_prescience=pl.col("oac26s_prescience").first(),
                                 l_surprise_j=pl.col("oajs_surprise").first(), l_prescience_j=pl.col("oajs_prescience").first(),
                                 n_const=pl.col("oac26s_prescience").n_unique()))
    if (pres["n_const"] > 1).any():
        raise ValueError("FATAL: raw prescience varies across a paper's subject rows")
    emer = pl.read_parquet(raw / "emergence_oa_ours.parquet").select("UID", l_emergence="emergence_pct")
    if emer["UID"].is_duplicated().any():
        raise ValueError("FATAL: more than one emergence row per paper")
    scores = pres.drop("n_const").join(emer, on="UID", how="full", coalesce=True)

    m = pl.read_parquet(config["measures_path"], columns=["pid", "year", "openalex_id", "fang_id"])
    a = m.join(scores, left_on="openalex_id", right_on="UID", how="inner")
    b = m.join(a.select("pid"), on="pid", how="anti").join(scores, left_on="fang_id", right_on="UID", how="inner")
    res = pl.concat([a, b], how="diagonal_relaxed").select(["pid"] + [c for c in scores.columns if c != "UID"])
    res.write_parquet(out / "lockhart.parquet")
    cov = (m.join(res, on="pid", how="left").group_by((pl.col("year") // 5) * 5).agg(
        n=pl.len(), **{c: pl.col(c).is_not_null().mean() for c in ["l_prescience", "l_prescience_j", "l_emergence"]})
        .sort("year"))
    summ = (f"papers: {m.height:,}; matched on OpenAlex ID {a.height:,}, on the Fang & Evans record {b.height:,}\n"
            f"coverage by 5-year bin:\n{cov}\n")
    (out / "summary.txt").write_text(summ)
    print(summ + f"done -> {out}")


if __name__ == "__main__":
    main()
