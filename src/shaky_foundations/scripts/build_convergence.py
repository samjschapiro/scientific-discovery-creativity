"""Convergent vs divergent recombination in our own concept space (a remote-associates analogue).

For every paper in the measures table, take its concept pairs on the frozen novelty layer (as `novel_pair_frac`
in atom_measures.pair_novelty). A pair is new if the two concepts never co-occurred in an earlier-year paper. New
pairs are then graded by how expected the link was:

  - structurally: overlap of the two concepts' prior co-occurrence neighbourhoods relative to chance,
    lift = log((common + 1) / (deg_a * deg_b / K + 1)). A high-lift new pair closes a gap the network already
    implied (convergent, like the Remote Associates Test, or filling a hole); a low-lift one is a jump between
    unconnected regions (divergent, like the Divergent Association Task).
  - semantically: cosine similarity of the two concepts' centroids (Jerry Luo's holes are gaps in embedding space).

Almost every new pair shares at least one neighbour after 2008 (the graph is dense), so a binary "bridged" flag
says little; the split is graded instead. Each year's new pairs are split at that year's median lift (and median
similarity), so the expected and remote shares add up to novel_frac and are comparable across years.

The prior co-occurrence graph (all canonical corpus papers, years < the paper's year) is held as a bit matrix
(concepts x concepts) and updated year by year; common neighbours are popcounts of AND-ed rows.

Per paper:
  n_pairs, n_new        concept pairs; new pairs
  novel_frac            share of pairs that are new (equals measures' novel_pair_frac; checked)
  expected_new_frac     share of pairs that are new with lift >= the year's median (convergent)
  remote_new_frac       share of pairs that are new with lift < the year's median (divergent)
  near_new_frac         share of pairs that are new with similarity >= the year's median
  far_new_frac          share of pairs that are new with similarity < the year's median
  new_lift, new_sim     mean lift and similarity over the paper's new pairs (null if none)
  expected_share        expected_new_frac / novel_frac (null if no new pair)
  bridged_frac          share of pairs that are new and share >= 1 neighbour (kept for reference)

Outputs (output_dir): convergence.parquet, summary.txt

    uv run python src/shaky_foundations/scripts/build_convergence.py configs/shaky_foundations/build_convergence.yaml
"""

