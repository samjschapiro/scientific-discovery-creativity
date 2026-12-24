"""Disruption-index variants for the OpenAlex CS works, 2010-2019, on Midway3 (Jeff Lockhart's references table).

For every eligible work f (the works in ~/sdc_tmp/oa_cs/measures.parquet, built by build_oa_cs.py) with references
R(f), over papers published in the five-year window after f:
  n_cit  papers citing f
  n_j    papers citing f and at least one reference of f          n_i = n_cit - n_j
  n_k    papers citing at least one reference of f but not f
  n_j5   papers citing f and at least 5 references of f           n_i5 = n_cit - n_j5
  n_k5   papers citing at least 5 references of f but not f
Indices:
  cd5_re   = (n_i - n_j) / (n_i + n_j + n_k)        standard CD5 (Funk & Owen-Smith 2017; Wu, Wang & Evans 2019),
                                                    recomputed to check against Jeff's disruption_scores.cd5
  di_nok5  = (n_i - n_j) / (n_i + n_j)              DI^nok (Bornmann, Devarakonda, Tekles & Chacko 2020;
                                                    Leydesdorff, Tekles & Bornmann 2021): drops n_k
  di5      = (n_i5 - n_j5) / (n_i5 + n_j5 + n_k5)   DI_l with l = 5 (Bornmann et al. 2020): a citing paper counts as
                                                    consolidating only if it cites >= 5 of f's references
  di5_nok  = (n_i5 - n_j5) / (n_i5 + n_j5)          both changes
Window: the job first recomputes CD5 on a 20k-work sample under two window definitions (citing year in
[t, t+5] and [t+1, t+5]) and keeps the one that reproduces disruption_scores.cd5; the agreement is logged.
Output: ~/sdc_tmp/oa_cs/disruption_variants.parquet (wid + counts + indices + cd5 from disruption_scores).
"""
import os, time
import duckdb

OA = "/project/jevans/tip/data/openalex"
HOME = os.path.expanduser("~/sdc_tmp/oa_cs")
OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_oa_cs_disr"
os.makedirs(f"{OUT}/tmp", exist_ok=True)
K = int(os.environ.get("SDC_CHUNKS", "48"))
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)

con = duckdb.connect(f"{OUT}/work.duckdb")
con.execute("SET threads=30"); con.execute("SET memory_limit='1100GB'")
con.execute(f"SET temp_directory='{OUT}/tmp'"); con.execute("SET preserve_insertion_order=false")
W = lambda c: f"CAST(regexp_extract({c}, 'W([0-9]+)$', 1) AS BIGINT)"

con.execute(f"CREATE OR REPLACE TABLE foc AS SELECT DISTINCT wid AS f, yr FROM read_parquet('{HOME}/measures.parquet')")
log("focal works:", con.execute("SELECT count(*), min(yr), max(yr) FROM foc").fetchall())
con.execute(f"""CREATE OR REPLACE TABLE e AS SELECT DISTINCT {W('id_source')} AS src, {W('id_target')} AS tgt,
  year_source::INT AS ysrc FROM read_parquet('{OA}/references.parquet/*.parquet')
  WHERE year_source BETWEEN 2010 AND 2025""")
log("edges with citing year 2010-2025:", con.execute("SELECT count(*) FROM e").fetchall())
con.execute(f"""CREATE OR REPLACE TABLE rf AS SELECT DISTINCT foc.f, foc.yr, {W('r.id_target')} AS r
  FROM read_parquet('{OA}/references.parquet/*.parquet') r JOIN foc ON foc.f = {W('r.id_source')}""")
log("focal references:", con.execute("SELECT count(*), count(DISTINCT f) FROM rf").fetchall())
con.execute("CREATE OR REPLACE TABLE er AS SELECT e.* FROM e SEMI JOIN (SELECT DISTINCT r FROM rf) x ON e.tgt = x.r")
con.execute("CREATE OR REPLACE TABLE ef AS SELECT e.* FROM e SEMI JOIN foc ON e.tgt = foc.f")
log("edges into references / into focal:", con.execute("SELECT (SELECT count(*) FROM er), (SELECT count(*) FROM ef)").fetchall())
con.execute(f"""CREATE OR REPLACE TABLE jeff AS SELECT {W('id')} AS f, cd5 AS cd5_jeff, nrefs AS nrefs_jeff, ncites5 AS ncites5_jeff
  FROM read_parquet('{OA}/disruption_scores.parquet/*.parquet') SEMI JOIN foc ON foc.f = {W('id')}""")


