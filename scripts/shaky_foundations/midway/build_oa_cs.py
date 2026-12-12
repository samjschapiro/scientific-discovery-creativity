"""Build per-work measures for OpenAlex computer science, 2010-2019, on Midway3 (Jeff Lockhart's OpenAlex tables).

Sample: works with the level-0 OpenAlex concept "Computer science" (any score), publication year 2010-2019.
Per work: Fang & Evans F/G (uploaded openalex_efg_y5.parquet), standard CD5 / 5-year citers / references
(disruption_scores), 5-year and total citations (cites_per_paper), Lockhart surprise and prescience (merged_oa,
concept model oac26s; constant across a work's subject rows), Lockhart emergence (DiscAtoms paper_dists, reversed
percent rank of distance within year x subject over the full population, max over a work's rows), and new concept
pairs: share of the work's pairs of level 2-5 OpenAlex concepts that no work published before its year contains
(first year of each pair taken over ALL OpenAlex works).
Outputs (OUT): measures.parquet (works with Fang F/G, CD5 and Lockhart surprise), notable.parquet (top 1% of CS works
by total citations within year, with titles and types), log of counts.
"""
import glob, os, time
import duckdb

OA = "/project/jevans/tip/data/openalex"
TIP = "/project/jevans/tip"
HOME = os.path.expanduser("~/sdc_tmp/oa_cs")
OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_oa_cs"
os.makedirs(f"{OUT}/tmp", exist_ok=True)
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)

con = duckdb.connect(f"{OUT}/work.duckdb")
con.execute("SET threads=30"); con.execute("SET memory_limit='1100GB'")
con.execute(f"SET temp_directory='{OUT}/tmp'"); con.execute("SET preserve_insertion_order=false")
W = lambda c: f"CAST(regexp_extract({c}, 'W([0-9]+)$', 1) AS BIGINT)"
C = lambda c: f"CAST(regexp_extract({c}, 'C([0-9]+)$', 1) AS BIGINT)"

con.execute(f"CREATE OR REPLACE TABLE yr AS SELECT {W('work_id')} AS wid, publication_year::INT AS yr FROM read_parquet('{OA}/works_to_years.parquet/*.parquet')")
con.execute(f"""CREATE OR REPLACE TABLE s AS SELECT DISTINCT c.wid, y.yr FROM
  (SELECT {W('work_id')} AS wid FROM read_parquet('{OA}/works_to_concepts.parquet/*.parquet')
   WHERE concept_level = 0 AND concept_name = 'Computer science') c JOIN yr y USING (wid) WHERE y.yr BETWEEN 2010 AND 2019""")
log("CS works 2010-2019:", con.execute("SELECT count(*), count(DISTINCT wid) FROM s").fetchall())

con.execute(f"""CREATE OR REPLACE TABLE m AS
WITH fang AS (SELECT {W('id')} AS wid, f_y5 AS fang_f, g_y5 AS fang_g, citation_count_y5 AS fang_c5 FROM read_parquet('{HOME}/openalex_efg_y5.parquet')),
disr AS (SELECT {W('id')} AS wid, cd5, ncites5, nrefs FROM read_parquet('{OA}/disruption_scores.parquet/*.parquet')),
cpp AS (SELECT {W('id')} AS wid, "5y_cites" AS cites5, all_cites FROM read_parquet('{OA}/cites_per_paper.parquet/*.parquet')),
lock AS (SELECT {W("'W' || UID")} AS wid, first(oac26s_surprise) AS l_surprise, first(oac26s_prescience) AS l_prescience
         FROM read_parquet('{TIP}/model12_all_oa/scores/merged_oa.parquet/*.parquet') GROUP BY 1)
SELECT s.*, fang.fang_f, fang.fang_g, fang.fang_c5, disr.cd5, disr.ncites5, disr.nrefs, cpp.cites5, cpp.all_cites,
       lock.l_surprise, lock.l_prescience
FROM s LEFT JOIN fang USING (wid) LEFT JOIN disr USING (wid) LEFT JOIN cpp USING (wid) LEFT JOIN lock USING (wid)""")
log("coverage:", con.execute("""SELECT count(*), count(fang_f), count(cd5), count(l_surprise), count(cites5),
  count(*) FILTER (WHERE fang_f IS NOT NULL AND cd5 IS NOT NULL AND l_surprise IS NOT NULL) FROM m""").fetchall())

