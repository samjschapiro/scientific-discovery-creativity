"""Established measures added to the 19-field OpenAlex works, 1993-2019, on Midway3 (works in ~/sdc_tmp/oa_fields/measures.parquet).

1. Team size (Wu, Wang & Evans 2019): authors_count from the OpenAlex works table.
2. Context surprise (Shi & Evans 2023): Lockhart's model12_all_oa hypergraph-embedding surprise of a work's combination
   of cited journals: oaj_surprise (all journals) and oajs_surprise (journals within subject). The content surprise we
   already use is the same model on OpenAlex concepts (oac26s).
3. Atypical combinations (Uzzi, Mukherjee, Stringer & Jones 2013): Hongbo Fang's all-OpenAlex journal-pair z-scores,
   cohort of works published after 1990 (/project/jevans/hongbo_share/atypicality/atypicality_all_after_1990.csv):
   uzzi_z10 = Z_10th (low = atypical, Uzzi's novelty), uzzi_zmed = Z_median (conventionality).
4. Sleeping-beauty coefficient (Ke, Ferrara, Radicchi & Flammini 2015) and citation half-life, exactly as
   build_oa_cs_temporal.py, from cites_per_year; L = last complete citing year.
Output: ~/sdc_tmp/oa_fields/extra_measures.parquet (wid, yr, authors_count, context_surprise, context_surprise_s,
uzzi_z10, uzzi_zmed, uzzi_n_pairs, sb_B, half_life, t_peak, total_L, L)
"""
import os, time
import duckdb

OA = "/project/jevans/tip/data/openalex"
HOME = os.path.expanduser("~/sdc_tmp/oa_fields")
OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_oa_fields_extra"
UZZI = "/project/jevans/hongbo_share/atypicality/atypicality_all_after_1990.csv"
MERGED = "/project/jevans/tip/model12_all_oa/scores/merged_oa.parquet/*.parquet"
os.makedirs(f"{OUT}/tmp", exist_ok=True)
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)

con = duckdb.connect(f"{OUT}/work.duckdb")
con.execute("SET threads=32"); con.execute("SET memory_limit='600GB'")
con.execute(f"SET temp_directory='{OUT}/tmp'"); con.execute("SET preserve_insertion_order=false")
W = lambda c: f"CAST(regexp_extract({c}, 'W([0-9]+)$', 1) AS BIGINT)"

con.execute(f"CREATE OR REPLACE TABLE foc AS SELECT DISTINCT wid AS f, yr FROM read_parquet('{HOME}/measures.parquet')")
log("focal works:", con.execute("SELECT count(*), min(yr), max(yr) FROM foc").fetchall())

con.execute(f"""CREATE OR REPLACE TABLE team AS SELECT foc.f, a.authors_count FROM foc JOIN
  (SELECT {W('id')} AS f, authors_count FROM read_parquet('{OA}/works.parquet/*.parquet')) a USING (f)""")
con.execute(f"""CREATE OR REPLACE TABLE ctx AS SELECT foc.f, first(m.oaj_surprise) AS context_surprise,
  first(m.oajs_surprise) AS context_surprise_s FROM foc JOIN
  (SELECT {W('UID')} AS f, oaj_surprise, oajs_surprise FROM read_parquet('{MERGED}')
   WHERE oaj_surprise IS NOT NULL OR oajs_surprise IS NOT NULL) m USING (f) GROUP BY foc.f""")
con.execute(f"""CREATE OR REPLACE TABLE uzzi AS SELECT foc.f, u.Z_10th AS uzzi_z10, u.Z_median AS uzzi_zmed,
  u.atypicality_valid_weight AS uzzi_n_pairs FROM foc JOIN
  (SELECT {W('pid')} AS f, Z_10th, Z_median, atypicality_valid_weight FROM read_csv('{UZZI}', header=true)) u USING (f)""")
log("team/context/uzzi:", con.execute("SELECT (SELECT count(*) FROM team), (SELECT count(*) FROM ctx), (SELECT count(*) FROM uzzi)").fetchall())