def counts(a: int, where: str, table: str) -> None:
    """Per-focal counts for citing years [t + a, t + 5], restricted to focal works matching `where`."""
    con.execute(f"""CREATE OR REPLACE TEMP TABLE cf AS SELECT foc.f, ef.src AS c FROM foc JOIN ef ON ef.tgt = foc.f
      AND ef.ysrc BETWEEN foc.yr + {a} AND foc.yr + 5 AND ef.src <> foc.f WHERE {where}""")
    con.execute(f"""INSERT INTO {table}
      WITH a AS (SELECT rf.f, er.src AS c, count(*) AS shared FROM rf JOIN er ON er.tgt = rf.r
                 AND er.ysrc BETWEEN rf.yr + {a} AND rf.yr + 5 AND er.src <> rf.f
                 WHERE {where.replace('foc.', 'rf.')} GROUP BY 1, 2),
      j AS (SELECT a.f, a.shared, cf.c IS NOT NULL AS cites FROM a LEFT JOIN cf ON cf.f = a.f AND cf.c = a.c),
      agg AS (SELECT f, count(*) FILTER (WHERE cites) AS n_j, count(*) FILTER (WHERE NOT cites) AS n_k,
                     count(*) FILTER (WHERE cites AND shared >= 5) AS n_j5,
                     count(*) FILTER (WHERE NOT cites AND shared >= 5) AS n_k5 FROM j GROUP BY f),
      nc AS (SELECT f, count(*) AS n_cit FROM cf GROUP BY f)
      SELECT foc.f, coalesce(nc.n_cit, 0), coalesce(agg.n_j, 0), coalesce(agg.n_k, 0), coalesce(agg.n_j5, 0),
             coalesce(agg.n_k5, 0)
      FROM foc LEFT JOIN nc USING (f) LEFT JOIN agg USING (f) WHERE {where}""")


DDL = "(f BIGINT, n_cit BIGINT, n_j BIGINT, n_k BIGINT, n_j5 BIGINT, n_k5 BIGINT)"
CD = "CASE WHEN n_cit + n_k > 0 THEN ((n_cit - n_j) - n_j)::DOUBLE / (n_cit + n_k) END"

# Window check on a sample.
best, best_share = None, -1.0
for a in (0, 1):
    con.execute(f"CREATE OR REPLACE TABLE chk{a} {DDL}")
    counts(a, "hash(foc.f) % 163 = 0", f"chk{a}")
    r = con.execute(f"""SELECT count(*), avg((abs(({CD}) - cd5_jeff) < 1e-4)::INT), corr(({CD}), cd5_jeff),
      avg((n_cit = ncites5_jeff)::INT) FROM chk{a} JOIN jeff USING (f) WHERE cd5_jeff IS NOT NULL""").fetchone()
    log(f"window [t+{a}, t+5]: n={r[0]}, share |CD - jeff| < 1e-4 = {r[1]:.4f}, corr = {r[2]:.4f}, n_cit == ncites5 share = {r[3]:.4f}")
    if r[1] > best_share:
        best, best_share = a, r[1]
log(f"using window [t+{best}, t+5]")

con.execute(f"CREATE OR REPLACE TABLE cnt {DDL}")
for k in range(K):
    counts(best, f"foc.f % {K} = {k}", "cnt")
    log("chunk", k, con.execute("SELECT count(*) FROM cnt").fetchone()[0])

con.execute(f"""COPY (SELECT f AS wid, n_cit, n_cit - n_j AS n_i, n_j, n_k, n_cit - n_j5 AS n_i5, n_j5, n_k5,
  {CD} AS cd5_re,
  CASE WHEN n_cit > 0 THEN ((n_cit - n_j) - n_j)::DOUBLE / n_cit END AS di_nok5,
  CASE WHEN n_cit + n_k5 > 0 THEN ((n_cit - n_j5) - n_j5)::DOUBLE / (n_cit + n_k5) END AS di5,
  CASE WHEN n_cit > 0 THEN ((n_cit - n_j5) - n_j5)::DOUBLE / n_cit END AS di5_nok,
  cd5_jeff, nrefs_jeff, {best} AS window_start_offset
  FROM cnt LEFT JOIN jeff USING (f)) TO '{HOME}/disruption_variants.parquet' (FORMAT PARQUET)""")
log("check, full sample:", con.execute(f"""SELECT count(*), avg((abs(({CD}) - cd5_jeff) < 1e-4)::INT), corr(({CD}), cd5_jeff)
  FROM cnt JOIN jeff USING (f) WHERE cd5_jeff IS NOT NULL""").fetchall())
log("done")
