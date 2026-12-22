"""Eligible pools for CS awards via Semantic Scholar (S2AG Dec 2024) DBLP keys, mapped to OpenAlex works.

Award papers (HOME/awards.csv: award_type, venue, pub_year, title) are found in S2 by normalised title (lowercase,
letters and digits only) with year within +-1. A paper's venue is its DBLP key prefix (e.g. conf/chi, conf/icse,
journals/pvldb). Eligible venue-years are those holding at least one award paper; the pool is every S2 paper with
that DBLP prefix and year. Pool papers are mapped to OpenAlex works by MAG id (OpenAlex ids.mag) and by DOI.
Outputs (HOME): award_s2.parquet (award rows with corpusid, dblp, prefix, s2 year), venue_pool_s2.parquet (corpusid,
prefix, year, wid, matched_by, award_type list of awards the paper won).
"""
import os
import duckdb

S2 = "/project/jevans/S2AG_Dec_2024_snapshot/papers.parquet"
OA = "/project/jevans/tip/data/openalex"
HOME = os.path.expanduser("~/sdc_tmp/lookup")
con = duckdb.connect()
con.execute("SET threads TO 16")
con.execute(f"""CREATE TABLE s2 AS SELECT corpusid, externalids.DBLP AS dblp, externalids.MAG AS mag,
    lower(externalids.DOI) AS doi, year, regexp_replace(lower(title), '[^a-z0-9]', '', 'g') AS key,
    regexp_extract(externalids.DBLP, '^((conf|journals)/[^/]+)', 1) AS prefix
    FROM read_parquet('{S2}') WHERE year BETWEEN 1993 AND 2020""")
print("s2 rows", con.execute("SELECT count(*), count(dblp) FROM s2").fetchone(), flush=True)
con.execute(f"""CREATE TABLE aw AS SELECT *, regexp_replace(lower(title), '[^a-z0-9]', '', 'g') AS key
                FROM read_csv_auto('{HOME}/awards.csv', header=true)""")
con.execute("""CREATE TABLE aws AS SELECT aw.award_type, aw.venue, aw.pub_year, aw.title, s2.corpusid, s2.dblp, s2.prefix,
                  s2.year AS s2_year FROM aw JOIN s2 ON aw.key = s2.key AND abs(s2.year - aw.pub_year) <= 1""")
con.execute(f"COPY aws TO '{HOME}/award_s2.parquet' (FORMAT parquet)")
print("award rows matched", con.execute("SELECT count(DISTINCT title), count(DISTINCT CASE WHEN prefix <> '' THEN title END) FROM aws").fetchone(), flush=True)
con.execute("""CREATE TABLE elig AS SELECT DISTINCT prefix, s2_year AS year FROM aws
               WHERE prefix <> '' AND prefix NOT IN ('journals/corr')""")
con.execute("""CREATE TABLE pool AS SELECT s2.corpusid, s2.prefix, s2.year, s2.mag, s2.doi FROM s2 JOIN elig USING (prefix, year)""")
print("pool", con.execute("SELECT count(*), count(mag), count(doi) FROM pool").fetchone(), flush=True)
con.execute(f"""CREATE TABLE oa AS SELECT CAST(regexp_extract(id, 'W(\\d+)', 1) AS BIGINT) AS wid, ids.mag AS mag,
                lower(replace(doi, 'https://doi.org/', '')) AS doi
                FROM read_parquet('{OA}/works.parquet/*.parquet') WHERE publication_year BETWEEN 1992 AND 2020""")
con.execute("""CREATE TABLE m AS
   SELECT p.corpusid, o.wid, 'mag' AS matched_by FROM pool p JOIN oa o ON TRY_CAST(p.mag AS BIGINT) = o.mag
   UNION SELECT p.corpusid, o.wid, 'doi' FROM pool p JOIN oa o ON p.doi = o.doi WHERE p.doi IS NOT NULL""")
con.execute(f"""COPY (SELECT p.corpusid, p.prefix, p.year, m.wid, m.matched_by,
                      (SELECT list(DISTINCT award_type) FROM aws WHERE aws.corpusid = p.corpusid) AS awards
                      FROM pool p LEFT JOIN m USING (corpusid))
               TO '{HOME}/venue_pool_s2.parquet' (FORMAT parquet)""")
print("pool mapped", con.execute(f"SELECT count(DISTINCT corpusid), count(DISTINCT CASE WHEN wid IS NOT NULL THEN corpusid END) FROM read_parquet('{HOME}/venue_pool_s2.parquet')").fetchone())