import argparse
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.data import open_lacuna
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "lacuna_dir", "lacuna_package", "measures_path", "novelty_layer", "n_concepts",
            "year_max", "centroids_path", "chunk", "debug_n"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    if not config["novelty_layer"].startswith("f"):
        raise ValueError("FATAL: novelty_layer must be a frozen (f*) layer; c* layers use hindsight")
    if not Path(config["measures_path"]).exists():
        raise FileNotFoundError(f"FATAL: {config['measures_path']} missing")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    outdir = config["output_dir"] + ("_debug" if args.debug else "")
    out = init_directory(outdir, overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    t0 = time.time()

    con = open_lacuna(config["lacuna_dir"], config["lacuna_package"])
    layer, ymax, K = config["novelty_layer"], int(config["year_max"]), int(config["n_concepts"])
    con.execute(f"""
        CREATE TEMP TABLE pc AS SELECT DISTINCT pid, year, {layer} AS c FROM atoms
        WHERE run_rank = 1 AND {layer} IS NOT NULL AND year <= {ymax}
          AND pid IN (SELECT pid FROM papers WHERE pid = canonical_pid)""")
    if con.sql("SELECT max(c) FROM pc").fetchall()[0][0] >= K:
        raise ValueError("FATAL: concept id >= n_concepts")
    focal = pl.read_parquet(config["measures_path"], columns=["pid", "year", "novel_pair_frac"])
    if args.debug:
        focal = focal.sample(config["debug_n"], seed=0)
    con.register("focal_df", focal.select("pid"))
    con.execute("CREATE TEMP TABLE focal AS SELECT DISTINCT pid FROM focal_df")
    # Edges with the first year each pair co-occurred; focal papers' pairs.
    con.execute("CREATE TEMP TABLE edges AS SELECT a.c c1, b.c c2, min(a.year) y FROM pc a JOIN pc b "
                "ON a.pid = b.pid AND a.c < b.c GROUP BY ALL")
    con.execute("CREATE TEMP TABLE fpairs AS SELECT a.pid, a.year, a.c c1, b.c c2 FROM pc a JOIN focal USING (pid) "
                "JOIN pc b ON b.pid = a.pid AND a.c < b.c")
    print(f"edges {con.sql('SELECT count(*) FROM edges').fetchall()[0][0]:,}; focal pairs "
          f"{con.sql('SELECT count(*) FROM fpairs').fetchall()[0][0]:,} ({time.time() - t0:.0f}s)", flush=True)

    nbytes = (K + 7) // 8
    bits = np.zeros((K, nbytes), dtype=np.uint8)
    cent = np.load(config["centroids_path"]).astype(np.float32)   # unit-normalised concept centroids
    if cent.shape[0] != K:
        raise ValueError(f"FATAL: centroids have {cent.shape[0]} rows, expected {K}")
    deg = np.zeros(K, dtype=np.int64)

    def add_edges(a: np.ndarray, b: np.ndarray) -> None:
        for u, v in ((a, b), (b, a)):
            np.bitwise_or.at(bits, (u, v >> 3), (1 << (v & 7)).astype(np.uint8))
        np.add.at(deg, a, 1)
        np.add.at(deg, b, 1)

    years = sorted(con.sql("SELECT DISTINCT year FROM fpairs").pl()["year"].to_list())
    y0 = con.sql("SELECT min(y) FROM edges").fetchall()[0][0]
    for y in range(y0, years[0]):   # edges before the first focal year
        e = con.sql(f"SELECT c1, c2 FROM edges WHERE y = {y}").pl()
        add_edges(e["c1"].to_numpy().astype(np.int64), e["c2"].to_numpy().astype(np.int64))
    parts = []
    prev = years[0]
    for y in years:
        for yy in range(prev, y):   # edges first seen in years [prev, y)
            e = con.sql(f"SELECT c1, c2 FROM edges WHERE y = {yy}").pl()
            add_edges(e["c1"].to_numpy().astype(np.int64), e["c2"].to_numpy().astype(np.int64))
        prev = y
        fp = con.sql(f"SELECT pid, c1, c2 FROM fpairs WHERE year = {y}").pl()
        a, b = fp["c1"].to_numpy().astype(np.int64), fp["c2"].to_numpy().astype(np.int64)
        seen = (bits[a, b >> 3] >> (b & 7)) & 1
        common = np.zeros(len(a), dtype=np.int64)
        new = np.flatnonzero(seen == 0)
        for s in range(0, len(new), config["chunk"]):
            idx = new[s: s + config["chunk"]]
            common[idx] = np.bitwise_count(bits[a[idx]] & bits[b[idx]]).sum(axis=1)
        is_new = seen == 0
        # Overlap of prior neighbourhoods relative to chance: lift = log((common + 1) / (deg_a deg_b / K + 1)).
        lift = np.log((common + 1) / (deg[a] * deg[b] / K + 1))
        sim = np.einsum("ij,ij->i", cent[a], cent[b])            # semantic closeness of the two concepts
        cut_l = np.median(lift[is_new]) if is_new.any() else np.inf
        cut_s = np.median(sim[is_new]) if is_new.any() else np.inf
        parts.append(pl.DataFrame({
            "pid": fp["pid"], "new": is_new,
            "exp_l": is_new & (lift >= cut_l), "rem_l": is_new & (lift < cut_l),
            "exp_s": is_new & (sim >= cut_s), "rem_s": is_new & (sim < cut_s),
            "lift": np.where(is_new, lift, np.nan), "sim": np.where(is_new, sim, np.nan),
            "bridged": is_new & (common > 0)})
            .group_by("pid").agg(
                n_pairs=pl.len(), novel_frac=pl.col("new").mean(), n_new=pl.col("new").sum(),
                bridged_frac=pl.col("bridged").mean(),
                expected_new_frac=pl.col("exp_l").mean(), remote_new_frac=pl.col("rem_l").mean(),
                near_new_frac=pl.col("exp_s").mean(), far_new_frac=pl.col("rem_s").mean(),
                new_lift=pl.col("lift").fill_nan(None).mean(), new_sim=pl.col("sim").fill_nan(None).mean()))
        print(f"{y}: {len(a):,} pairs, {is_new.mean():.1%} new, {(common[is_new] > 0).mean():.1%} of new bridged; "
              f"median lift {cut_l:.2f}, median similarity {cut_s:.2f} ({time.time() - t0:.0f}s)", flush=True)

    res = pl.concat(parts).with_columns(
        expected_share=pl.when(pl.col("n_new") > 0).then(pl.col("expected_new_frac") / pl.col("novel_frac")).otherwise(None))
    chk = res.join(focal, on="pid").select(pl.corr("novel_frac", "novel_pair_frac")).item()
    diff = res.join(focal, on="pid").select((pl.col("novel_frac") - pl.col("novel_pair_frac")).abs().max()).item()
    if diff > 1e-9:
        raise ValueError(f"FATAL: novel_frac differs from measures' novel_pair_frac (max diff {diff}, r {chk})")
    res.write_parquet(out / "convergence.parquet")
    summ = (f"papers: {res.height:,}\nnovel_frac matches novel_pair_frac exactly\n"
            f"{res.select(pl.exclude('pid')).describe()}\n")
    (out / "summary.txt").write_text(summ)
    print(summ + f"done -> {out} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
