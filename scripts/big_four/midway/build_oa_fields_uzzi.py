"""Atypical combinations (Uzzi, Mukherjee, Stringer & Jones 2013) for the 19-field OpenAlex works, 1993-2019, on Midway3.

Same method as build_oa_cs_extra.py (section 2), with each citing year's population = all focal works of that year
across the 19 fields (~/sdc_tmp/oa_fields/measures.parquet) instead of CS only. Journal = OpenAlex primary source of
each reference. Observed count of works citing each journal pair vs N_PERM permutations of reference-journal labels
among that year's references with the same reference publication year; z = (observed - mean null) / max(1, sd null).
Per work: uzzi_z10 (10th percentile of its pairs' z; low = atypical) and uzzi_zmed (median; conventionality), n_jpairs.
Hongbo Fang's all-OpenAlex atypicality file was checked first and not used: on CS works it correlates only .29 (z10)
and .40 (median) with this method (its z uses a different null).
Resumable: per-year z tables persist in the scratch database; finished years are skipped.
Output: ~/sdc_tmp/oa_fields/uzzi.parquet
"""
import os, time
import duckdb

OA = "/project/jevans/tip/data/openalex"
HOME = os.path.expanduser("~/sdc_tmp/oa_fields")
OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_oa_fields_uzzi"
N_PERM = 10
os.makedirs(f"{OUT}/tmp", exist_ok=True)
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)

con = duckdb.connect(f"{OUT}/work.duckdb")
con.execute("SET threads=32"); con.execute("SET memory_limit='1150GB'")
con.execute(f"SET temp_directory='{OUT}/tmp'"); con.execute("SET preserve_insertion_order=false")
W = lambda c: f"CAST(regexp_extract({c}, 'W([0-9]+)$', 1) AS BIGINT)"
S = lambda c: f"CAST(regexp_extract({c}, 'S([0-9]+)$', 1) AS BIGINT)"
have = {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}

if "rj" not in have:
    con.execute(f"CREATE OR REPLACE TABLE foc AS SELECT DISTINCT wid AS f, yr FROM read_parquet('{HOME}/measures.parquet')")
    con.execute(f"""CREATE OR REPLACE TABLE rf AS SELECT DISTINCT foc.f, foc.yr, {W('r.id_target')} AS r, r.year_target::INT AS ry
      FROM read_parquet('{OA}/references.parquet/*.parquet') r JOIN foc ON foc.f = {W('r.id_source')}""")
    log("focal works / references:", con.execute("SELECT (SELECT count(*) FROM foc), count(*), count(DISTINCT f) FROM rf").fetchall())
    con.execute(f"""CREATE OR REPLACE TABLE src AS SELECT {W('id')} AS r, {S('primary_location.source.id')} AS j
      FROM read_parquet('{OA}/works.parquet/*.parquet', union_by_name=true)
      WHERE primary_location.source.id IS NOT NULL AND {W('id')} IN (SELECT DISTINCT r FROM rf)""")
    con.execute("""CREATE OR REPLACE TABLE rj AS SELECT rf.f, rf.yr, rf.ry, src.j, row_number() OVER () AS rid
      FROM rf JOIN src USING (r) WHERE rf.ry IS NOT NULL""")
    con.execute("DROP TABLE rf"); con.execute("DROP TABLE src")
    con.execute("CREATE TABLE zpair (yr INT, j1 BIGINT, j2 BIGINT, z DOUBLE)")
    log("references with a journal:", con.execute("SELECT count(*), count(DISTINCT f), count(DISTINCT j) FROM rj").fetchall())

done = {r[0] for r in con.execute("SELECT DISTINCT yr FROM zpair").fetchall()}
PAIRS = "SELECT DISTINCT a.f, least(a.j, b.j) AS j1, greatest(a.j, b.j) AS j2 FROM {t} a JOIN {t} b ON a.f = b.f AND a.j < b.j"
for y in range(1993, 2020):
    if y in done:
        continue
    con.execute(f"CREATE OR REPLACE TEMP TABLE ry_y AS SELECT f, ry, j, rid FROM rj WHERE yr = {y}")
    con.execute(f"CREATE OR REPLACE TEMP TABLE obs AS SELECT j1, j2, count(*) AS n FROM ({PAIRS.format(t='ry_y')}) GROUP BY 1, 2")
    con.execute("CREATE OR REPLACE TEMP TABLE nul (j1 BIGINT, j2 BIGINT, n BIGINT)")
    for p in range(N_PERM):
        con.execute(f"SELECT setseed({(y * 100 + p) / 1e6})")
        con.execute("""CREATE OR REPLACE TEMP TABLE perm AS
          WITH a AS (SELECT f, ry, row_number() OVER (PARTITION BY ry ORDER BY rid) AS k FROM ry_y),
               b AS (SELECT j, ry, row_number() OVER (PARTITION BY ry ORDER BY u) AS k FROM (SELECT j, ry, random() AS u FROM ry_y))
          SELECT a.f, b.j FROM a JOIN b USING (ry, k)""")
        con.execute(f"INSERT INTO nul SELECT j1, j2, count(*) FROM ({PAIRS.format(t='perm')}) GROUP BY 1, 2")
    con.execute("BEGIN")
    con.execute(f"""INSERT INTO zpair SELECT {y}, o.j1, o.j2,
      (o.n - coalesce(s.sm, 0) / {N_PERM}) / greatest(1, sqrt(greatest(coalesce(s.sq, 0) / {N_PERM} - power(coalesce(s.sm, 0) / {N_PERM}, 2), 0)))
      FROM obs o LEFT JOIN (SELECT j1, j2, sum(n)::DOUBLE AS sm, sum(n * n)::DOUBLE AS sq FROM nul GROUP BY 1, 2) s USING (j1, j2)""")
    con.execute("COMMIT")
    log("uzzi year", y, con.execute(f"SELECT count(*), median(z) FROM zpair WHERE yr = {y}").fetchall())

con.execute(f"""COPY (SELECT p.f AS wid, quantile_cont(z.z, 0.1) AS uzzi_z10, median(z.z) AS uzzi_zmed, count(*) AS n_jpairs
  FROM ({PAIRS.format(t='rj')}) p JOIN (SELECT DISTINCT f, yr FROM rj) foc USING (f)
  JOIN zpair z ON z.yr = foc.yr AND z.j1 = p.j1 AND z.j2 = p.j2 GROUP BY p.f) TO '{HOME}/uzzi.parquet' (FORMAT PARQUET)""")
log("uzzi:", con.execute(f"SELECT count(*), median(uzzi_z10), median(uzzi_zmed) FROM read_parquet('{HOME}/uzzi.parquet')").fetchall())
log("done")
