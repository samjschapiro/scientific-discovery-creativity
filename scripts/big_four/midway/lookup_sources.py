"""Venue (OpenAlex primary-location source) for award papers, and every work published in the same venues.

Inputs (HOME = ~/sdc_tmp/lookup): award_wids.csv (`wid`, numeric OpenAlex ids). Step 1: each award work's primary
source (id, name, type). Step 2: all works 1993-2019 whose primary source is one of those sources, excluding
repositories (e.g. arXiv), plus every work whose source is PNAS (the Cozzarelli pool).
Outputs: HOME/award_sources.parquet (wid, source_id, source_name, source_type), HOME/venue_pool.parquet
(wid, yr, source_id, source_name, source_type).
"""
import os
import duckdb

OA = "/project/jevans/tip/data/openalex"
HOME = os.path.expanduser("~/sdc_tmp/lookup")
con = duckdb.connect()
con.execute("SET threads TO 16")
src = f"""SELECT CAST(regexp_extract(id, 'W(\\d+)', 1) AS BIGINT) AS wid, publication_year AS yr,
                 primary_location.source.id AS source_id, primary_location.source.display_name AS source_name,
                 primary_location.source.type AS source_type
          FROM read_parquet('{OA}/works.parquet/*.parquet')"""
con.execute(f"CREATE TABLE w AS {src} WHERE publication_year BETWEEN 1993 AND 2019 AND primary_location.source.id IS NOT NULL")
con.execute(f"CREATE TABLE aw AS SELECT * FROM read_csv_auto('{HOME}/award_wids.csv', header=true)")
con.execute("CREATE TABLE asrc AS SELECT w.wid, source_id, source_name, source_type FROM w JOIN aw USING (wid)")
con.execute(f"COPY asrc TO '{HOME}/award_sources.parquet' (FORMAT parquet)")
print("award works with a source", con.execute("SELECT count(*), count(DISTINCT source_id) FROM asrc").fetchone(), flush=True)
con.execute(f"""COPY (SELECT * FROM w WHERE source_id IN (SELECT DISTINCT source_id FROM asrc WHERE source_type <> 'repository')
                    OR lower(source_name) LIKE 'proceedings of the national academy of sciences%')
               TO '{HOME}/venue_pool.parquet' (FORMAT parquet)""")
print("pool", con.execute(f"SELECT count(*) FROM read_parquet('{HOME}/venue_pool.parquet')").fetchone())
