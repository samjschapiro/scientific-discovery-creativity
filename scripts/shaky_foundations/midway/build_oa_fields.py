"""Build per-work measures for all 19 OpenAlex level-0 disciplines, 1993-2019, on Midway3.

Extends build_oa_cs.py (CS 2010-2019) to every discipline Jerry Luo computed persistent homology for, over the years
every measure covers (Lockhart emergence starts 1993; Fang & Evans F/G end 2019). Jerry approved this use (2026-12-17).

Field membership: Jerry's per-discipline corpora, /project/jevans/jerryluo8/openalex_embeddings/
works_for_<field>_with_concepts.parquet (one row per work, root_concept = that level-0 concept). A work can belong to
several fields. Using his corpora means hole labels and sample come from the same population: a work in a field's
corpus that fills no hole is a true non-filler.

Holes (same rules as his export_cs_hole_fillers.py): for field f and year y, ph_info/<f>/homology_papers_<y>.p; keep
H0/H1 classes with finite death whose death simplex resolves to dim+2 distinct concepts; death percentile (weak rank)
among that field-year's holes of the same dimension; a work fills a hole if it is in current_year_papers. Per (work,
field): size_H0 / size_H1 = largest death percentile / 100 among holes it fills (0 if none), as in the CS build.

Other measures as build_oa_cs.py: Fang & Evans F/G, CD5 / references, 5-year and total citations, Lockhart surprise /
prescience, DiscAtoms emergence, new concept pairs (level 2-5; first year over all OpenAlex works up to 2019).

Outputs (HOME = ~/sdc_tmp/oa_fields):
  measures.parquet  one row per work with Fang F, CD5 and Lockhart surprise (work-level measures, no field)
  fields.parquet    one row per (work, field) for those works: wid, field, yr, size_H0, size_H1, n_H0, n_H1
  notable.parquet   top 1% of each field-year by total citations, with titles and types (rk, n = field-year size)
  holes_missing.txt field-years without a homology_papers file
"""
import glob, os, pickle, time
from multiprocessing import Pool

import duckdb
import numpy as np
import pandas as pd
from scipy.stats import rankdata

OA = "/project/jevans/tip/data/openalex"
TIP = "/project/jevans/tip"
JE = "/project/jevans/jerryluo8/openalex_embeddings"
FIELDS = ["art", "biology", "business", "chemistry", "computer_science", "economics", "engineering",
          "environmental_science", "geography", "geology", "history", "materials_science", "mathematics", "medicine",
          "philosophy", "physics", "political_science", "psychology", "sociology"]
Y0, Y1 = 1993, 2019
HOME = os.path.expanduser("~/sdc_tmp/oa_fields")
OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_oa_fields"
os.makedirs(f"{OUT}/tmp", exist_ok=True)
os.makedirs(f"{OUT}/holes", exist_ok=True)
os.makedirs(HOME, exist_ok=True)
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)


def holes_for(task):
    """(field, year) -> per-work largest death percentile and count of holes filled, by dimension."""
    field, y = task
    path = f"{JE}/ph_info/{field}/homology_papers_{y}.p"
    if not os.path.exists(path):
        return field, y, None
    with open(path, "rb") as f:
        hp = pickle.load(f)
    hp = hp[["dimension", "death", "death_concepts", "current_year_papers"]].reset_index(drop=True)
    hp = hp[hp["dimension"].isin([0, 1])]
    n_conc = hp["death_concepts"].apply(lambda c: len(set(c)) if c is not None else 0)
    hp = hp[np.isfinite(hp["death"].astype(float)) & (n_conc == hp["dimension"] + 2)].copy()
    hp["pct"] = np.nan
    for d in (0, 1):
        m = hp["dimension"] == d
        if m.any():
            hp.loc[m, "pct"] = rankdata(hp.loc[m, "death"].to_numpy(float), method="max") / m.sum()
    e = hp[["dimension", "pct", "current_year_papers"]].explode("current_year_papers").dropna()
    if e.empty:
        return field, y, 0
    e["wid"] = e["current_year_papers"].str.extract(r"W(\d+)$", expand=False).astype("int64")
    g = e.groupby(["wid", "dimension"])["pct"].agg(pct_max="max", n_filled="size").reset_index()
    g["field"], g["yr"] = field, y
    g.to_parquet(f"{OUT}/holes/{field}_{y}.parquet", index=False)
    return field, y, len(g)


# 1. Holes, per field-year, in parallel.
with Pool(16) as pool:
    res = pool.map(holes_for, [(f, y) for f in FIELDS for y in range(Y0, Y1 + 1)], chunksize=1)
missing = [f"{f} {y}" for f, y, n in res if n is None]
open(f"{HOME}/holes_missing.txt", "w").write("\n".join(missing) + "\n")
log(f"holes done: {sum(1 for r in res if r[2])} field-years with fillers; missing files: {len(missing)}")
avail = pd.DataFrame([(f, y) for f, y, n in res if n is not None], columns=["field", "yr"])

