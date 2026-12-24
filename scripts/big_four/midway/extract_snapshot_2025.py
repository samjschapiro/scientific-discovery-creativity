"""One pass over the June 2026 OpenAlex snapshot (Beichen's copy) for placing Agents4Science 2025 papers on the
Big Four.

Outputs (OUT):
  validation.parquet   tagger inputs (title, abstract, type, venue) for the works in validation_ids.txt (Agents4Science
                       papers that OpenAlex indexed), to check our port of the concept tagger against OpenAlex's tags
  validation_concepts.parquet  their OpenAlex concepts: id, concept_id, level, score
  sample_2025.parquet  tagger inputs for a 2% random sample (hash of the work id) of 2025 works, all fields: the
                       comparison papers, tagged the same way as the AI papers
  concepts_2023_2025/  per input file: wid, yr, concept_id, level, score for every 2023-2025 work's concepts (all
                       levels), to extend concept-pair first years past the TIP snapshot (which ends 2023-09)

Usage: sbatch extract_snapshot_2025.sbatch (needs validation_ids.txt next to it, one W id per line)
"""
import glob
import os
import time
from multiprocessing import Pool

import duckdb

SNAP = "/project/jevans/beichen/data/openalex-snapshot-202606/data/parquet/works"
OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_a4s/snapshot_2025"
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(f"{OUT}/concepts_2023_2025", exist_ok=True)
os.makedirs(f"{OUT}/parts", exist_ok=True)
VAL = [l.strip() for l in open(f"{HERE}/validation_ids.txt") if l.strip()]
t0 = time.time()

TEXT = """replace(id, 'https://openalex.org/', '') AS id, publication_year AS yr, title, abstract_inverted_index,
  type, primary_location.source.display_name AS venue, primary_location.source.type AS venue_type"""


def one(task):
    i, f = task
    con = duckdb.connect()
    con.execute("SET threads=2")
    src = f"read_parquet('{f}')"
    con.execute(f"""COPY (SELECT replace(id, 'https://openalex.org/', '') AS wid, publication_year AS yr,
        CAST(replace(c.id, 'https://openalex.org/C', '') AS BIGINT) AS concept_id, c.level AS level, c.score AS score
        FROM (SELECT id, publication_year, unnest(concepts) AS c FROM {src} WHERE publication_year BETWEEN 2023 AND 2025))
        TO '{OUT}/concepts_2023_2025/part_{i:05d}.parquet' (FORMAT parquet)""")
    ids = ",".join(f"'https://openalex.org/{w}'" for w in VAL)
    con.execute(f"""COPY (SELECT {TEXT}, 'validation' AS part FROM {src} WHERE id IN ({ids})
        UNION ALL SELECT {TEXT}, 'sample' AS part FROM {src}
        WHERE publication_year = 2025 AND hash(id) % 50 = 0 AND NOT coalesce(is_paratext, false))
        TO '{OUT}/parts/part_{i:05d}.parquet' (FORMAT parquet)""")
    con.execute(f"""COPY (SELECT replace(id, 'https://openalex.org/', '') AS id,
        CAST(replace(c.id, 'https://openalex.org/C', '') AS BIGINT) AS concept_id, c.level AS level, c.score AS score
        FROM (SELECT id, unnest(concepts) AS c FROM {src} WHERE id IN ({ids})))
        TO '{OUT}/parts/valconc_{i:05d}.parquet' (FORMAT parquet)""")
    return i


if __name__ == "__main__":
    files = sorted(glob.glob(f"{SNAP}/updated_date=*/*.parquet"))
    print(f"{len(files)} files, {len(VAL)} validation ids", flush=True)
    with Pool(int(os.environ.get("SLURM_CPUS_PER_TASK", 8)) // 2) as p:
        for k, _ in enumerate(p.imap_unordered(one, list(enumerate(files)))):
            if k % 200 == 0:
                print(f"[{time.time() - t0:6.0f}s] {k}/{len(files)}", flush=True)
    con = duckdb.connect()
    con.execute(f"""COPY (SELECT * EXCLUDE part FROM read_parquet('{OUT}/parts/part_*.parquet') WHERE part = 'validation')
        TO '{OUT}/validation.parquet' (FORMAT parquet)""")
    con.execute(f"""COPY (SELECT * EXCLUDE part FROM read_parquet('{OUT}/parts/part_*.parquet') WHERE part = 'sample')
        TO '{OUT}/sample_2025.parquet' (FORMAT parquet)""")
    con.execute(f"""COPY (SELECT DISTINCT * FROM read_parquet('{OUT}/parts/valconc_*.parquet'))
        TO '{OUT}/validation_concepts.parquet' (FORMAT parquet)""")
    for name in ["validation", "sample_2025", "validation_concepts"]:
        n = con.execute(f"SELECT count(*) FROM read_parquet('{OUT}/{name}.parquet')").fetchone()[0]
        print(name, n, flush=True)
    print(f"done in {time.time() - t0:.0f}s", flush=True)
