"""Human-aware accessibility (Sourati & Evans 2023; same measure as build_oa_fields_sourati.py) for Agents4Science
2025 papers and the 2025 comparison papers, built only from the June 2026 OpenAlex snapshot, on Midway3.

For each focal paper and each pair (i, j) of its level 2-5 concepts (from tag_concepts.py, the same pairs as
a4s_new_pairs.py): n_ij = number of distinct authors who had published on concept i and on concept j (in any works)
before 2025. Per paper: bridge_med = median over its pairs of log(1 + n_ij) (the expert_coverage metric in
build_metrics14), bridge_p10 = 10th percentile, nobridge_frac = share of pairs with n_ij = 0.

Why 2026 only: author ids changed between the TIP (2023) and 2026 snapshots (77% of TIP authorships keep their id;
check_author_ids.py), so histories are built from one snapshot. Author ids and concepts are the 2026 snapshot's for
every work published 2024 or earlier; only concepts that occur in focal pairs are kept.

Inputs (A4S = /scratch/.../sdc_a4s): new_pairs.duckdb (tables fp, fc from a4s_new_pairs.py)
Output: A4S/accessibility.parquet  id, group, n_cpairs, bridge_med, bridge_p10, nobridge_frac

Usage: sbatch a4s_accessibility.sbatch (resumable: skips files already extracted and pair chunks already counted)
"""
import glob
import os
import time
from multiprocessing import Pool

import duckdb

SNAP = "/project/jevans/beichen/data/openalex-snapshot-202606/data/parquet/works"
A4S = f"/scratch/midway3/{os.environ['USER']}/sdc_a4s"
PARTS = f"{A4S}/acc_parts"
K = 64
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:6.0f}s]", *a, flush=True)


def extract(task):
    """One snapshot file -> distinct (author, concept) for works published 2024 or earlier, focal concepts only."""
    i, f = task
    out = f"{PARTS}/ac_{i:05d}.parquet"
    if os.path.exists(out):
        return i
    con = duckdb.connect()
    con.execute("SET threads=2")
    con.execute(f"CREATE TABLE fc AS SELECT * FROM read_parquet('{A4S}/focal_concepts.parquet')")
    con.execute(f"""COPY (WITH w AS (SELECT id, authorships, concepts FROM read_parquet('{f}') WHERE publication_year <= 2024),
        a AS (SELECT id, CAST(replace(x.author.id, 'https://openalex.org/A', '') AS BIGINT) au
              FROM (SELECT id, unnest(authorships) x FROM w) WHERE x.author.id IS NOT NULL),
        c AS (SELECT id, CAST(replace(y.id, 'https://openalex.org/C', '') AS BIGINT) cid
              FROM (SELECT id, unnest(concepts) y FROM w) WHERE y.level BETWEEN 2 AND 5)
        SELECT DISTINCT a.au, c.cid FROM a JOIN c USING (id) SEMI JOIN fc USING (cid))
        TO '{out}.tmp' (FORMAT parquet)""")
    os.replace(f"{out}.tmp", out)
    return i


if __name__ == "__main__":
    os.makedirs(PARTS, exist_ok=True)
    os.makedirs(f"{A4S}/tmp", exist_ok=True)
    src = duckdb.connect(f"{A4S}/new_pairs.duckdb", read_only=True)
    src.execute(f"COPY fc TO '{A4S}/focal_concepts.parquet' (FORMAT parquet)")
    src.execute(f"COPY fp TO '{A4S}/focal_pairs.parquet' (FORMAT parquet)")
    src.close()

    files = sorted(glob.glob(f"{SNAP}/updated_date=*/*.parquet"))
    with Pool(int(os.environ.get("SLURM_CPUS_PER_TASK", 32)) // 2) as p:
        for k, _ in enumerate(p.imap_unordered(extract, list(enumerate(files)))):
            if k % 400 == 0:
                log(f"extract {k}/{len(files)}")
    log("extraction done")

    con = duckdb.connect(f"{A4S}/accessibility.duckdb")
    con.execute("SET threads=32"); con.execute("SET memory_limit='1000GB'")
    con.execute(f"SET temp_directory='{A4S}/tmp'"); con.execute("SET preserve_insertion_order=false")
    have = {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}
    if "ac" not in have:
        con.execute(f"CREATE TABLE ac AS SELECT DISTINCT au, cid FROM read_parquet('{PARTS}/ac_*.parquet') ORDER BY cid, au")
        con.execute("CREATE TABLE csize AS SELECT cid, count(*) n FROM ac GROUP BY cid")
        log("author-concepts:", con.execute("SELECT count(*), count(DISTINCT au), count(DISTINCT cid) FROM ac").fetchall())
    if "q" not in have:
        # Count from the concept with fewer authors (cs) into the one with more (cb).
        con.execute(f"""CREATE TABLE q AS SELECT c1, c2,
            CASE WHEN coalesce(z1.n, 0) <= coalesce(z2.n, 0) THEN c1 ELSE c2 END cs,
            CASE WHEN coalesce(z1.n, 0) <= coalesce(z2.n, 0) THEN c2 ELSE c1 END cb
          FROM (SELECT DISTINCT c1, c2 FROM read_parquet('{A4S}/focal_pairs.parquet')) p
          LEFT JOIN csize z1 ON z1.cid = p.c1 LEFT JOIN csize z2 ON z2.cid = p.c2""")
        con.execute("CREATE TABLE nij (c1 BIGINT, c2 BIGINT, n BIGINT, chunk INT)")
        log("pairs:", con.execute("""SELECT count(*), sum(least(coalesce(z1.n,0), coalesce(z2.n,0))) FROM q
            LEFT JOIN csize z1 ON z1.cid = q.c1 LEFT JOIN csize z2 ON z2.cid = q.c2""").fetchall())
    done = {r[0] for r in con.execute("SELECT DISTINCT chunk FROM nij").fetchall()}
    for k in range(K):
        if k in done:
            continue
        con.execute("BEGIN")
        con.execute(f"""INSERT INTO nij SELECT q.c1, q.c2, count(b.au), {k} FROM (SELECT * FROM q WHERE hash(cs) % {K} = {k}) q
          LEFT JOIN ac a ON a.cid = q.cs LEFT JOIN ac b ON b.au = a.au AND b.cid = q.cb GROUP BY 1, 2""")
        con.execute("COMMIT")
        if k % 8 == 0:
            log("pair chunk", k)
    con.execute(f"""COPY (SELECT fp.id, fp.grp AS "group", count(*) n_cpairs, median(ln(1 + nij.n)) bridge_med,
        quantile_cont(ln(1 + nij.n), 0.1) bridge_p10, avg((nij.n = 0)::INT) nobridge_frac
      FROM read_parquet('{A4S}/focal_pairs.parquet') fp JOIN nij USING (c1, c2) GROUP BY 1, 2)
      TO '{A4S}/accessibility.parquet' (FORMAT parquet)""")
    print(con.execute(f"""SELECT "group", count(*), median(bridge_med), avg(nobridge_frac)
      FROM read_parquet('{A4S}/accessibility.parquet') GROUP BY 1""").fetchall(), flush=True)
    log("done")
