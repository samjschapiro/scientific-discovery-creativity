"""Creativity measures for papers given an explicit (possibly corrected) date.

Copied from the shaky_foundations track (data.py, disruption.py, atom_measures.py, prescience.py; tracks do not import
each other's code) with one change: every function reads `focal(pid, year)` where `year` may differ from the paper's
corpus year, and the focal paper's OWN corpus record is moved to `year` (subtracted where its corpus year falls
in a window, and counted at `year` where the original definition counts the paper itself, i.e. emergence's recent
window). Without that, a paper dated a
year earlier than its corpus record would count its own concept pairs as later adoption (prescience, adoption,
emergence), and a paper dated later would pre-empt its own novelty. Definitions are otherwise identical, so values
for undated (year = corpus year) papers equal those in shaky_foundations measures_v4 / prescience_v2.

  cd, n_i, n_j, n_k  CD disruption over citers dated in [year, year + window] (n_i + n_j = citers)
  novel_pair_frac    share of the paper's concept pairs (f20000) not used by any paper dated before `year`
  dsi                mean pairwise cosine distance among the paper's atoms (centroid proxy); date-independent
  prescience, novel_pair_adoption, emergence   forward-window measures over (year, year + F]
"""

import json
from pathlib import Path

import duckdb
import numpy as np
import polars as pl

PARQUET_TABLES = ["papers", "citations", "references_openalex", "directions", "atoms", "concepts_c2000",
                  "concepts_c20000", "concepts_c200000", "concepts_f2800", "concepts_f20000"]


def open_lacuna(lacuna_dir: str, expected_name: str, memory_limit: str | None = None, temp_dir: str | None = None):
    """Verify the package manifest (name, row counts), then return a DuckDB connection with one view per table."""
    root = Path(lacuna_dir).resolve()
    manifest = json.loads((root / "manifest.json").read_text())
    if manifest["name"] != expected_name:
        raise ValueError(f"FATAL: expected package '{expected_name}', found '{manifest['name']}'")
    con = duckdb.connect()
    if memory_limit:
        con.execute(f"SET memory_limit = '{memory_limit}'")
    if temp_dir:
        Path(temp_dir).mkdir(parents=True, exist_ok=True)
        con.execute(f"SET temp_directory = '{temp_dir}'")
    for t in PARQUET_TABLES:
        path = root / f"{t}.parquet"
        rows = con.execute("SELECT num_rows FROM parquet_file_metadata(?)", [str(path)]).fetchall()[0][0]
        if rows != manifest["files"][f"{t}.parquet"]["rows"]:
            raise ValueError(f"FATAL: {t}.parquet row count differs from manifest")
        con.execute(f"CREATE VIEW {t} AS SELECT * FROM read_parquet('{path}')")
    return con


def build_edges(con) -> None:
    """`edges(c, node)`: Lacuna paper c references node (Lacuna pid > 0; outside OpenAlex work < 0)."""
    con.execute("""
        CREATE OR REPLACE TEMP TABLE edges AS
        SELECT citing_pid AS c, cited_pid::BIGINT AS node FROM citations
        UNION ALL
        SELECT pid AS c, -(substr(openalex_id, 2)::BIGINT) AS node FROM references_openalex
        WHERE pid IN (SELECT pid FROM papers WHERE pid = canonical_pid)
    """)


