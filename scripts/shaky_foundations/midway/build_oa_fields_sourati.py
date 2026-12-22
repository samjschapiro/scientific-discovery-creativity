"""Expert bridges between a work's concepts (Sourati & Evans 2023, human-aware AI) for the 19-field works, 1993-2019.

In Sourati & Evans' author-concept hypergraph, two concepts are close for humans when many scientists have worked on
both; pairs few or no scientists bridge are "human-inaccessible". For a focal work published in year t and each pair
(i, j) of its level 2-5 OpenAlex concepts: n_ij = number of distinct authors (OpenAlex author ids, all_authorships)
who had published on concept i and on concept j (in any works) before year t. Exact counts.
Per work (low = less accessible to existing experts):
  bridge_med   median over its pairs of log(1 + n_ij)
  bridge_p10   10th percentile of log(1 + n_ij) (its least-bridged combinations)
  nobridge_frac share of its pairs with n_ij = 0
  n_cpairs
Inputs from probe_sourati.py (same scratch database): wc (work-concept), ac (author, concept, first year), csize.
Resumable by year. Output: ~/sdc_tmp/oa_fields/sourati.parquet
"""
import os, time
import duckdb

HOME = os.path.expanduser("~/sdc_tmp/oa_fields")
OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_sourati"
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)

con = duckdb.connect(f"{OUT}/work.duckdb")
con.execute("SET threads=32"); con.execute("SET memory_limit='1100GB'")
con.execute(f"SET temp_directory='{OUT}/tmp'"); con.execute("SET preserve_insertion_order=false")
have = {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}
assert {"wc", "ac", "csize"} <= have, "run probe_sourati.py first"
if "res" not in have:
    con.execute("CREATE TABLE res (wid BIGINT, yr INT, n_cpairs BIGINT, bridge_med DOUBLE, bridge_p10 DOUBLE, nobridge_frac DOUBLE)")
    con.execute(f"CREATE OR REPLACE TABLE foc AS SELECT DISTINCT wid, yr FROM read_parquet('{HOME}/measures.parquet')")
    con.execute("CREATE OR REPLACE TABLE ac_idx AS SELECT * FROM ac ORDER BY cid, au")
done = {r[0] for r in con.execute("SELECT DISTINCT yr FROM res").fetchall()}

for y in range(1993, 2020):
    if y in done:
        continue
    con.execute(f"""CREATE OR REPLACE TEMP TABLE sp AS SELECT a.wid, a.cid AS c1, b.cid AS c2
      FROM (SELECT wid FROM foc WHERE yr = {y}) f JOIN wc a USING (wid) JOIN wc b ON a.wid = b.wid AND a.cid < b.cid""")
    con.execute(f"""CREATE OR REPLACE TEMP TABLE cz AS SELECT cid, max(n) AS n FROM csize WHERE y < {y} GROUP BY cid""")
    con.execute("""CREATE OR REPLACE TEMP TABLE q AS SELECT DISTINCT c1, c2,
        CASE WHEN coalesce(z1.n, 0) <= coalesce(z2.n, 0) THEN c1 ELSE c2 END AS cs,
        CASE WHEN coalesce(z1.n, 0) <= coalesce(z2.n, 0) THEN c2 ELSE c1 END AS cb
      FROM (SELECT DISTINCT c1, c2 FROM sp) p LEFT JOIN cz z1 ON z1.cid = p.c1 LEFT JOIN cz z2 ON z2.cid = p.c2""")
    con.execute(f"""CREATE OR REPLACE TEMP TABLE nij AS SELECT q.c1, q.c2, count(b.au) AS n FROM q
      LEFT JOIN ac_idx a ON a.cid = q.cs AND a.fy < {y}
      LEFT JOIN ac_idx b ON b.au = a.au AND b.cid = q.cb AND b.fy < {y} GROUP BY 1, 2""")
    con.execute("BEGIN")
    con.execute(f"""INSERT INTO res SELECT sp.wid, {y}, count(*), median(ln(1 + nij.n)), quantile_cont(ln(1 + nij.n), 0.1),
      avg((nij.n = 0)::INT) FROM sp JOIN nij USING (c1, c2) GROUP BY sp.wid""")
    con.execute("COMMIT")
    log("year", y, con.execute(f"""SELECT (SELECT count(*) FROM q), count(*), median(bridge_med), median(nobridge_frac)
      FROM res WHERE yr = {y}""").fetchall())

con.execute(f"COPY res TO '{HOME}/sourati.parquet' (FORMAT PARQUET)")
log("sourati:", con.execute("SELECT count(*), median(bridge_med), median(bridge_p10), avg(nobridge_frac) FROM res").fetchall())
log("done")
