"""Citation-time measures for the OpenAlex CS works, 2010-2019, on Midway3 (cites_per_year table).

For every eligible work (~/sdc_tmp/oa_cs/measures.parquet, from build_oa_cs.py), citations per year from the
publication year t (age a = 0) to the last complete citing year L of the snapshot:
  half_life  age at which the work has received half of its citations to L, interpolated within the year
             (crossing in year a at fraction q gives a + q). Durability: higher = cited later in its life.
  sb_B       sleeping-beauty coefficient (Ke, Ferrara, Radicchi & Flammini 2015): with t_m the age of peak annual
             citations (earliest if tied) and c_t citations at age t,
             B = sum_{t=0..t_m} ((c_tm - c_0) / t_m * t + c_0 - c_t) / max(1, c_t);  B = 0 if t_m = 0.
  t_peak, total_L, L
L: the latest citing year whose total across all OpenAlex works is at least 80% of the year before (the final
snapshot year is partial); logged. Measures depend on the window t..L, so downstream they enter as percentile
ranks within publication year.
Output: ~/sdc_tmp/oa_cs/temporal_measures.parquet
"""
import os, time
import duckdb

OA = "/project/jevans/tip/data/openalex"
HOME = os.path.expanduser("~/sdc_tmp/oa_cs")
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)

con = duckdb.connect()
con.execute("SET threads=16"); con.execute("SET memory_limit='200GB'")
W = lambda c: f"CAST(regexp_extract({c}, 'W([0-9]+)$', 1) AS BIGINT)"

con.execute(f"CREATE TABLE foc AS SELECT DISTINCT wid AS f, yr FROM read_parquet('{HOME}/measures.parquet')")
con.execute(f"CREATE TABLE cpy AS SELECT {W('id')} AS f, year_cited::INT AS y, times_cited::BIGINT AS c FROM read_parquet('{OA}/cites_per_year.parquet/*.parquet')")
tot = con.execute("SELECT y, sum(c) FROM cpy WHERE y BETWEEN 2005 AND 2030 GROUP BY y ORDER BY y").fetchall()
log("citations per citing year:", tot)
L = max(y for (y, s), (_, prev) in zip(tot[1:], tot[:-1]) if s >= 0.8 * prev)
log("last complete citing year L =", L)

con.execute(f"""CREATE TABLE cy AS SELECT foc.f, foc.yr, cpy.y - foc.yr AS a, cpy.c FROM foc JOIN cpy USING (f)
  WHERE cpy.y BETWEEN foc.yr AND {L}""")
con.execute(f"""CREATE TABLE dense AS SELECT foc.f, foc.yr, r.a, coalesce(cy.c, 0) AS c
  FROM foc CROSS JOIN range(0, 40) r(a) LEFT JOIN cy ON cy.f = foc.f AND cy.a = r.a WHERE r.a <= {L} - foc.yr""")
log("work-years:", con.execute("SELECT count(*), count(DISTINCT f) FROM dense").fetchall())

con.execute("""CREATE TABLE per AS SELECT f, sum(c) AS total_L, max(c) AS cmax, max(c) FILTER (WHERE a = 0) AS c0
  FROM dense GROUP BY f""")
con.execute("CREATE TABLE pk AS SELECT d.f, min(d.a) AS t_peak FROM dense d JOIN per USING (f) WHERE d.c = per.cmax GROUP BY d.f")
con.execute(f"""COPY (
  WITH cum AS (SELECT d.*, sum(d.c) OVER (PARTITION BY d.f ORDER BY d.a) AS cum FROM dense d),
  hl AS (SELECT cum.f, min(cum.a + (per.total_L / 2.0 - (cum.cum - cum.c)) / cum.c) AS half_life
         FROM cum JOIN per USING (f) WHERE per.total_L > 0 AND cum.c > 0 AND cum.cum >= per.total_L / 2.0 GROUP BY cum.f),
  sb AS (SELECT d.f, sum(((per.cmax - per.c0)::DOUBLE / pk.t_peak * d.a + per.c0 - d.c) / greatest(1, d.c)) AS sb_B
         FROM dense d JOIN per USING (f) JOIN pk USING (f) WHERE pk.t_peak > 0 AND d.a <= pk.t_peak GROUP BY d.f)
  SELECT foc.f AS wid, foc.yr, per.total_L, pk.t_peak, hl.half_life,
         CASE WHEN pk.t_peak = 0 THEN 0.0 ELSE sb.sb_B END AS sb_B, {L} AS L
  FROM foc LEFT JOIN per USING (f) LEFT JOIN pk USING (f) LEFT JOIN hl USING (f) LEFT JOIN sb USING (f)
) TO '{HOME}/temporal_measures.parquet' (FORMAT PARQUET)""")
log("summary:", con.execute(f"""SELECT count(*), count(half_life), median(half_life), median(sb_B), quantile_cont(sb_B, 0.99),
  avg((t_peak = 0)::INT) FROM read_parquet('{HOME}/temporal_measures.parquet')""").fetchall())
log("done")
