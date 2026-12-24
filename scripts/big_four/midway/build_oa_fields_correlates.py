"""Paper-level correlates common in the science-of-science literature, for the 19-field OpenAlex works 1993-2019, on Midway3.

Focal works: ~/sdc_tmp/oa_fields/measures.parquet (wid, yr).
1. Age of cited work: ref_age_mean, ref_age_median (focal year minus cited year), price_index (share of references
   at most 5 years old; Price 1970), n_refs_dated (references with a known year).
2. Spread of cited fields: each work's main level-0 concept (highest score). ref_field_entropy (Shannon entropy, bits,
   over the references' main fields), ref_n_fields (distinct main fields), ref_offfield_share (share of references
   whose main field differs from the focal work's).
3. Team composition: n_countries, n_institutions (OpenAlex distinct counts); career_age_max / career_age_mean /
   career_age_first (focal year minus the author's first OpenAlex paper year); prior_pubs_max (most papers any
   author had before the focal year); top_inst (any author at one of the 100 institutions with the most citations;
   current-snapshot ranking, so it ignores changes over time).
4. Funding and access: n_grants (OpenAlex grants, sparse before ~2010), is_oa, oa_status.
Output: ~/sdc_tmp/oa_fields/correlates.parquet. The working database in scratch is deleted at the end.
"""
import glob, os, time
import duckdb

OA = "/project/jevans/tip/data/openalex"
HOME = os.path.expanduser("~/sdc_tmp/oa_fields")
TEST = os.environ.get("TEST") == "1"  # quick syntax check: one file per table, output correlates_test.parquet
OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_oa_fields_correlates" + ("_test" if TEST else "")
def G(name):
    g = f"{OA}/{name}.parquet/*.parquet"
    return sorted(glob.glob(g))[0] if TEST else g
RES = "correlates_test.parquet" if TEST else "correlates.parquet"
os.makedirs(f"{OUT}/tmp", exist_ok=True)
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)

con = duckdb.connect(f"{OUT}/work.duckdb")
con.execute(f"SET threads={4 if TEST else 32}"); con.execute(f"SET memory_limit='{'16GB' if TEST else '600GB'}'")
con.execute(f"SET temp_directory='{OUT}/tmp'"); con.execute("SET preserve_insertion_order=false")
W = lambda c: f"CAST(regexp_extract({c}, 'W([0-9]+)$', 1) AS BIGINT)"

con.execute(f"CREATE OR REPLACE TABLE foc AS SELECT DISTINCT wid AS f, yr FROM read_parquet('{HOME}/measures.parquet')")
log("focal works:", con.execute("SELECT count(*), min(yr), max(yr) FROM foc").fetchall())

# 1. reference age
con.execute(f"""CREATE OR REPLACE TABLE refs AS SELECT foc.f, foc.yr, {W('r.id_target')} AS t, r.year_target AS ty
  FROM read_parquet('{G("references")}') r JOIN foc ON foc.f = {W('r.id_source')}""")
log("reference links:", con.execute("SELECT count(*), count(ty) FROM refs").fetchall())
con.execute("""CREATE OR REPLACE TABLE rage AS SELECT f, avg(yr - ty) AS ref_age_mean, median(yr - ty) AS ref_age_median,
  avg(CASE WHEN yr - ty <= 5 THEN 1.0 ELSE 0.0 END) AS price_index, count(*) AS n_refs_dated
  FROM refs WHERE ty IS NOT NULL AND ty <= yr GROUP BY f""")

# 2. spread of cited fields
con.execute(f"""CREATE OR REPLACE TABLE mainf AS SELECT {W('id')} AS w, arg_max(concept_name, concept_score) AS fld
  FROM read_parquet('{G("papers_concepts_l0")}') GROUP BY 1""")
con.execute("""CREATE OR REPLACE TABLE rf AS SELECT refs.f, m.fld, count(*) AS n FROM refs JOIN mainf m ON m.w = refs.t
  GROUP BY 1, 2""")
con.execute("""CREATE OR REPLACE TABLE rspread AS WITH tot AS (SELECT f, sum(n) AS N FROM rf GROUP BY f)
  SELECT rf.f, -sum(rf.n / tot.N * log2(rf.n / tot.N)) AS ref_field_entropy, count(*) AS ref_n_fields,
         1 - coalesce(sum(CASE WHEN rf.fld = fm.fld THEN rf.n END), 0) / any_value(tot.N) AS ref_offfield_share
  FROM rf JOIN tot USING (f) LEFT JOIN mainf fm ON fm.w = rf.f GROUP BY rf.f""")
