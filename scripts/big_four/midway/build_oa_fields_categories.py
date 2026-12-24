"""Paper-type labels for the 19-field works (1993-2019), following Fang & Evans (arXiv 2510.03240, Fig. 2d / 4a):
title keywords as proxies for paper type, matched as substrings after lowercasing title and keyword. Keywords: device,
tool, software, review, guideline, tutorial (high generalization), discovery, dataset, observation (high foundation),
theory, metric, hypothesis (high extension). Also OpenAlex's own work type (article, review, ...).
Output: ~/sdc_tmp/oa_fields/categories.parquet (wid, oa_type, kw_<keyword> booleans)
"""
import os, time
import duckdb

OA = "/project/jevans/tip/data/openalex"
HOME = os.path.expanduser("~/sdc_tmp/oa_fields")
KW = ["device", "tool", "software", "review", "guideline", "tutorial", "discovery", "dataset", "observation",
      "theory", "metric", "hypothesis"]
t0 = time.time()
con = duckdb.connect()
con.execute("SET threads=16"); con.execute("SET memory_limit='200GB'")
W = lambda c: f"CAST(regexp_extract({c}, 'W([0-9]+)$', 1) AS BIGINT)"
con.execute(f"CREATE TABLE foc AS SELECT DISTINCT wid FROM read_parquet('{HOME}/measures.parquet')")
flags = ", ".join(f"contains(t, '{k}') AS kw_{k}" for k in KW)
con.execute(f"""COPY (SELECT foc.wid, w.oa_type, {flags} FROM foc JOIN
  (SELECT {W('id')} AS wid, type AS oa_type, lower(coalesce(title, display_name, '')) AS t
   FROM read_parquet('{OA}/works.parquet/*.parquet')) w USING (wid)) TO '{HOME}/categories.parquet' (FORMAT PARQUET)""")
print(con.execute(f"SELECT count(*), " + ", ".join(f"avg(kw_{k}::INT)" for k in KW) + f" FROM '{HOME}/categories.parquet'").fetchall())
print(con.execute(f"SELECT oa_type, count(*) FROM '{HOME}/categories.parquet' GROUP BY 1 ORDER BY 2 DESC").fetchall())
print(f"done in {time.time() - t0:.0f}s")
