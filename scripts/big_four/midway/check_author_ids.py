"""Do OpenAlex author ids in the TIP snapshot (2023) match those in the June 2026 snapshot? Needed before extending
human-aware accessibility (author-concept histories) past 2023 with the new snapshot.

Sample: works published 2015-2020 with hash(work id) % 500 = 0 in TIP all_authorships. For the same works in the 2026
snapshot, compare their authorships.

Reports: share of TIP (work, author id) pairs whose author id also appears on that work in 2026; and, matching
authorships by work and lower-cased author name, share of matched authorships with the same id, and share of TIP ids
that map to exactly one 2026 id (a consistent relabelling would still allow a crosswalk).

Usage: sbatch check_author_ids.sbatch
"""
import glob

import duckdb

TIP = "/project/jevans/tip/data/openalex/all_authorships.parquet"
SNAP = "/project/jevans/beichen/data/openalex-snapshot-202606/data/parquet/works"

con = duckdb.connect()
con.execute("SET threads=32"); con.execute("SET memory_limit='200GB'")
con.execute(f"""CREATE TABLE tip AS SELECT DISTINCT paper_id wid, au_id aid, lower(trim(au_name)) nm
  FROM read_parquet('{TIP}/*.parquet') WHERE year BETWEEN 2015 AND 2020 AND hash(paper_id) % 500 = 0""")
print("TIP sample works, authorships:", con.execute("SELECT count(DISTINCT wid), count(*) FROM tip").fetchall(), flush=True)
files = sorted(glob.glob(f"{SNAP}/updated_date=*/*.parquet"))
con.execute(f"""CREATE TABLE new AS SELECT DISTINCT id wid, a.author.id aid, lower(trim(a.author.display_name)) nm
  FROM (SELECT id, unnest(authorships) a FROM read_parquet({files})
        WHERE publication_year BETWEEN 2015 AND 2020 AND id IN (SELECT DISTINCT wid FROM tip))""")
print("found in 2026 (works, authorships):", con.execute("SELECT count(DISTINCT wid), count(*) FROM new").fetchall(), flush=True)
con.execute("CREATE TABLE tw AS SELECT * FROM tip WHERE wid IN (SELECT wid FROM new)")
r = con.execute("SELECT avg((n.aid IS NOT NULL)::INT), count(*) FROM tw t LEFT JOIN new n USING (wid, aid)").fetchone()
print("TIP authorships whose id is on the same work in 2026:", round(r[0], 3), "of", r[1])
con.execute("CREATE TABLE m AS SELECT t.aid tid, n.aid nid FROM tw t JOIN new n USING (wid, nm)")
r = con.execute("SELECT avg((tid = nid)::INT), count(*) FROM m").fetchone()
print("name-matched authorships with the same id:", round(r[0], 3), "of", r[1])
r = con.execute("SELECT avg((n = 1)::INT), count(*) FROM (SELECT tid, count(DISTINCT nid) n FROM m GROUP BY 1)").fetchone()
print("TIP ids mapping to exactly one 2026 id:", round(r[0], 3), "of", r[1])
r = con.execute("SELECT avg((n = 1)::INT), count(*) FROM (SELECT nid, count(DISTINCT tid) n FROM m GROUP BY 1)").fetchone()
print("2026 ids mapping to exactly one TIP id:", round(r[0], 3), "of", r[1])