con = duckdb.connect(f"{OUT}/work.duckdb")
con.execute("SET threads=30"); con.execute("SET memory_limit='1100GB'")
con.execute(f"SET temp_directory='{OUT}/tmp'"); con.execute("SET preserve_insertion_order=false")
W = lambda c: f"CAST(regexp_extract({c}, 'W([0-9]+)$', 1) AS BIGINT)"
C = lambda c: f"CAST(regexp_extract({c}, 'C([0-9]+)$', 1) AS BIGINT)"

# 2. Field membership from Jerry's corpora.
con.execute("CREATE OR REPLACE TABLE fm (wid BIGINT, field VARCHAR, yr INT)")
for f in FIELDS:
    con.execute(f"""INSERT INTO fm SELECT DISTINCT {W('id')}, '{f}', publication_year::INT
      FROM read_parquet('{JE}/works_for_{f}_with_concepts.parquet') WHERE publication_year BETWEEN {Y0} AND {Y1}""")
    log("membership", f, con.execute(f"SELECT count(*) FROM fm WHERE field = '{f}'").fetchone()[0])
con.execute("CREATE OR REPLACE TABLE s AS SELECT wid, min(yr) AS yr FROM fm GROUP BY wid")
log("works in any field:", con.execute("SELECT count(*) FROM s").fetchone()[0])

# 3. Work-level measures (as build_oa_cs.py).
con.execute(f"""CREATE OR REPLACE TABLE m AS
WITH fang AS (SELECT {W('id')} AS wid, f_y5 AS fang_f, g_y5 AS fang_g, citation_count_y5 AS fang_c5 FROM read_parquet('{os.path.expanduser('~/sdc_tmp/oa_cs')}/openalex_efg_y5.parquet')),
disr AS (SELECT {W('id')} AS wid, cd5, ncites5, nrefs FROM read_parquet('{OA}/disruption_scores.parquet/*.parquet')),
cpp AS (SELECT {W('id')} AS wid, "5y_cites" AS cites5, all_cites FROM read_parquet('{OA}/cites_per_paper.parquet/*.parquet')),
lock AS (SELECT {W("'W' || UID")} AS wid, first(oac26s_surprise) AS l_surprise, first(oac26s_prescience) AS l_prescience
         FROM read_parquet('{TIP}/model12_all_oa/scores/merged_oa.parquet/*.parquet') GROUP BY 1)
SELECT s.*, fang.fang_f, fang.fang_g, fang.fang_c5, disr.cd5, disr.ncites5, disr.nrefs, cpp.cites5, cpp.all_cites,
       lock.l_surprise, lock.l_prescience
FROM s LEFT JOIN fang USING (wid) LEFT JOIN disr USING (wid) LEFT JOIN cpp USING (wid) LEFT JOIN lock USING (wid)""")
log("coverage:", con.execute("""SELECT count(*), count(fang_f), count(cd5), count(l_surprise), count(cites5),
  count(*) FILTER (WHERE fang_f IS NOT NULL AND cd5 IS NOT NULL AND l_surprise IS NOT NULL) FROM m""").fetchall())

parts = []
for f in sorted(glob.glob(f"{TIP}/network_model/OA_js/results/DiscAtoms/*/paper_dists.tsv")):
    y = int(f.split("/")[-2])
    if not Y0 <= y <= Y1:
        continue
    con.execute(f"""CREATE OR REPLACE TABLE e{y} AS SELECT wid, max(pct) AS l_emergence FROM (
      SELECT {W('pid')} AS wid, percent_rank() OVER (PARTITION BY subject ORDER BY distance DESC) AS pct
      FROM read_csv('{f}', delim='\t', header=true, columns={{'pid':'VARCHAR','keyword':'VARCHAR','subject':'VARCHAR','distance':'DOUBLE'}}, ignore_errors=true)
      WHERE distance IS NOT NULL) GROUP BY wid""")
    parts.append(f"SELECT * FROM e{y}")
    log("emergence", y, con.execute(f"SELECT count(*) FROM e{y}").fetchone()[0])
con.execute("CREATE OR REPLACE TABLE emer AS SELECT wid, max(l_emergence) AS l_emergence FROM (" + " UNION ALL ".join(parts) + ") GROUP BY wid")

con.execute("CREATE OR REPLACE TABLE elig AS SELECT wid, yr FROM m WHERE fang_f IS NOT NULL AND cd5 IS NOT NULL AND l_surprise IS NOT NULL")
log("eligible works:", con.execute("SELECT count(*) FROM elig").fetchone()[0])
con.execute(f"""CREATE OR REPLACE TABLE wc AS SELECT DISTINCT {W('work_id')} AS wid, {C('concept_id')} AS cid
  FROM read_parquet('{OA}/works_to_concepts_2-5.parquet/*.parquet')""")
con.execute(f"CREATE OR REPLACE TABLE yr AS SELECT {W('work_id')} AS wid, publication_year::INT AS yr FROM read_parquet('{OA}/works_to_years.parquet/*.parquet')")
con.execute("""CREATE OR REPLACE TABLE sp AS SELECT a.wid, a.cid AS c1, b.cid AS c2 FROM wc a JOIN wc b ON a.wid = b.wid AND a.cid < b.cid
  WHERE a.wid IN (SELECT wid FROM elig)""")
