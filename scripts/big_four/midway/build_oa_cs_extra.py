"""Four established science-of-science measures for the OpenAlex CS works, 2010-2019, on Midway3.

Focal works: ~/sdc_tmp/oa_cs/measures.parquet (build_oa_cs.py). Per work f published in year t:

1. Reference age (Mukherjee, Romero, Jones & Uzzi 2017). Ages t - (publication year of each reference), references
   published after t dropped: ref_age_mean, ref_age_median, ref_age_sd, ref_age_cv (sd / mean).
2. Atypical combinations (Uzzi, Mukherjee, Stringer & Jones 2013). Journal (OpenAlex source) of every reference.
   For each citing year, the population is that year's focal works; each work contributes its distinct pairs of
   reference journals. Observed count of works with each journal pair vs a null of n_perm permutations of the
   reference-journal labels among that year's references with the same reference publication year (each work keeps
   how many references it has from each year; which journals they are is shuffled). z = (observed - mean null) /
   sd null, sd floored at 1. Per work: uzzi_z10 (10th percentile of its pairs' z; low = atypical, Uzzi's novelty)
   and uzzi_zmed (median; Uzzi's conventionality); n_jpairs.
3. Rao-Stirling diversity (Stirling 2007; Porter & Rafols 2009). Field of a work = its top-scoring level-1 OpenAlex
   concept. Field distance d_ij = 1 - cosine similarity of fields i and j's citing profiles (shares of their
   citations going to each field), from a 1-in-`EDGE_SAMPLE` sample of all citations made 2010-2019.
   RS = sum_{i,j} p_i p_j d_ij over the shares p of a work's references (rs_refs) and of the papers citing it in
   years t+1..t+5 (rs_citers).
4. Patent citations (Marx & Fuegi, Reliance on Science, pcs_oa_uspto.csv, Zenodo 22967630): distinct USPTO
   patents citing the work with confidence score >= CONF (front page or in text): patent_cites (0 if none).
Output: ~/sdc_tmp/oa_cs/extra_measures.parquet
"""
import os, time
import duckdb

OA = "/project/jevans/tip/data/openalex"
HOME = os.path.expanduser("~/sdc_tmp/oa_cs")
OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_oa_cs_extra"
PCS = f"{OUT}/pcs_oa_uspto.csv"
N_PERM, EDGE_SAMPLE, CONF = 10, 20, 3
os.makedirs(f"{OUT}/tmp", exist_ok=True)
assert os.path.getsize(PCS) > 1e9, "pcs_oa_uspto.csv missing or truncated"
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)

con = duckdb.connect(f"{OUT}/work.duckdb")
con.execute("SET threads=30"); con.execute("SET memory_limit='1100GB'")
con.execute(f"SET temp_directory='{OUT}/tmp'"); con.execute("SET preserve_insertion_order=false")
W = lambda c: f"CAST(regexp_extract({c}, 'W([0-9]+)$', 1) AS BIGINT)"
S = lambda c: f"CAST(regexp_extract({c}, 'S([0-9]+)$', 1) AS BIGINT)"
C = lambda c: f"CAST(regexp_extract({c}, 'C([0-9]+)$', 1) AS BIGINT)"

con.execute(f"CREATE OR REPLACE TABLE foc AS SELECT DISTINCT wid AS f, yr FROM read_parquet('{HOME}/measures.parquet')")
con.execute(f"""CREATE OR REPLACE TABLE rf AS SELECT DISTINCT foc.f, foc.yr, {W('r.id_target')} AS r, r.year_target::INT AS ry
  FROM read_parquet('{OA}/references.parquet/*.parquet') r JOIN foc ON foc.f = {W('r.id_source')}""")
log("focal works / references:", con.execute("SELECT (SELECT count(*) FROM foc), count(*), count(DISTINCT f) FROM rf").fetchall())

