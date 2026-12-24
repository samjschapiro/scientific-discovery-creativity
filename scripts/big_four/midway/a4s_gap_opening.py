"""Gap opening (Kedrick et al. 2025, arXiv:2509.21899) for Agents4Science 2025 papers and the 2025 human CS papers,
with a check against Kedrick's own labels for 2019 CS papers, on Midway3.

Kedrick et al. build one cumulative co-occurrence network of level-3 concepts per level-0 field (here Computer
science), add edges by the year of their first co-occurrence, and call a paper a gap opener if it makes the first
link between two concepts that creates a 1-cycle in the clique complex. A new edge (u, v) creates such a cycle iff u
and v are already connected and the edge lies in no triangle, i.e. u and v have no common neighbour. Their code is not
released, so two readings are computed:
  A  common neighbours counted in the network after the paper's year is added (all same-year papers, own paper
     included), as when every edge with the same date enters the filtration together;
  B  common neighbours counted in the network before the paper's year.
Connectivity is checked in the same network as the common neighbours (for A, also both ends need another edge).

History: TIP OpenAlex works_to_concepts (to 2022) plus the June 2026 snapshot (2023-2025), CS works only (level-0
concept Computer science, no score floor), their level-3 concepts (no score floor).
Validation: 2019 CS papers in Kedrick's figure2_real.csv (MAG paper id = OpenAlex W id), A4S/kedrick_cs_2019.csv.
Focal: a4s_tags.parquet, human2025_tags.parquet (level-3 concepts from tag_concepts.py), concept_names.parquet.
Output: A4S/gap_opening.parquet  id, group, n_l3, n_new, gap_a, gap_b
        A4S/gap_opening_validation.parquet  paperid, kedrick label, n_l3, n_new, gap_a, gap_b

Usage: sbatch a4s_gap_opening.sbatch
"""
import os
import time

import duckdb
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

TIP = "/project/jevans/tip/data/openalex"
A4S = f"/scratch/midway3/{os.environ['USER']}/sdc_a4s"
CS = 41008148
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:6.0f}s]", *a, flush=True)

con = duckdb.connect(f"{A4S}/gap_opening.duckdb")
con.execute("SET threads=32"); con.execute("SET memory_limit='400GB'")
con.execute(f"SET temp_directory='{A4S}/tmp'"); con.execute("SET preserve_insertion_order=false")
W = lambda c: f"CAST(regexp_extract({c}, 'W([0-9]+)$', 1) AS BIGINT)"
C = lambda c: f"CAST(regexp_extract({c}, 'C([0-9]+)$', 1) AS BIGINT)"

# CS works and their level-3 concepts, with year.
con.execute(f"CREATE OR REPLACE TABLE yr AS SELECT {W('work_id')} wid, publication_year::INT yr FROM read_parquet('{TIP}/works_to_years.parquet/*.parquet')")
con.execute(f"""CREATE OR REPLACE TABLE tc AS SELECT {W('work_id')} wid, concept_level lv, {C('concept_id')} cid
  FROM read_parquet('{TIP}/works_to_concepts.parquet/*.parquet') WHERE concept_level IN (0, 3)""")
con.execute(f"""CREATE OR REPLACE TABLE wc AS
  SELECT DISTINCT t.wid, y.yr, t.cid FROM tc t JOIN yr y USING (wid)
    WHERE t.lv = 3 AND y.yr <= 2022 AND t.wid IN (SELECT wid FROM tc WHERE lv = 0 AND cid = {CS})
  UNION
  SELECT DISTINCT CAST(substr(s.wid, 2) AS BIGINT), s.yr, s.concept_id FROM read_parquet('{A4S}/snapshot_2025/concepts_2023_2025/*.parquet') s
    WHERE s.level = 3 AND s.yr BETWEEN 2023 AND 2025 AND s.wid IN (
      SELECT wid FROM read_parquet('{A4S}/snapshot_2025/concepts_2023_2025/*.parquet') WHERE level = 0 AND concept_id = {CS})""")
con.execute("DROP TABLE tc")
log("CS work-concept rows, works, by era:", con.execute(
    "SELECT yr >= 2023, count(*), count(DISTINCT wid), count(DISTINCT cid) FROM wc GROUP BY 1 ORDER BY 1").fetchall())

# Edges with the year of first co-occurrence (undirected, c1 < c2).
con.execute("CREATE OR REPLACE TABLE e (c1 BIGINT, c2 BIGINT, fy INT)")
K = 16
for k in range(K):
    con.execute(f"""INSERT INTO e SELECT a.cid, b.cid, min(a.yr) FROM wc a JOIN wc b ON a.wid = b.wid AND a.cid < b.cid
      WHERE a.wid % {K} = {k} GROUP BY 1, 2""")