con.execute("CREATE OR REPLACE TABLE pairs AS SELECT DISTINCT c1, c2 FROM sp")
log("sample pairs:", con.execute("SELECT (SELECT count(*) FROM sp), (SELECT count(*) FROM pairs)").fetchall())
con.execute(f"CREATE OR REPLACE TABLE wcy AS SELECT wc.*, yr.yr FROM wc JOIN yr USING (wid) WHERE yr.yr <= {Y1}")
con.execute("CREATE OR REPLACE TABLE fy (c1 BIGINT, c2 BIGINT, first_yr INT)")
K = 64
for k in range(K):
    con.execute(f"""INSERT INTO fy SELECT a.cid, b.cid, min(a.yr) FROM wcy a JOIN wcy b ON a.wid = b.wid AND a.cid < b.cid
      SEMI JOIN pairs p ON p.c1 = a.cid AND p.c2 = b.cid WHERE a.wid % {K} = {k} GROUP BY 1, 2""")
    if k % 8 == 0:
        log("first-year chunk", k)
con.execute("CREATE OR REPLACE TABLE fy1 AS SELECT c1, c2, min(first_yr) AS first_yr FROM fy GROUP BY 1, 2")
con.execute("""CREATE OR REPLACE TABLE np AS SELECT sp.wid, count(*) AS n_pairs,
  avg((fy1.first_yr >= e.yr)::INT) AS novel_pair_frac
  FROM sp JOIN elig e USING (wid) JOIN fy1 USING (c1, c2) GROUP BY sp.wid""")
log("novel pairs:", con.execute("SELECT count(*), avg(novel_pair_frac), median(n_pairs) FROM np").fetchall())

con.execute(f"""COPY (SELECT m.*, emer.l_emergence, np.n_pairs, np.novel_pair_frac FROM m
  LEFT JOIN emer USING (wid) LEFT JOIN np USING (wid)
  WHERE m.fang_f IS NOT NULL AND m.cd5 IS NOT NULL AND m.l_surprise IS NOT NULL) TO '{HOME}/measures.parquet' (FORMAT PARQUET)""")
log("measures written")

# 4. Per (work, field) hole sizes for eligible works.
con.execute(f"CREATE OR REPLACE TABLE h AS SELECT * FROM read_parquet('{OUT}/holes/*.parquet')")
con.execute("CREATE OR REPLACE TABLE avail_t AS SELECT * FROM avail")
con.execute(f"""COPY (SELECT fm.wid, fm.field, fm.yr,
    -- NULL (not 0) where Jerry has no homology file for the field-year
    CASE WHEN bool_or(a.yr IS NOT NULL) THEN coalesce(max(h.pct_max) FILTER (WHERE h.dimension = 0), 0) END AS size_H0,
    CASE WHEN bool_or(a.yr IS NOT NULL) THEN coalesce(max(h.pct_max) FILTER (WHERE h.dimension = 1), 0) END AS size_H1,
    CASE WHEN bool_or(a.yr IS NOT NULL) THEN coalesce(sum(h.n_filled) FILTER (WHERE h.dimension = 0), 0) END AS n_H0,
    CASE WHEN bool_or(a.yr IS NOT NULL) THEN coalesce(sum(h.n_filled) FILTER (WHERE h.dimension = 1), 0) END AS n_H1
  FROM fm SEMI JOIN elig USING (wid)
  LEFT JOIN avail_t a ON a.field = fm.field AND a.yr = fm.yr
  LEFT JOIN h ON h.wid = fm.wid AND h.field = fm.field AND h.yr = fm.yr
  GROUP BY 1, 2, 3) TO '{HOME}/fields.parquet' (FORMAT PARQUET)""")
log("fields:", con.execute(f"""SELECT field, count(*), avg((size_H0 > 0)::INT), avg((size_H1 > 0)::INT)
  FROM read_parquet('{HOME}/fields.parquet') GROUP BY 1 ORDER BY 1""").fetchall())

# 5. Notable: top 1% of each field-year by total citations (all works in the field, not only eligible ones).
con.execute("""CREATE OR REPLACE TABLE top AS SELECT fm.wid, fm.field, fm.yr, m.all_cites,
  rank() OVER (PARTITION BY fm.field, fm.yr ORDER BY m.all_cites DESC NULLS LAST) AS rk,
  count(*) OVER (PARTITION BY fm.field, fm.yr) AS n FROM fm JOIN m USING (wid)""")
con.execute(f"""COPY (SELECT t.wid, t.field, t.yr, t.all_cites, t.rk, t.n, w.display_name AS title, w.type
  FROM (SELECT * FROM top WHERE rk <= ceil(0.01 * n)) t
  LEFT JOIN (SELECT {W('id')} AS wid, display_name, type FROM read_parquet('{OA}/works.parquet/*.parquet', union_by_name=true)) w USING (wid))
  TO '{HOME}/notable.parquet' (FORMAT PARQUET)""")
log("done")
