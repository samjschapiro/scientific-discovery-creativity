"""Recompute creativity measures for ICLR-linked papers dated by first public appearance.

Every ICLR submission is public on OpenReview from the submission deadline, in the autumn before the conference year.
The corpus, however, dates accepted papers by their proceedings (ICLR) year and most rejected papers by an earlier
arXiv preprint, so within-year comparisons mix dating bases (see review_factors.py). Here each linked paper is dated
    first_year = min(first ICLR year of any of its submissions - 1, corpus year)
and every date-dependent measure is recomputed on that date (src/peer_review/measures.py moves the paper's own record
to that date). Two further focal groups, never overlapping the ICLR papers:
  validation   `n_validation` corpus papers from measures_v4 (years in `validation_years`) at their corpus year; their
               values must reproduce shaky_foundations measures_v4 / prescience_v2 (checked in summary.txt)
  population   `n_population` eligible corpus papers per year in `population_years` (beyond measures_v4) at their
               corpus year, as the reference distribution for percentiles in those years

Outputs (output_dir): measures.parquet (pid, group, year used, corpus year, measures), validation.csv, summary.txt.

    uv run python src/peer_review/scripts/redate_measures.py configs/peer_review/redate_measures.yaml
"""

import argparse
import shutil
import sys
import time
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.peer_review.measures import build_edges, compute_cd, compute_prescience, embedding_measures, open_lacuna, pair_novelty
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "link_dir", "lacuna_dir", "lacuna_package", "ref_measures_path", "ref_prescience_path",
            "cd_window_years", "novelty_layer", "vector_layer", "future_years", "recent_years", "adoption_min", "eps",
            "validation_years", "n_validation", "population_years", "n_population", "seed", "duckdb_memory_limit",
            "duckdb_temp_dir"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for key in ["ref_measures_path", "ref_prescience_path"]:
        if not Path(config[key]).exists():
            raise FileNotFoundError(f"FATAL: {config[key]} missing")
    if not (Path(config["link_dir"]) / "submissions.parquet").exists():
        raise FileNotFoundError("FATAL: run link_iclr first")


def timed(label, fn, *a):
    t = time.time()
    r = fn(*a)
    print(f"[{time.time() - t:6.0f}s] {label}", flush=True)
    return r


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")

    subs = pl.read_parquet(Path(config["link_dir"]) / "submissions.parquet").filter("matched")
    iclr = (subs.group_by("cpid").agg(first_iclr=pl.col("year").min(), c_year=pl.col("c_year").first())
            .with_columns(year=pl.min_horizontal(pl.col("first_iclr") - 1, pl.col("c_year")))
            .select(pid=pl.col("cpid").cast(pl.Int32), year=pl.col("year").cast(pl.Int32), group=pl.lit("iclr")))

    con = open_lacuna(config["lacuna_dir"], config["lacuna_package"], config["duckdb_memory_limit"], config["duckdb_temp_dir"])
    ref = pl.read_parquet(config["ref_measures_path"], columns=["pid", "year"])
    vy = config["validation_years"]
    val = (ref.filter(pl.col("year").is_between(vy[0], vy[1])).join(iclr, on="pid", how="anti")
           .sample(n=config["n_validation"], seed=config["seed"]).select(pl.col("pid").cast(pl.Int32), pl.col("year").cast(pl.Int32), group=pl.lit("validation")))
    py = ",".join(str(y) for y in config["population_years"])
    pop = con.sql(f"""SELECT pid, year FROM papers WHERE year IN ({py}) AND matched AND n_refs_total >= 1 AND n_atoms > 0
                      AND pid = canonical_pid""").pl()
    pop = (pop.join(iclr, on="pid", how="anti").join(val, on="pid", how="anti")
           .group_by("year").map_groups(lambda g: g.sample(n=min(config["n_population"], g.height), seed=config["seed"]))
           .select(pl.col("pid").cast(pl.Int32), pl.col("year").cast(pl.Int32), group=pl.lit("population")))
    focal = pl.concat([iclr, val, pop])
    if focal["pid"].n_unique() != focal.height:
        raise ValueError("FATAL: duplicate pid across focal groups")
    print(f"focal: {focal.group_by('group').len().rows()}", flush=True)
    con.register("focal_df", focal.to_arrow())
    con.execute("CREATE TEMP TABLE focal AS SELECT pid, year FROM focal_df")

    timed("edges", build_edges, con)
    timed("cd", compute_cd, con, config["cd_window_years"])
    timed("pair novelty", pair_novelty, con, config["novelty_layer"])
    timed("prescience", compute_prescience, con, config["future_years"], config["recent_years"], config["adoption_min"], config["eps"])
    emb = timed("dsi", embedding_measures, con, str(Path(config["lacuna_dir"]) / f"centroids_{config['vector_layer']}.npy"), config["vector_layer"])
    con.register("emb", emb.to_arrow())
    con.register("groups", focal.select("pid", "group").to_arrow())
    res = con.sql("""
        SELECT f.pid, g."group", f.year, p.year AS corpus_year, p.n_refs_total, cd.n_i, cd.n_j, cd.n_k, cd.cd,
               nv.n_pairs, nv.novel_pair_frac, emb.dsi, pr.n_novel, pr.prescience, pr.novel_pair_adoption, pr.emergence
        FROM focal f JOIN groups g USING (pid) JOIN papers p USING (pid)
        LEFT JOIN cd USING (pid) LEFT JOIN novelty nv USING (pid) LEFT JOIN emb USING (pid) LEFT JOIN prescience pr USING (pid)
        ORDER BY f.pid
    """).pl()
    res.write_parquet(out / "measures.parquet")

    # Validation: papers at their corpus year must reproduce shaky_foundations values.
    refm = pl.read_parquet(config["ref_measures_path"]).join(pl.read_parquet(config["ref_prescience_path"]).drop("n_pairs"), on="pid", how="left")
    v = res.filter(pl.col("group") == "validation").join(refm, on="pid", suffix="_ref")
    cols = ["n_i", "n_j", "n_k", "novel_pair_frac", "dsi", "prescience", "novel_pair_adoption", "emergence"]
    vrows = []
    for c in cols:
        d = v.drop_nulls([c, c + "_ref"])
        vrows.append({"measure": c, "n": d.height, "max_abs_diff": (d[c] - d[c + "_ref"]).abs().max(),
                      "share_equal": ((d[c] - d[c + "_ref"]).abs() < 1e-9).mean(),
                      "null_mismatch": v.filter(pl.col(c).is_null() != pl.col(c + "_ref").is_null()).height})
    vt = pl.DataFrame(vrows)
    vt.write_csv(out / "validation.csv")
    ic = res.filter(pl.col("group") == "iclr")
    with pl.Config(tbl_rows=40, tbl_width_chars=200, float_precision=4):
        summ = (f"focal by group: {focal.group_by('group').len().sort('group').rows()}\n"
                f"ICLR papers: year used minus corpus year: {ic.with_columns(d=pl.col('year') - pl.col('corpus_year'))['d'].value_counts().sort('d').rows()}\n"
                f"ICLR papers with measures: cd {ic['cd'].is_not_null().sum():,}, novel_pair_frac {ic['novel_pair_frac'].is_not_null().sum():,}, "
                f"dsi {ic['dsi'].is_not_null().sum():,}, prescience {ic['prescience'].is_not_null().sum():,}\n\n"
                f"validation against measures_v4 / prescience_v2 (papers at their corpus year):\n{vt}\n")
        (out / "summary.txt").write_text(summ)
        print(summ)
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