con.execute("CREATE OR REPLACE TABLE e1 AS SELECT c1, c2, min(fy) fy FROM e GROUP BY 1, 2")
con.execute("DROP TABLE e")
log("edges:", con.execute("SELECT count(*), count(*) FILTER (WHERE fy <= 2018), count(*) FILTER (WHERE fy <= 2024) FROM e1").fetchall())


def components(extra=None, year=None):
    """Component label per concept in the network of edges with fy <= year (plus `extra` table of own edges)."""
    q = f"SELECT c1, c2 FROM e1 WHERE fy <= {year}" + (f" UNION ALL SELECT c1, c2 FROM {extra}" if extra else "")
    ed = con.execute(q).fetchnumpy()
    nodes, inv = np.unique(np.concatenate([ed["c1"], ed["c2"]]), return_inverse=True)
    m = len(ed["c1"])
    g = coo_matrix((np.ones(m, dtype=np.int8), (inv[:m], inv[m:])), shape=(len(nodes), len(nodes)))
    n, lab = connected_components(g, directed=False)
    sizes = np.bincount(lab)
    deg = np.bincount(np.concatenate([inv[:m], inv[m:]]), minlength=len(nodes))
    log(f"  network <= {year}{' + own' if extra else ''}: {len(nodes)} concepts, {m} edges, {n} components, largest {sizes.max()}")
    return {int(c): (int(l), int(d)) for c, l, d in zip(nodes, lab, deg)}


def score(fp, year, extra, out):
    """fp: table (id, c1, c2) of a paper's level-3 pairs. Writes table `out` (id, c1, c2, new, gap_a, gap_b)."""
    con.execute(f"""CREATE OR REPLACE TABLE {out}_new AS SELECT DISTINCT f.id, f.c1, f.c2 FROM {fp} f
      LEFT JOIN e1 ON e1.c1 = f.c1 AND e1.c2 = f.c2 AND e1.fy < {year} WHERE e1.c1 IS NULL""")
    con.execute(f"CREATE OR REPLACE TABLE cand AS SELECT DISTINCT c1, c2 FROM {out}_new")
    log(f"  {fp}: candidate new pairs", con.execute("SELECT count(*) FROM cand").fetchone()[0])
    # Symmetric adjacency restricted to the candidate concepts' neighbourhoods.
    con.execute(f"""CREATE OR REPLACE TABLE adj AS
      WITH g AS (SELECT c1, c2, fy FROM e1 UNION ALL SELECT c1, c2, {year} FROM {extra}),
      s AS (SELECT c1 a, c2 b, fy FROM g UNION ALL SELECT c2, c1, fy FROM g),
      cc AS (SELECT c1 c FROM cand UNION SELECT c2 FROM cand)
      SELECT a, b, min(fy) fy FROM s WHERE a IN (SELECT c FROM cc) GROUP BY 1, 2""")
    for tag, cmp, ex in (("a", "<=", extra), ("b", "<", None)):
        con.execute(f"""CREATE OR REPLACE TABLE cn_{tag} AS SELECT DISTINCT c.c1, c.c2 FROM cand c
          JOIN adj x ON x.a = c.c1 AND x.fy {cmp} {year} JOIN adj z ON z.a = c.c2 AND z.b = x.b AND z.fy {cmp} {year}""")
        lab = components(ex, year if tag == "a" else year - 1)
        cd = con.execute("SELECT c1, c2 FROM cand").fetchnumpy()
        # B: same component before the year. A: the network includes the new edge itself, so also require both ends to
        # have another edge (degree >= 2); otherwise the edge is a bridge and closes no cycle.
        def ok(a, b):
            la, lb = lab.get(int(a)), lab.get(int(b))
            if la is None or lb is None or la[0] != lb[0]:
                return False
            return tag == "b" or (la[1] >= 2 and lb[1] >= 2)
        conn = np.array([ok(a, b) for a, b in zip(cd["c1"], cd["c2"])], dtype=bool)
        con.register("conn_df", {"c1": cd["c1"], "c2": cd["c2"], "conn": conn})
        con.execute(f"CREATE OR REPLACE TABLE conn_{tag} AS SELECT * FROM conn_df")
        con.unregister("conn_df")
    con.execute(f"""CREATE OR REPLACE TABLE {out} AS SELECT n.id, n.c1, n.c2,
        (ka.conn AND a.c1 IS NULL) gap_a, (kb.conn AND b.c1 IS NULL) gap_b
      FROM {out}_new n JOIN conn_a ka USING (c1, c2) JOIN conn_b kb USING (c1, c2)
      LEFT JOIN cn_a a USING (c1, c2) LEFT JOIN cn_b b USING (c1, c2)""")