# Emergence, as in Jeff's get_trend_data_oa.ipynb: percent rank of distance (descending) within subject, per year file.
parts = []
for f in sorted(glob.glob(f"{TIP}/network_model/OA_js/results/DiscAtoms/*/paper_dists.tsv")):
    y = int(f.split("/")[-2])
    if not 2010 <= y <= 2019:
        continue
    con.execute(f"""CREATE OR REPLACE TABLE e{y} AS SELECT wid, max(pct) AS l_emergence FROM (
      SELECT {W('pid')} AS wid, percent_rank() OVER (PARTITION BY subject ORDER BY distance DESC) AS pct
      FROM read_csv('{f}', delim='\t', header=true, columns={{'pid':'VARCHAR','keyword':'VARCHAR','subject':'VARCHAR','distance':'DOUBLE'}}, ignore_errors=true)
      WHERE distance IS NOT NULL) GROUP BY wid""")
    parts.append(f"SELECT * FROM e{y}")
    log("emergence", y, con.execute(f"SELECT count(*) FROM e{y}").fetchall())
con.execute("CREATE OR REPLACE TABLE emer AS SELECT wid, max(l_emergence) AS l_emergence FROM (" + " UNION ALL ".join(parts) + ") GROUP BY wid")

# New concept pairs on level 2-5 concepts, for eligible works.
con.execute("CREATE OR REPLACE TABLE elig AS SELECT wid, yr FROM m WHERE fang_f IS NOT NULL AND cd5 IS NOT NULL AND l_surprise IS NOT NULL")
log("schema concepts 2-5:", con.execute(f"DESCRIBE SELECT * FROM read_parquet('{OA}/works_to_concepts_2-5.parquet/*.parquet')").fetchall())
con.execute(f"""CREATE OR REPLACE TABLE wc AS SELECT DISTINCT {W('work_id')} AS wid, {C('concept_id')} AS cid
  FROM read_parquet('{OA}/works_to_concepts_2-5.parquet/*.parquet')""")
log("work-concept rows:", con.execute("SELECT count(*), count(DISTINCT wid) FROM wc").fetchall())
con.execute("""CREATE OR REPLACE TABLE sp AS SELECT a.wid, a.cid AS c1, b.cid AS c2 FROM wc a JOIN wc b ON a.wid = b.wid AND a.cid < b.cid
  WHERE a.wid IN (SELECT wid FROM elig)""")
con.execute("CREATE OR REPLACE TABLE pairs AS SELECT DISTINCT c1, c2 FROM sp")
log("sample pairs:", con.execute("SELECT (SELECT count(*) FROM sp), (SELECT count(*) FROM pairs)").fetchall())
con.execute("CREATE OR REPLACE TABLE wcy AS SELECT wc.*, yr.yr FROM wc JOIN yr USING (wid) WHERE yr.yr <= 2019")
con.execute("CREATE OR REPLACE TABLE fy (c1 BIGINT, c2 BIGINT, first_yr INT)")
K = 32
for k in range(K):
    con.execute(f"""INSERT INTO fy SELECT a.cid, b.cid, min(a.yr) FROM wcy a JOIN wcy b ON a.wid = b.wid AND a.cid < b.cid
      SEMI JOIN pairs p ON p.c1 = a.cid AND p.c2 = b.cid WHERE a.wid % {K} = {k} GROUP BY 1, 2""")
    log("first-year chunk", k)
con.execute("CREATE OR REPLACE TABLE fy1 AS SELECT c1, c2, min(first_yr) AS first_yr FROM fy GROUP BY 1, 2")
con.execute("""CREATE OR REPLACE TABLE np AS SELECT sp.wid, count(*) AS n_pairs,
  avg((fy1.first_yr >= e.yr)::INT) AS novel_pair_frac
  FROM sp JOIN elig e USING (wid) JOIN fy1 USING (c1, c2) GROUP BY sp.wid""")
log("novel pairs:", con.execute("SELECT count(*), avg(novel_pair_frac), median(n_pairs) FROM np").fetchall())

con.execute(f"""COPY (SELECT m.*, emer.l_emergence, np.n_pairs, np.novel_pair_frac FROM m
  LEFT JOIN emer USING (wid) LEFT JOIN np USING (wid)
  WHERE m.fang_f IS NOT NULL AND m.cd5 IS NOT NULL AND m.l_surprise IS NOT NULL) TO '{HOME}/measures.parquet' (FORMAT PARQUET)""")
con.execute(f"""CREATE OR REPLACE TABLE top AS SELECT wid, yr, all_cites,
  rank() OVER (PARTITION BY yr ORDER BY all_cites DESC NULLS LAST) AS rk, count(*) OVER (PARTITION BY yr) AS n FROM m""")
con.execute(f"""COPY (SELECT t.wid, t.yr, t.all_cites, t.rk, t.n, w.display_name AS title, w.type
  FROM (SELECT * FROM top WHERE rk <= ceil(0.01 * n)) t
  LEFT JOIN (SELECT {W('id')} AS wid, display_name, type FROM read_parquet('{OA}/works.parquet/*.parquet', union_by_name=true)) w USING (wid))
  TO '{HOME}/notable.parquet' (FORMAT PARQUET)""")
log("done")