# 1. Reference age
con.execute("""CREATE OR REPLACE TABLE age AS SELECT f, count(*) AS n_ref_dated, avg(yr - ry) AS ref_age_mean,
  median(yr - ry) AS ref_age_median, stddev_samp(yr - ry) AS ref_age_sd,
  CASE WHEN avg(yr - ry) > 0 THEN stddev_samp(yr - ry) / avg(yr - ry) END AS ref_age_cv
  FROM rf WHERE ry IS NOT NULL AND ry <= yr GROUP BY f""")
log("reference age:", con.execute("SELECT count(*), median(ref_age_mean), median(ref_age_cv) FROM age").fetchall())

# 2. Uzzi atypicality
con.execute(f"""CREATE OR REPLACE TABLE src AS SELECT {W('id')} AS r, {S('primary_location.source.id')} AS j
  FROM read_parquet('{OA}/works.parquet/*.parquet', union_by_name=true)
  WHERE primary_location.source.id IS NOT NULL AND {W('id')} IN (SELECT DISTINCT r FROM rf)""")
con.execute("""CREATE OR REPLACE TABLE rj AS SELECT rf.f, rf.yr, rf.ry, src.j, row_number() OVER () AS rid
  FROM rf JOIN src USING (r) WHERE rf.ry IS NOT NULL""")
log("references with a journal:", con.execute("SELECT count(*), count(DISTINCT f), count(DISTINCT j) FROM rj").fetchall())
con.execute("CREATE OR REPLACE TABLE zpair (yr INT, j1 BIGINT, j2 BIGINT, z DOUBLE)")
PAIRS = "SELECT DISTINCT a.f, least(a.j, b.j) AS j1, greatest(a.j, b.j) AS j2 FROM {t} a JOIN {t} b ON a.f = b.f AND a.j < b.j"
for y in range(2010, 2020):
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
    con.execute(f"""INSERT INTO zpair SELECT {y}, o.j1, o.j2,
      (o.n - coalesce(s.sm, 0) / {N_PERM}) / greatest(1, sqrt(greatest(coalesce(s.sq, 0) / {N_PERM} - power(coalesce(s.sm, 0) / {N_PERM}, 2), 0)))
      FROM obs o LEFT JOIN (SELECT j1, j2, sum(n)::DOUBLE AS sm, sum(n * n)::DOUBLE AS sq FROM nul GROUP BY 1, 2) s USING (j1, j2)""")
    log("uzzi year", y, con.execute(f"SELECT count(*), median(z) FROM zpair WHERE yr = {y}").fetchall())
con.execute(f"""CREATE OR REPLACE TABLE uzzi AS SELECT p.f, quantile_cont(z.z, 0.1) AS uzzi_z10, median(z.z) AS uzzi_zmed,
  count(*) AS n_jpairs FROM ({PAIRS.format(t='rj')}) p JOIN foc USING (f) JOIN zpair z ON z.yr = foc.yr AND z.j1 = p.j1 AND z.j2 = p.j2
  GROUP BY p.f""")
log("uzzi:", con.execute("SELECT count(*), median(uzzi_z10), median(uzzi_zmed) FROM uzzi").fetchall())

# 3. Rao-Stirling
con.execute(f"""CREATE OR REPLACE TABLE fld AS SELECT {W('work_id')} AS w, arg_max({C('concept_id')}, concept_score) AS fid
  FROM read_parquet('{OA}/works_to_concepts.parquet/*.parquet') WHERE concept_level = 1 GROUP BY 1""")
log("works with a level-1 field:", con.execute("SELECT count(*), count(DISTINCT fid) FROM fld").fetchall())
con.execute(f"""CREATE OR REPLACE TABLE ff AS SELECT a.fid AS fi, b.fid AS fj, count(*)::DOUBLE AS n
  FROM read_parquet('{OA}/references.parquet/*.parquet') e
  JOIN fld a ON a.w = {W('e.id_source')} JOIN fld b ON b.w = {W('e.id_target')}
  WHERE e.year_source BETWEEN 2010 AND 2019 AND hash({W('e.id_source')}) % {EDGE_SAMPLE} = 0 GROUP BY 1, 2""")
