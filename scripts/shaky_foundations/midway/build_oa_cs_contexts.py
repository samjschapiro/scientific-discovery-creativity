"""Citation contexts for the OpenAlex CS works, 2010-2019, from the Semantic Scholar Academic Graph (Dec 2024
snapshot on Midway3), for a reuse effective-rank measure.

1. Map focal works (~/sdc_tmp/oa_cs/measures.parquet) to S2 corpus ids by DOI (lower-cased), then by MAG id for
   works still unmatched. Works mapping to several corpus ids keep the smallest; corpus ids claimed by several
   works are dropped.
2. Scan every S2 citations file (gzip JSONL; one record per citing->cited link with its citation sentences and
   intents) in parallel, one file per worker. Keep
     forward links: cited paper is a focal work (later papers citing it),
     backward links: citing paper is a focal work (the work citing its references).
   Links without contexts are kept as counts only (has_ctx = false, contexts null) so coverage can be measured.
3. Coverage summary per focal work: distinct citing papers in S2, and those with at least one context; same for
   references.
Outputs in /scratch/midway3/$USER/sdc_oa_cs_contexts/: s2_map.parquet (wid, corpusid, how), forward/*.parquet,
backward/*.parquet, coverage.parquet, failed_files.txt.
"""
import glob, os, time
from multiprocessing import Pool
import duckdb

HOME = os.path.expanduser("~/sdc_tmp/oa_cs")
OA = "/project/jevans/tip/data/openalex"
S2 = "/project/jevans/S2AG_Dec_2024_snapshot"
OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_oa_cs_contexts"
N_WORKERS = 30
for d in ("tmp", "forward", "backward"):
    os.makedirs(f"{OUT}/{d}", exist_ok=True)
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)
W = lambda c: f"CAST(regexp_extract({c}, 'W([0-9]+)$', 1) AS BIGINT)"


def build_map():
    con = duckdb.connect(f"{OUT}/map.duckdb")
    con.execute("SET threads=32"); con.execute("SET memory_limit='600GB'")
    con.execute(f"SET temp_directory='{OUT}/tmp'"); con.execute("SET preserve_insertion_order=false")
    con.execute(f"CREATE OR REPLACE TABLE foc AS SELECT DISTINCT wid FROM read_parquet('{HOME}/measures.parquet')")
    con.execute(f"""CREATE OR REPLACE TABLE oa AS SELECT {W('id')} AS wid,
        lower(regexp_replace(coalesce(doi, ids.doi), '^https?://(dx\\.)?doi\\.org/', '')) AS doi, ids.mag AS mag
      FROM read_parquet('{OA}/works.parquet/*.parquet', union_by_name=true)
      WHERE {W('id')} IN (SELECT wid FROM foc)""")
    con.execute(f"""CREATE OR REPLACE TABLE s2 AS SELECT corpusid, lower(externalids.DOI) AS doi,
        TRY_CAST(externalids.MAG AS BIGINT) AS mag FROM read_parquet('{S2}/papers.parquet')""")
    con.execute("""CREATE OR REPLACE TABLE m AS
      WITH d AS (SELECT oa.wid, min(s2.corpusid) AS corpusid, 'doi' AS how FROM oa JOIN s2 USING (doi)
                 WHERE oa.doi IS NOT NULL GROUP BY oa.wid),
           g AS (SELECT oa.wid, min(s2.corpusid) AS corpusid, 'mag' AS how FROM oa JOIN s2 USING (mag)
                 WHERE oa.mag IS NOT NULL AND oa.wid NOT IN (SELECT wid FROM d) GROUP BY oa.wid),
           u AS (SELECT * FROM d UNION ALL SELECT * FROM g)
      SELECT * FROM u WHERE corpusid IN (SELECT corpusid FROM u GROUP BY corpusid HAVING count(*) = 1)""")
    con.execute(f"COPY m TO '{OUT}/s2_map.parquet' (FORMAT parquet)")
    log("focal / with DOI or MAG / mapped (doi, mag):", con.execute("""SELECT (SELECT count(*) FROM foc),
        (SELECT count(*) FROM oa WHERE doi IS NOT NULL OR mag IS NOT NULL), count(*),
        count(*) FILTER (WHERE how = 'doi'), count(*) FILTER (WHERE how = 'mag') FROM m""").fetchall())
    con.close()


