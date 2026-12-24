"""Look up papers in the OpenAlex works snapshot on Midway3 by normalised title and/or MAG id.

Used to diagnose award-winning papers missing from the analysed samples (and to locate prize papers by MAG id).
Inputs (HOME = ~/sdc_tmp/lookup, or env LOOKUP_HOME; all optional): titles.csv (`title`), mags.csv (`mag`), dois.csv (`doi`, bare
lowercase DOI such as 10.1145/123).
Title key: lowercase, letters and digits only. Only works published 1990-2020 are scanned for titles.
Output: HOME/lookup.parquet (or HOME/<OUT_NAME>, env), one row per matching work: wid (numeric OpenAlex id), key, mag, doi, yr, type,
cited_by_count, refs (referenced_works_count), level0 (level-0 concept names, any score), matched_by.
"""
import os
import duckdb

OA = "/project/jevans/tip/data/openalex"
HOME = os.path.expanduser(os.environ.get("LOOKUP_HOME", "~/sdc_tmp/lookup"))
con = duckdb.connect()
con.execute("SET threads TO 16")
t = os.path.join(HOME, "titles.csv")
m = os.path.join(HOME, "mags.csv")
con.execute("CREATE TABLE keys AS SELECT DISTINCT regexp_replace(lower(title), '[^a-z0-9]', '', 'g') AS key FROM "
            + (f"read_csv_auto('{t}', header=true)" if os.path.exists(t) else "(SELECT NULL::VARCHAR AS title WHERE false)"))
con.execute("CREATE TABLE mags AS SELECT DISTINCT mag::BIGINT AS mag FROM "
            + (f"read_csv_auto('{m}', header=true)" if os.path.exists(m) else "(SELECT NULL::BIGINT AS mag WHERE false)"))
d = os.path.join(HOME, "dois.csv")
con.execute("CREATE TABLE dois AS SELECT DISTINCT lower(doi) AS doi FROM "
            + (f"read_csv_auto('{d}', header=true)" if os.path.exists(d) else "(SELECT NULL::VARCHAR AS doi WHERE false)"))
print("dois", con.execute("SELECT count(*) FROM dois").fetchone())
print("keys", con.execute("SELECT count(*) FROM keys").fetchone(), "mags", con.execute("SELECT count(*) FROM mags").fetchone(), flush=True)
con.execute(f"""
CREATE TABLE w AS
SELECT CAST(regexp_extract(id, 'W(\\d+)', 1) AS BIGINT) AS wid,
       regexp_replace(lower(title), '[^a-z0-9]', '', 'g') AS key, ids.mag AS mag, doi, publication_year AS yr, type,
       cited_by_count, referenced_works_count AS refs,
       list_transform(list_filter(concepts, lambda c: c.level = 0), lambda c: c.display_name) AS level0
FROM read_parquet('{OA}/works.parquet/*.parquet')
WHERE (publication_year BETWEEN 1990 AND 2020 AND regexp_replace(lower(title), '[^a-z0-9]', '', 'g') IN (SELECT key FROM keys))
   OR ids.mag IN (SELECT mag FROM mags)
   OR lower(replace(doi, 'https://doi.org/', '')) IN (SELECT doi FROM dois)""")
con.execute("""COPY (SELECT *, CASE WHEN mag IN (SELECT mag FROM mags) THEN 'mag'
               WHEN lower(replace(doi, 'https://doi.org/', '')) IN (SELECT doi FROM dois) THEN 'doi' ELSE 'title' END AS matched_by FROM w)
               TO '""" + os.path.join(HOME, os.environ.get("OUT_NAME", "lookup.parquet")) + "' (FORMAT parquet)")
print("rows", con.execute("SELECT count(*) FROM w").fetchone())