con.execute("DROP TABLE refs"); con.execute("DROP TABLE rf")
log("reference age/spread:", con.execute("SELECT (SELECT count(*) FROM rage), (SELECT count(*) FROM rspread)").fetchall())

# 3. team composition
con.execute(f"""CREATE OR REPLACE TABLE ay AS SELECT au_id, year, count(DISTINCT paper_id) AS n
  FROM read_parquet('{G("all_authorships")}') WHERE au_id IS NOT NULL AND year IS NOT NULL GROUP BY 1, 2""")
con.execute("""CREATE OR REPLACE TABLE acum AS SELECT au_id, year, min(year) OVER (PARTITION BY au_id) AS first_yr,
  sum(n) OVER (PARTITION BY au_id ORDER BY year ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prior FROM ay""")
con.execute("DROP TABLE ay")
con.execute(f"""CREATE OR REPLACE TABLE fa AS SELECT foc.f, foc.yr, a.au_id, a.au_position
  FROM read_parquet('{G("all_authorships")}') a JOIN foc ON foc.f = {W('a.paper_id')}""")
con.execute("""CREATE OR REPLACE TABLE team AS SELECT fa.f, max(fa.yr - c.first_yr) AS career_age_max,
  avg(fa.yr - c.first_yr) AS career_age_mean, max(CASE WHEN fa.au_position = 'first' THEN fa.yr - c.first_yr END) AS career_age_first,
  max(coalesce(c.prior, 0)) AS prior_pubs_max
  FROM fa JOIN acum c ON c.au_id = fa.au_id AND c.year = fa.yr GROUP BY fa.f""")
con.execute("DROP TABLE fa"); con.execute("DROP TABLE acum")
log("team rows:", con.execute("SELECT count(*), median(career_age_max), median(prior_pubs_max) FROM team").fetchall())

con.execute(f"""CREATE OR REPLACE TABLE topi AS SELECT id FROM read_parquet('{G("oa_institutions")}')
  ORDER BY cited_by_count DESC LIMIT 100""")
log("top institutions (first 10):", con.execute(f"""SELECT display_name FROM read_parquet('{G("oa_institutions")}')
  ORDER BY cited_by_count DESC LIMIT 10""").fetchall())
con.execute(f"""CREATE OR REPLACE TABLE wk AS SELECT foc.f, w.countries_distinct_count AS n_countries,
  w.institutions_distinct_count AS n_institutions, len(w.grants) AS n_grants, w.open_access.is_oa AS is_oa,
  w.open_access.oa_status AS oa_status,
  list_has_any(flatten(list_transform(w.authorships, lambda a: list_transform(a.institutions, lambda i: i.id))),
               (SELECT list(id) FROM topi)) AS top_inst
  FROM foc JOIN (SELECT {W('id')} AS f, countries_distinct_count, institutions_distinct_count, grants, open_access, authorships
                 FROM read_parquet('{G("works")}')) w USING (f)""")
log("works rows:", con.execute("SELECT count(*), avg(top_inst::INT), avg(is_oa::INT), avg((n_grants > 0)::INT) FROM wk").fetchall())

con.execute(f"""COPY (SELECT foc.f AS wid, foc.yr, rage.ref_age_mean, rage.ref_age_median, rage.price_index, rage.n_refs_dated,
  rspread.ref_field_entropy, rspread.ref_n_fields, rspread.ref_offfield_share,
  wk.n_countries, wk.n_institutions, team.career_age_max, team.career_age_mean, team.career_age_first, team.prior_pubs_max,
  wk.top_inst, wk.n_grants, wk.is_oa, wk.oa_status
  FROM foc LEFT JOIN rage USING (f) LEFT JOIN rspread USING (f) LEFT JOIN team USING (f) LEFT JOIN wk USING (f)
) TO '{HOME}/{RES}' (FORMAT PARQUET)""")
log("coverage:", con.execute(f"""SELECT count(*), count(ref_age_median), count(ref_field_entropy), count(career_age_max),
  count(n_countries), median(ref_age_median), median(price_index), median(ref_field_entropy), median(career_age_max)
  FROM read_parquet('{HOME}/{RES}')""").fetchall())
con.close()
os.remove(f"{OUT}/work.duckdb")
log("done; working database removed")