def compute_cd(con, window: int) -> None:
    """`cd(pid, n_i, n_j, n_k, cd)` for `focal`, with citers dated in [focal.year, focal.year + window]."""
    con.execute("CREATE OR REPLACE TEMP TABLE pyear AS SELECT pid, year FROM papers")
    con.execute("CREATE OR REPLACE TEMP TABLE focal_refs AS SELECT DISTINCT f.pid, f.year, e.node FROM focal f JOIN edges e ON e.c = f.pid")
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE citers_f AS
        SELECT DISTINCT f.pid AS f, e.c FROM focal f JOIN edges e ON e.node = f.pid JOIN pyear y ON y.pid = e.c
        WHERE e.c <> f.pid AND y.year BETWEEN f.year AND f.year + {int(window)}
    """)
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE citers_r AS
        SELECT DISTINCT fr.pid AS f, e.c FROM focal_refs fr JOIN edges e ON e.node = fr.node JOIN pyear y ON y.pid = e.c
        WHERE e.c <> fr.pid AND y.year BETWEEN fr.year AND fr.year + {int(window)}
    """)
    con.execute("""
        CREATE OR REPLACE TEMP TABLE cd AS
        WITH cf AS (SELECT f, c, 1 AS in_f FROM citers_f), cr AS (SELECT f, c, 1 AS in_r FROM citers_r),
             u AS (SELECT coalesce(cf.f, cr.f) AS f, coalesce(in_f, 0) AS in_f, coalesce(in_r, 0) AS in_r
                   FROM cf FULL OUTER JOIN cr ON cf.f = cr.f AND cf.c = cr.c),
             counts AS (SELECT f AS pid, sum((in_f = 1 AND in_r = 0)::INT) AS n_i, sum((in_f = 1 AND in_r = 1)::INT) AS n_j,
                               sum((in_f = 0 AND in_r = 1)::INT) AS n_k FROM u GROUP BY f)
        SELECT focal.pid, coalesce(n_i, 0) AS n_i, coalesce(n_j, 0) AS n_j, coalesce(n_k, 0) AS n_k,
               CASE WHEN coalesce(n_i + n_j + n_k, 0) = 0 THEN NULL ELSE (n_i - n_j) / (n_i + n_j + n_k) END AS cd
        FROM focal LEFT JOIN counts USING (pid)
    """)