# sleeping beauty / half-life (as build_oa_cs_temporal.py)
con.execute(f"CREATE OR REPLACE TABLE cpy AS SELECT {W('id')} AS f, year_cited::INT AS y, times_cited::BIGINT AS c FROM read_parquet('{OA}/cites_per_year.parquet/*.parquet')")
tot = con.execute("SELECT y, sum(c) FROM cpy WHERE y BETWEEN 1990 AND 2030 GROUP BY y ORDER BY y").fetchall()
log("citations per citing year:", tot)
L = max(y for (y, s), (_, prev) in zip(tot[1:], tot[:-1]) if s >= 0.8 * prev)
log("last complete citing year L =", L)
con.execute(f"""CREATE OR REPLACE TABLE cy AS SELECT foc.f, foc.yr, cpy.y - foc.yr AS a, cpy.c FROM foc JOIN cpy USING (f)
  WHERE cpy.y BETWEEN foc.yr AND {L}""")
con.execute("DROP TABLE cpy")
con.execute(f"""CREATE OR REPLACE TABLE dense AS SELECT foc.f, foc.yr, r.a, coalesce(cy.c, 0) AS c
  FROM foc CROSS JOIN range(0, 40) r(a) LEFT JOIN cy ON cy.f = foc.f AND cy.a = r.a WHERE r.a <= {L} - foc.yr""")
log("work-years:", con.execute("SELECT count(*) FROM dense").fetchall())
con.execute("""CREATE OR REPLACE TABLE per AS SELECT f, sum(c) AS total_L, max(c) AS cmax, max(c) FILTER (WHERE a = 0) AS c0
  FROM dense GROUP BY f""")
con.execute("CREATE OR REPLACE TABLE pk AS SELECT d.f, min(d.a) AS t_peak FROM dense d JOIN per USING (f) WHERE d.c = per.cmax GROUP BY d.f")
con.execute("""CREATE OR REPLACE TABLE hl AS WITH cum AS (SELECT d.*, sum(d.c) OVER (PARTITION BY d.f ORDER BY d.a) AS cum FROM dense d)
  SELECT cum.f, min(cum.a + (per.total_L / 2.0 - (cum.cum - cum.c)) / cum.c) AS half_life
  FROM cum JOIN per USING (f) WHERE per.total_L > 0 AND cum.c > 0 AND cum.cum >= per.total_L / 2.0 GROUP BY cum.f""")
con.execute("""CREATE OR REPLACE TABLE sb AS SELECT d.f, sum(((per.cmax - per.c0)::DOUBLE / pk.t_peak * d.a + per.c0 - d.c) / greatest(1, d.c)) AS sb_B
  FROM dense d JOIN per USING (f) JOIN pk USING (f) WHERE pk.t_peak > 0 AND d.a <= pk.t_peak GROUP BY d.f""")

con.execute(f"""COPY (SELECT foc.f AS wid, foc.yr, team.authors_count, ctx.context_surprise, ctx.context_surprise_s,
  uzzi.uzzi_z10, uzzi.uzzi_zmed, uzzi.uzzi_n_pairs,
  CASE WHEN pk.t_peak = 0 THEN 0.0 ELSE sb.sb_B END AS sb_B, hl.half_life, pk.t_peak, per.total_L, {L} AS L
  FROM foc LEFT JOIN team USING (f) LEFT JOIN ctx USING (f) LEFT JOIN uzzi USING (f)
  LEFT JOIN per USING (f) LEFT JOIN pk USING (f) LEFT JOIN hl USING (f) LEFT JOIN sb USING (f)
) TO '{HOME}/extra_measures.parquet' (FORMAT PARQUET)""")
log("coverage:", con.execute(f"""SELECT count(*), count(authors_count), count(context_surprise), count(uzzi_z10), count(sb_B),
  median(authors_count), median(uzzi_z10), median(sb_B), quantile_cont(sb_B, 0.99)
  FROM read_parquet('{HOME}/extra_measures.parquet')""").fetchall())
log("done")