def scan(path):
    name = os.path.basename(path).replace(".zip", "")
    if os.path.exists(f"{OUT}/backward/{name}.parquet"):
        return name, "skip"
    try:
        con = duckdb.connect()
        con.execute("SET threads=1"); con.execute("SET memory_limit='30GB'")
        con.execute(f"SET temp_directory='{OUT}/tmp'"); con.execute("SET preserve_insertion_order=false")
        con.execute(f"CREATE TABLE ids AS SELECT corpusid FROM read_parquet('{OUT}/s2_map.parquet')")
        con.execute(f"""CREATE TABLE c AS SELECT citingcorpusid AS citing, citedcorpusid AS cited, contexts, intents
          FROM read_json('{path}', format='newline_delimited', compression='gzip',
                         columns={{'citingcorpusid': 'BIGINT', 'citedcorpusid': 'BIGINT',
                                   'contexts': 'VARCHAR[]', 'intents': 'VARCHAR[][]'}})
          WHERE citedcorpusid IN (SELECT corpusid FROM ids) OR citingcorpusid IN (SELECT corpusid FROM ids)""")
        sel = "citing, cited, len(contexts) > 0 AS has_ctx, CASE WHEN len(contexts) > 0 THEN contexts END AS contexts, CASE WHEN len(contexts) > 0 THEN intents END AS intents"
        con.execute(f"COPY (SELECT {sel} FROM c WHERE cited IN (SELECT corpusid FROM ids)) TO '{OUT}/forward/{name}.parquet' (FORMAT parquet)")
        con.execute(f"COPY (SELECT {sel} FROM c WHERE citing IN (SELECT corpusid FROM ids)) TO '{OUT}/backward/{name}.parquet.part' (FORMAT parquet)")
        os.rename(f"{OUT}/backward/{name}.parquet.part", f"{OUT}/backward/{name}.parquet")
        n = con.execute("SELECT count(*) FROM c").fetchall()[0][0]
        con.close()
        return name, n
    except Exception as e:
        return name, f"FAILED {type(e).__name__}: {str(e)[:200]}"


def coverage():
    con = duckdb.connect()
    con.execute("SET threads=32"); con.execute("SET memory_limit='600GB'"); con.execute(f"SET temp_directory='{OUT}/tmp'")
    con.execute(f"""COPY (
      WITH m AS (SELECT * FROM read_parquet('{OUT}/s2_map.parquet')),
      f AS (SELECT cited AS corpusid, count(DISTINCT citing) AS n_citers, count(DISTINCT citing) FILTER (WHERE has_ctx) AS n_citers_ctx
            FROM read_parquet('{OUT}/forward/*.parquet') GROUP BY cited),
      b AS (SELECT citing AS corpusid, count(DISTINCT cited) AS n_refs, count(DISTINCT cited) FILTER (WHERE has_ctx) AS n_refs_ctx
            FROM read_parquet('{OUT}/backward/*.parquet') GROUP BY citing)
      SELECT m.wid, m.corpusid, coalesce(n_citers, 0) AS n_citers, coalesce(n_citers_ctx, 0) AS n_citers_ctx,
             coalesce(n_refs, 0) AS n_refs, coalesce(n_refs_ctx, 0) AS n_refs_ctx
      FROM m LEFT JOIN f USING (corpusid) LEFT JOIN b USING (corpusid)) TO '{OUT}/coverage.parquet' (FORMAT parquet)""")
    q = f"FROM read_parquet('{OUT}/coverage.parquet')"
    log("mapped works:", con.execute(f"SELECT count(*) {q}").fetchall())
    log("forward links / with contexts:", con.execute(f"SELECT sum(n_citers), sum(n_citers_ctx) {q}").fetchall())
    log("backward links / with contexts:", con.execute(f"SELECT sum(n_refs), sum(n_refs_ctx) {q}").fetchall())
    for k in (5, 10, 20, 50):
        log(f"works with >= {k} citing papers with contexts / references with contexts:",
            con.execute(f"SELECT count(*) FILTER (WHERE n_citers_ctx >= {k}), count(*) FILTER (WHERE n_refs_ctx >= {k}) {q}").fetchall())


if __name__ == "__main__":
    if not os.path.exists(f"{OUT}/s2_map.parquet"):
        build_map()
    files = sorted(glob.glob(f"{S2}/citations/citations_part*.zip"))
    log("citation files:", len(files))
    failed, done = [], 0
    with Pool(N_WORKERS) as pool:
        for name, res in pool.imap_unordered(scan, files):
            done += 1
            if isinstance(res, str) and res.startswith("FAILED"):
                failed.append(f"{name}\t{res}")
            log(f"{done}/{len(files)} {name}: {res}")
    open(f"{OUT}/failed_files.txt", "w").write("\n".join(failed))
    log("failed files:", len(failed))
    coverage()
    log("done")
