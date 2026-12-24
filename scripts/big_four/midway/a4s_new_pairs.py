"""New concept pairs (Wang et al. 2017; same rule as build_oa_fields.py) for Agents4Science 2025 papers and the 2025
comparison papers, on Midway3.

For each paper, its pairs of level 2-5 concepts (from tag_concepts.py, so both groups are tagged the same way). A pair
is new if no work published before 2025 has both concepts. History: every OpenAlex work in the TIP snapshot
(works_to_concepts_2-5, ends 2023-09; no score floor) plus the June 2026 snapshot's 2023-2024 works (level 2-5
concepts, no score floor). Only pairs that occur in the focal papers are checked.

Inputs (A4S = /scratch/.../sdc_a4s): a4s_tags.parquet, human2025_tags.parquet, concept_names.parquet,
  snapshot_2025/concepts_2023_2025/
Output: A4S/new_pairs.parquet  id, group, n_pairs, new_pair_frac

Usage: sbatch a4s_new_pairs.sbatch
"""
import os
import time

import duckdb

TIP = "/project/jevans/tip/data/openalex"
A4S = f"/scratch/midway3/{os.environ['USER']}/sdc_a4s"
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:6.0f}s]", *a, flush=True)

con = duckdb.connect(f"{A4S}/new_pairs.duckdb")
con.execute("SET threads=32"); con.execute("SET memory_limit='400GB'")
con.execute(f"SET temp_directory='{A4S}/tmp'"); con.execute("SET preserve_insertion_order=false")

con.execute(f"""CREATE OR REPLACE TABLE foc AS SELECT DISTINCT t.id, t.grp, t.concept_id cid FROM (
    SELECT id, 'a4s' grp, concept_id FROM read_parquet('{A4S}/a4s_tags.parquet')
    UNION ALL SELECT id, 'human' grp, concept_id FROM read_parquet('{A4S}/human2025_tags.parquet')) t
  JOIN read_parquet('{A4S}/concept_names.parquet') n ON n.concept_id = t.concept_id WHERE n.level BETWEEN 2 AND 5""")
con.execute("CREATE OR REPLACE TABLE fp AS SELECT a.id, a.grp, a.cid c1, b.cid c2 FROM foc a JOIN foc b ON a.id = b.id AND a.cid < b.cid")
con.execute("CREATE OR REPLACE TABLE pairs AS SELECT DISTINCT c1, c2 FROM fp")
con.execute("CREATE OR REPLACE TABLE fc AS SELECT DISTINCT cid FROM foc")
log("focal papers, pair instances, distinct pairs:",
    con.execute("SELECT (SELECT count(DISTINCT id) FROM foc), (SELECT count(*) FROM fp), (SELECT count(*) FROM pairs)").fetchall())

# History, restricted to concepts that occur in focal pairs.
con.execute(f"""CREATE OR REPLACE TABLE hist AS
  SELECT CAST(regexp_extract(work_id, '(\\d+)$') AS BIGINT) wid, CAST(regexp_extract(concept_id, '(\\d+)$') AS BIGINT) cid
    FROM read_parquet('{TIP}/works_to_concepts_2-5.parquet/*.parquet')
    WHERE CAST(regexp_extract(concept_id, '(\\d+)$') AS BIGINT) IN (SELECT cid FROM fc)
  UNION
  SELECT CAST(substr(wid, 2) AS BIGINT) wid, concept_id cid FROM read_parquet('{A4S}/snapshot_2025/concepts_2023_2025/*.parquet')
    WHERE yr <= 2024 AND level BETWEEN 2 AND 5 AND concept_id IN (SELECT cid FROM fc)""")
log("history rows:", con.execute("SELECT count(*), count(DISTINCT wid) FROM hist").fetchall())

con.execute("CREATE OR REPLACE TABLE seen (c1 BIGINT, c2 BIGINT)")
K = 32
for k in range(K):
    con.execute(f"""INSERT INTO seen SELECT DISTINCT a.cid, b.cid FROM hist a JOIN hist b ON a.wid = b.wid AND a.cid < b.cid
      SEMI JOIN pairs p ON p.c1 = a.cid AND p.c2 = b.cid WHERE a.wid % {K} = {k}""")
    if k % 8 == 0:
        log("chunk", k)
con.execute("CREATE OR REPLACE TABLE seen1 AS SELECT DISTINCT c1, c2 FROM seen")
log("pairs seen before 2025:", con.execute("SELECT count(*) FROM seen1").fetchone()[0])

con.execute(f"""COPY (SELECT fp.id, fp.grp AS "group", count(*) n_pairs, avg((s.c1 IS NULL)::INT) new_pair_frac
  FROM fp LEFT JOIN seen1 s USING (c1, c2) GROUP BY 1, 2) TO '{A4S}/new_pairs.parquet' (FORMAT parquet)""")
print(con.execute(f"""SELECT "group", count(*), avg(n_pairs), avg(new_pair_frac), avg((new_pair_frac > 0)::INT)
  FROM read_parquet('{A4S}/new_pairs.parquet') GROUP BY 1""").fetchall(), flush=True)
log("done")
