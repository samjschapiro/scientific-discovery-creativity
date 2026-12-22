"""Step 1 of the reuse effective-rank pipeline (Midway3, CPU): one text unit per (focal work, other paper).

Input: /scratch/midway3/$USER/sdc_oa_cs_contexts/{forward,backward}/*.parquet from build_oa_cs_contexts.py
(S2AG Dec 2024 citation links touching the OpenAlex CS works, with citation contexts).

  forward  (dir 'f'): focal = cited work, other = a paper citing it; text = what that citer says about it.
  backward (dir 'b'): focal = citing work, other = one of its references; text = what the work says about it.

The unit is the other paper, not the sentence: a citer often contributes several near-identical snippets, so a
pair's distinct contexts are joined into one text (truncated to MAX_CHARS). For each focal work and direction with
at least MIN_UNITS units, MAX_UNITS are kept in a fixed pseudo-random order (hash of the pair and SEED); r is the
position in that order, so the first m rows are a random sample of m. Units are written in SHARDS files by
hash(focal), sorted by (dir, focal, r), so all units of a work sit in one shard.

Output: /scratch/midway3/$USER/sdc_reuse/units/units_XX.parquet (dir, focal, r, other, n_units, text)
"""
import os, time
import duckdb

SRC = f"/scratch/midway3/{os.environ['USER']}/sdc_oa_cs_contexts"
OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_reuse"
MIN_UNITS, MAX_UNITS, MAX_CHARS, SHARDS, SEED = 10, 20, 1000, 16, 7919
os.makedirs(f"{OUT}/units", exist_ok=True); os.makedirs(f"{OUT}/tmp", exist_ok=True)
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)

con = duckdb.connect(f"{OUT}/units.duckdb")
con.execute("SET threads=32"); con.execute("SET memory_limit='600GB'")
con.execute(f"SET temp_directory='{OUT}/tmp'"); con.execute("SET preserve_insertion_order=false")
for d, focal, other in [("f", "cited", "citing"), ("b", "citing", "cited")]:
    sub = "forward" if d == "f" else "backward"
    con.execute(f"""CREATE OR REPLACE TABLE u_{d} AS
      WITH p AS (SELECT {focal} AS focal, {other} AS other,
                        left(array_to_string(list_distinct(flatten(list(contexts))), ' '), {MAX_CHARS}) AS text
                 FROM read_parquet('{SRC}/{sub}/*.parquet') WHERE has_ctx AND {focal} <> {other}
                 GROUP BY {focal}, {other}),
           q AS (SELECT *, count(*) OVER (PARTITION BY focal) AS n_units,
                        row_number() OVER (PARTITION BY focal ORDER BY hash(other, focal, {SEED})) AS r FROM p
                 WHERE length(text) > 0)
      SELECT '{d}' AS dir, focal, r::INT AS r, other, n_units::INT AS n_units, text FROM q
      WHERE n_units >= {MIN_UNITS} AND r <= {MAX_UNITS}""")
    log(d, "works / units:", con.execute(f"SELECT count(DISTINCT focal), count(*) FROM u_{d}").fetchall())
con.execute("CREATE OR REPLACE TABLE u AS SELECT * FROM u_f UNION ALL SELECT * FROM u_b")
for s in range(SHARDS):
    con.execute(f"""COPY (SELECT dir, focal, r, other, n_units, text FROM u WHERE hash(focal) % {SHARDS} = {s}
                          ORDER BY dir, focal, r) TO '{OUT}/units/units_{s:02d}.parquet' (FORMAT parquet)""")
log("shards written:", con.execute("SELECT count(*), avg(length(text)) FROM u").fetchall())
con.close()
os.remove(f"{OUT}/units.duckdb")
log("done")