def _concept_tables(con, layer: str) -> None:
    """pc_all (canonical papers' distinct concepts with corpus year), yearly concept and pair counts, and the focal
    papers' own pairs and concepts with their own corpus year (`own_year`) for self-exclusion."""
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE pc_all AS
        SELECT DISTINCT pid, year, {layer} AS c FROM atoms
        WHERE run_rank = 1 AND {layer} IS NOT NULL AND pid IN (SELECT pid FROM papers WHERE pid = canonical_pid)
    """)
    con.execute("CREATE OR REPLACE TEMP TABLE n_year AS SELECT year, count(DISTINCT pid) AS n FROM pc_all GROUP BY year")
    con.execute("CREATE OR REPLACE TEMP TABLE c_year AS SELECT year, c, count(*) AS n FROM pc_all GROUP BY ALL")
    con.execute("""CREATE OR REPLACE TEMP TABLE p_year AS SELECT a.year, a.c AS c1, b.c AS c2, count(*) AS n
                   FROM pc_all a JOIN pc_all b ON a.pid = b.pid AND a.c < b.c GROUP BY ALL""")
    con.execute("""CREATE OR REPLACE TEMP TABLE f_pairs AS
                   SELECT f.pid, f.year, a.year AS own_year, a.c AS c1, b.c AS c2
                   FROM focal f JOIN pc_all a USING (pid) JOIN pc_all b ON b.pid = a.pid AND a.c < b.c""")
    con.execute("""CREATE OR REPLACE TEMP TABLE f_concepts AS
                   SELECT DISTINCT f.pid, f.year, a.year AS own_year, a.c FROM focal f JOIN pc_all a USING (pid)""")


def pair_novelty(con, layer: str) -> None:
    """`novelty(pid, n_pairs, novel_pair_frac)`: share of pairs used by no OTHER paper dated before focal.year."""
    _concept_tables(con, layer)
    con.execute("""
        CREATE OR REPLACE TEMP TABLE novelty AS
        WITH ab AS (SELECT fp.pid, fp.c1, fp.c2,
                           coalesce(sum(py.n) FILTER (WHERE py.year < fp.year), 0) - max((fp.own_year < fp.year)::INT) AS n_ab
                    FROM f_pairs fp LEFT JOIN p_year py ON py.c1 = fp.c1 AND py.c2 = fp.c2 GROUP BY ALL)
        SELECT pid, count(*) AS n_pairs, avg((n_ab = 0)::INT) AS novel_pair_frac FROM ab GROUP BY pid
    """)


def embedding_measures(con, centroids_path: str, vector_layer: str) -> pl.DataFrame:
    """DSI (mean pairwise cosine distance among atoms, concept-centroid proxy) for every pid in `focal`."""
    atoms = con.sql(f"""SELECT a.pid, a.{vector_layer} AS cid FROM atoms a JOIN (SELECT DISTINCT pid FROM focal) USING (pid)
                        WHERE a.run_rank = 1 AND a.{vector_layer} IS NOT NULL ORDER BY a.pid""").pl()
    cent = np.load(centroids_path)
    rows = []
    for (pid,), g in atoms.group_by(["pid"], maintain_order=True):
        v = cent[g["cid"].to_numpy()].astype(np.float32)
        if len(v) >= 2:
            s = v @ v.T
            iu = np.triu_indices(len(v), k=1)
            rows.append({"pid": pid, "dsi": float(np.mean(1.0 - s[iu]))})
    return pl.DataFrame(rows, schema={"pid": pl.Int32, "dsi": pl.Float64})


def compute_prescience(con, future_years: int, recent_years: int, adoption_min: int, eps: float) -> None:
    """`prescience(pid, n_novel, prescience, novel_pair_adoption, emergence)` for `focal`, excluding the paper itself.
    Requires _concept_tables (called by pair_novelty) on the same layer."""
    F, R = int(future_years), int(recent_years)
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE windows AS
        SELECT fy.year,
               (SELECT coalesce(sum(n), 0) FROM n_year y WHERE y.year BETWEEN fy.year + 1 AND fy.year + {F}) AS n_future,
               (SELECT coalesce(sum(n), 0) FROM n_year y WHERE y.year BETWEEN fy.year - {R} + 1 AND fy.year) AS n_recent
        FROM (SELECT DISTINCT year FROM focal) fy
    """)
    inwin = lambda col, lo, hi: f"({col} BETWEEN {lo} AND {hi})::INT"
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE f_pair_counts AS
        SELECT fp.pid, fp.year, fp.c1, fp.c2,
               coalesce(sum(py.n) FILTER (WHERE py.year < fp.year), 0) - max((fp.own_year < fp.year)::INT) AS ab_prior,
               coalesce(sum(py.n) FILTER (WHERE py.year BETWEEN fp.year + 1 AND fp.year + {F}), 0)
                 - max({inwin('fp.own_year', 'fp.year + 1', f'fp.year + {F}')}) AS ab_future
        FROM f_pairs fp LEFT JOIN p_year py ON py.c1 = fp.c1 AND py.c2 = fp.c2 GROUP BY ALL
    """)
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE f_concept_counts AS
        SELECT fc.pid, fc.year, fc.c,
               coalesce(sum(cy.n) FILTER (WHERE cy.year BETWEEN fc.year + 1 AND fc.year + {F}), 0)
                 - max({inwin('fc.own_year', 'fc.year + 1', f'fc.year + {F}')}) AS c_future,
               coalesce(sum(cy.n) FILTER (WHERE cy.year BETWEEN fc.year - {R} + 1 AND fc.year), 0)
                 - max({inwin('fc.own_year', f'fc.year - {R} + 1', 'fc.year')}) + 1 AS c_recent   -- the paper counts at its dated year, as in the original
        FROM f_concepts fc LEFT JOIN c_year cy ON cy.c = fc.c GROUP BY ALL
    """)
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE prescience AS
        WITH pr AS (SELECT p.pid, p.ab_prior, p.ab_future,
                           ln((p.ab_future + 1.0) / (a.c_future * b.c_future / greatest(w.n_future, 1) + 1.0)) AS lift
                    FROM f_pair_counts p JOIN windows w USING (year)
                    JOIN f_concept_counts a ON a.pid = p.pid AND a.c = p.c1 JOIN f_concept_counts b ON b.pid = p.pid AND b.c = p.c2),
             pairs AS (SELECT pid, count(*) FILTER (WHERE ab_prior = 0) AS n_novel,
                              avg(lift) FILTER (WHERE ab_prior = 0) AS prescience,
                              avg((ab_future >= {int(adoption_min)})::INT) FILTER (WHERE ab_prior = 0) AS novel_pair_adoption
                       FROM pr GROUP BY pid),
             conc AS (SELECT c.pid, avg(ln((c.c_future / w.n_future + {eps}) / (c.c_recent / w.n_recent + {eps}))) AS emergence
                      FROM f_concept_counts c JOIN windows w USING (year) GROUP BY c.pid)
        SELECT conc.pid, pairs.n_novel, pairs.prescience, pairs.novel_pair_adoption, conc.emergence
        FROM conc LEFT JOIN pairs USING (pid)
    """)