con.execute("""CREATE OR REPLACE TABLE dist AS
  WITH nr AS (SELECT fi, sqrt(sum(n * n)) AS nn FROM ff GROUP BY fi),
       dot AS (SELECT a.fi AS i, b.fi AS j, sum(a.n * b.n) AS d FROM ff a JOIN ff b ON a.fj = b.fj GROUP BY 1, 2)
  SELECT i, j, 1 - d / (x.nn * y.nn) AS dij FROM dot JOIN nr x ON x.fi = dot.i JOIN nr y ON y.fi = dot.j""")
log("field distances:", con.execute("SELECT count(*), avg(dij) FROM dist WHERE i <> j").fetchall())


def rao_stirling(pairs_sql: str, name: str) -> None:
    con.execute(f"""CREATE OR REPLACE TABLE {name} AS
      WITH s AS (SELECT p.f, fld.fid, count(*)::DOUBLE AS c FROM ({pairs_sql}) p JOIN fld ON fld.w = p.w GROUP BY 1, 2),
           sh AS (SELECT f, fid, c / sum(c) OVER (PARTITION BY f) AS p FROM s)
      SELECT a.f, sum(CASE WHEN a.fid = b.fid THEN 0 ELSE a.p * b.p * coalesce(dist.dij, 1) END) AS {name}
      FROM sh a JOIN sh b ON a.f = b.f LEFT JOIN dist ON dist.i = a.fid AND dist.j = b.fid GROUP BY a.f""")
    log(name, con.execute(f"SELECT count(*), median({name}) FROM {name}").fetchall())


rao_stirling("SELECT f, r AS w FROM rf", "rs_refs")
rao_stirling(f"""SELECT foc.f, {W('e.id_source')} AS w FROM read_parquet('{OA}/references.parquet/*.parquet') e
  JOIN foc ON foc.f = {W('e.id_target')} WHERE e.year_source BETWEEN foc.yr + 1 AND foc.yr + 5""", "rs_citers")

# 4. Patent citations
con.execute(f"""CREATE OR REPLACE TABLE pat AS SELECT oaid::BIGINT AS f, count(DISTINCT patent) AS patent_cites
  FROM read_csv('{PCS}', header=true, columns={{'reftype':'VARCHAR','confscore':'INT','oaid':'VARCHAR','patent':'VARCHAR','wherefound':'VARCHAR'}})
  WHERE confscore >= {CONF} AND regexp_matches(oaid, '^[0-9]+$') GROUP BY 1""")
log("patent-cited works (all OpenAlex) / focal:", con.execute("SELECT count(*), (SELECT count(*) FROM pat JOIN foc USING (f)) FROM pat").fetchall())

con.execute(f"""COPY (SELECT foc.f AS wid, foc.yr, age.n_ref_dated, age.ref_age_mean, age.ref_age_median, age.ref_age_sd, age.ref_age_cv,
  uzzi.uzzi_z10, uzzi.uzzi_zmed, uzzi.n_jpairs, rs_refs.rs_refs, rs_citers.rs_citers, coalesce(pat.patent_cites, 0) AS patent_cites
  FROM foc LEFT JOIN age USING (f) LEFT JOIN uzzi USING (f) LEFT JOIN rs_refs USING (f) LEFT JOIN rs_citers USING (f)
  LEFT JOIN pat USING (f)) TO '{HOME}/extra_measures.parquet' (FORMAT PARQUET)""")
log("coverage:", con.execute(f"""SELECT count(*), count(ref_age_mean), count(uzzi_z10), count(rs_refs), count(rs_citers),
  avg((patent_cites > 0)::INT) FROM read_parquet('{HOME}/extra_measures.parquet')""").fetchall())
log("done")
