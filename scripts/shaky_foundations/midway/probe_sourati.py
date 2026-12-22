"""Cost probe for a Sourati & Evans (2023) expert-bridge measure on the 19-field works.

For a focal work published in year t and each pair (i, j) of its level 2-5 OpenAlex concepts: n_ij = number of distinct
authors who published on concept i and on concept j (not necessarily in the same work) before t, i.e. the experts
bridging the two concepts in the author-concept hypergraph. Exact counting joins the smaller concept's author set
against the larger's, so cost ~ sum over pairs of min(|A_i|, |A_j|). This probe builds the author-concept first-year
table (kept on scratch for the real build), reports that cost for a random sample of focal works, and times the exact
count on that sample.
"""
import os, time
import duckdb

OA = "/project/jevans/tip/data/openalex"
HOME = os.path.expanduser("~/sdc_tmp/oa_fields")
OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_sourati"
N_SAMPLE = 20000
os.makedirs(f"{OUT}/tmp", exist_ok=True)
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)

con = duckdb.connect(f"{OUT}/work.duckdb")
con.execute("SET threads=32"); con.execute("SET memory_limit='1100GB'")
con.execute(f"SET temp_directory='{OUT}/tmp'"); con.execute("SET preserve_insertion_order=false")
W = lambda c: f"CAST(regexp_extract({c}, 'W([0-9]+)$', 1) AS BIGINT)"
A = lambda c: f"CAST(regexp_extract({c}, 'A([0-9]+)$', 1) AS BIGINT)"
C = lambda c: f"CAST(regexp_extract({c}, 'C([0-9]+)$', 1) AS BIGINT)"

con.execute(f"""CREATE OR REPLACE TABLE wc AS SELECT DISTINCT {W('work_id')} AS wid, {C('concept_id')} AS cid
  FROM read_parquet('{OA}/works_to_concepts_2-5.parquet/*.parquet')""")
log("work-concepts:", con.execute("SELECT count(*), count(DISTINCT cid) FROM wc").fetchall())
con.execute(f"""CREATE OR REPLACE TABLE wa AS SELECT DISTINCT {W('paper_id')} AS wid, {A('au_id')} AS au, year::INT AS yr
  FROM read_parquet('{OA}/all_authorships.parquet/*.parquet') WHERE year <= 2018 AND au_id IS NOT NULL""")
log("authorships:", con.execute("SELECT count(*), count(DISTINCT au), min(yr) FROM wa").fetchall())
con.execute("""CREATE OR REPLACE TABLE ac AS SELECT wa.au, wc.cid, min(wa.yr) AS fy FROM wa JOIN wc USING (wid) GROUP BY 1, 2""")
log("author-concepts:", con.execute("SELECT count(*), median(fy) FROM ac").fetchall())
con.execute(f"COPY ac TO '{OUT}/author_concept_first_year.parquet' (FORMAT PARQUET)")
con.execute("""CREATE OR REPLACE TABLE csize AS SELECT cid, y, sum(n) OVER (PARTITION BY cid ORDER BY y) AS n FROM
  (SELECT cid, fy AS y, count(*) AS n FROM ac GROUP BY 1, 2)""")
log("concept author-set size (2018):", con.execute("""SELECT quantile_cont(n, [0.5, 0.9, 0.99, 1.0]) FROM
  (SELECT cid, max(n) AS n FROM csize GROUP BY cid)""").fetchall())

con.execute(f"""CREATE OR REPLACE TABLE s AS SELECT wid, yr FROM (SELECT DISTINCT wid, yr FROM read_parquet('{HOME}/measures.parquet'))
  USING SAMPLE {N_SAMPLE} ROWS (reservoir, 7)""")
con.execute("""CREATE OR REPLACE TABLE sp AS SELECT s.wid, s.yr, a.cid AS c1, b.cid AS c2 FROM s JOIN wc a USING (wid)
  JOIN wc b ON a.wid = b.wid AND a.cid < b.cid""")
# size of each concept's author set just before t (largest y < t)
con.execute("""CREATE OR REPLACE TABLE spz AS SELECT sp.*,
  (SELECT max(n) FROM csize z WHERE z.cid = sp.c1 AND z.y < sp.yr) AS n1,
  (SELECT max(n) FROM csize z WHERE z.cid = sp.c2 AND z.y < sp.yr) AS n2 FROM sp""")
log("sample pairs / cost:", con.execute("""SELECT count(*), count(DISTINCT wid), median(least(n1, n2)),
  sum(least(coalesce(n1, 0), coalesce(n2, 0)))::DOUBLE, quantile_cont(least(n1, n2), 0.99) FROM spz""").fetchall())
log("distinct (pair, year):", con.execute("SELECT count(*) , sum(least(coalesce(n1,0), coalesce(n2,0)))::DOUBLE FROM (SELECT DISTINCT c1, c2, yr, n1, n2 FROM spz)").fetchall())

t1 = time.time()
con.execute("""CREATE OR REPLACE TABLE q AS SELECT DISTINCT yr,
  CASE WHEN coalesce(n1,0) <= coalesce(n2,0) THEN c1 ELSE c2 END AS cs, CASE WHEN coalesce(n1,0) <= coalesce(n2,0) THEN c2 ELSE c1 END AS cb FROM spz""")
con.execute("""CREATE OR REPLACE TABLE nij AS SELECT q.yr, q.cs, q.cb, count(*) AS n FROM q
  JOIN ac a ON a.cid = q.cs AND a.fy < q.yr JOIN ac b ON b.au = a.au AND b.cid = q.cb AND b.fy < q.yr GROUP BY 1, 2, 3""")
log(f"exact counts in {time.time() - t1:.0f}s:", con.execute("SELECT count(*), median(n), quantile_cont(n, [0.1, 0.9]) FROM nij").fetchall())
log("done")