# --- Validation on Kedrick's 2019 CS labels -------------------------------------------------------------------------
con.execute(f"""CREATE OR REPLACE TABLE kl AS SELECT paperid::BIGINT id, GapOpenersWithNovelPair g, NonGapOpenersWithNovelPair nn
  FROM read_csv('{A4S}/kedrick_cs_2019.csv') WHERE year = 2019 AND l0fieldid = {CS}""")
con.execute("CREATE OR REPLACE TABLE vfoc AS SELECT DISTINCT w.wid id, w.cid FROM wc w JOIN kl ON kl.id = w.wid WHERE w.yr = 2019")
con.execute("CREATE OR REPLACE TABLE vfp AS SELECT a.id, a.cid c1, b.cid c2 FROM vfoc a JOIN vfoc b ON a.id = b.id AND a.cid < b.cid")
con.execute("CREATE OR REPLACE TABLE vown AS SELECT c1, c2 FROM e1 WHERE false")  # 2019 papers' edges are already in e1
log("validation: labelled papers, found in OpenAlex CS 2019:",
    con.execute("SELECT (SELECT count(*) FROM kl), (SELECT count(DISTINCT id) FROM vfoc)").fetchall())
score("vfp", 2019, "vown", "vres")
con.execute(f"""COPY (SELECT kl.id paperid, kl.g kedrick_gap, (kl.g + kl.nn) kedrick_new,
    coalesce(n.n_l3, 0) n_l3, coalesce(r.n_new, 0) n_new, coalesce(r.gap_a, false) gap_a, coalesce(r.gap_b, false) gap_b
  FROM kl LEFT JOIN (SELECT id, count(*) n_l3 FROM vfoc GROUP BY 1) n ON n.id = kl.id
  LEFT JOIN (SELECT id, count(*) n_new, bool_or(gap_a) gap_a, bool_or(gap_b) gap_b FROM vres GROUP BY 1) r ON r.id = kl.id
  WHERE n.n_l3 IS NOT NULL) TO '{A4S}/gap_opening_validation.parquet' (FORMAT parquet)""")
v = f"read_parquet('{A4S}/gap_opening_validation.parquet')"
print("validation  kedrick_gap x gap_a x gap_b:", con.execute(f"SELECT kedrick_gap, gap_a, gap_b, count(*) FROM {v} GROUP BY ALL ORDER BY ALL").fetchall(), flush=True)
print("validation  kedrick_new x (n_new>0):", con.execute(f"SELECT kedrick_new, n_new > 0, count(*) FROM {v} GROUP BY ALL ORDER BY ALL").fetchall(), flush=True)

# --- Focal 2025 papers ----------------------------------------------------------------------------------------------
con.execute(f"""CREATE OR REPLACE TABLE foc AS SELECT DISTINCT t.id, t.grp, t.concept_id cid FROM (
    SELECT id, 'a4s' grp, concept_id FROM read_parquet('{A4S}/a4s_tags.parquet')
    UNION ALL SELECT id, 'human' grp, concept_id FROM read_parquet('{A4S}/human2025_tags.parquet')) t
  JOIN read_parquet('{A4S}/concept_names.parquet') n ON n.concept_id = t.concept_id WHERE n.level = 3""")
con.execute("CREATE OR REPLACE TABLE ffp AS SELECT a.id, a.cid c1, b.cid c2 FROM foc a JOIN foc b ON a.id = b.id AND a.cid < b.cid")
con.execute("CREATE OR REPLACE TABLE fown AS SELECT DISTINCT c1, c2 FROM ffp")  # focal papers join the 2025 network
log("focal papers with level-3 concepts:", con.execute("SELECT grp, count(DISTINCT id) FROM foc GROUP BY 1").fetchall())
score("ffp", 2025, "fown", "fres")
con.execute(f"""COPY (SELECT p.id, p.grp AS "group", p.n_l3, coalesce(r.n_new, 0) n_new,
    coalesce(r.gap_a, false) gap_a, coalesce(r.gap_b, false) gap_b
  FROM (SELECT id, grp, count(*) n_l3 FROM foc GROUP BY 1, 2) p
  LEFT JOIN (SELECT id, count(*) n_new, bool_or(gap_a) gap_a, bool_or(gap_b) gap_b FROM fres GROUP BY 1) r USING (id))
  TO '{A4S}/gap_opening.parquet' (FORMAT parquet)""")
print("focal:", con.execute(f"""SELECT "group", count(*), avg(n_l3), avg((n_new > 0)::INT), sum(gap_a::INT), sum(gap_b::INT)
  FROM read_parquet('{A4S}/gap_opening.parquet') GROUP BY 1""").fetchall(), flush=True)
log("done")
