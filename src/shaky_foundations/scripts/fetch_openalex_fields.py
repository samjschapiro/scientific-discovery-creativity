"""Fetch each sample paper's OpenAlex primary topic (topic, subfield, field, domain) for the field-heterogeneity analysis.

The Lacuna package has no field labels; OpenAlex classifies every work into 4 domains, 26 fields, ~250 subfields
and ~4.5K topics via its primary topic. Papers are fetched 100 ids per request (filter=openalex:W1|W2|...).

Budget: without an API key OpenAlex allows ~$0.10/day per IP at $0.0001 per request, i.e. ~1,000 requests or
~100K papers. Ids are fetched in a seeded random order and every batch is appended to a cache, so a run that
hits the limit leaves a random subset and resumes where it stopped on the next run. Set OPENALEX_API_KEY in the
environment to use a key. No email or other identifying information is sent.

Sample: the factor sample of the config's measures (in_random_sample, Fang + CD defined, measures non-null).

Outputs (output_dir): fields.parquet (openalex_id, topic, subfield, field, domain, topic_score), summary.txt

    uv run python src/shaky_foundations/scripts/fetch_openalex_fields.py configs/shaky_foundations/fetch_openalex_fields.yaml
"""

import argparse
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.scripts.analyze_factors import add_derived
from src.utils import load_config

REQUIRED = ["output_dir", "measures_path", "extra_measures_paths", "measures", "batch_size", "seed", "sleep_s"]
URL = "https://api.openalex.org/works?filter=openalex:{ids}&select=id,primary_topic&per-page={n}"


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    if not 1 <= config["batch_size"] <= 100:
        raise ValueError("FATAL: batch_size must be 1-100 (OpenAlex OR-filter limit)")


def fetch(ids: list[str], key: str | None) -> list[dict]:
    url = URL.format(ids="|".join(ids), n=len(ids)) + (f"&api_key={key}" if key else "")
    req = urllib.request.Request(url, headers={"User-Agent": "research-script/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    rows = []
    for w in data["results"]:
        t = w.get("primary_topic") or {}
        rows.append({"openalex_id": w["id"].rsplit("/", 1)[-1], "topic": t.get("display_name"),
                     "subfield": (t.get("subfield") or {}).get("display_name"),
                     "field": (t.get("field") or {}).get("display_name"),
                     "domain": (t.get("domain") or {}).get("display_name"), "topic_score": t.get("score")})
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = Path(config["output_dir"] + ("_debug" if args.debug else ""))
    out.mkdir(parents=True, exist_ok=True)   # resumable: never wiped
    shutil.copy(args.config_path, out / "config.yaml")
    cols = config["measures"]

    raw = add_derived(pl.read_parquet(config["measures_path"]))
    for extra in config["extra_measures_paths"]:
        raw = raw.join(pl.read_parquet(extra).drop("n_pairs"), on="pid", how="left")
    ids = (raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null())
           .drop_nulls(cols).select("openalex_id").unique().sample(fraction=1.0, shuffle=True, seed=config["seed"])
           ["openalex_id"].to_list())
    if args.debug:
        ids = ids[:300]
    cache = out / "fields.parquet"
    done = set(pl.read_parquet(cache)["openalex_id"]) if cache.exists() else set()
    todo = [i for i in ids if i not in done]
    print(f"sample {len(ids):,}; cached {len(done):,}; to fetch {len(todo):,}")

    key = os.environ.get("OPENALEX_API_KEY")
    bs, stopped = config["batch_size"], None
    for b in range(0, len(todo), bs):
        batch = todo[b:b + bs]
        try:
            rows = fetch(batch, key)
        except urllib.error.HTTPError as e:   # 429 / 403 = budget exhausted; keep what we have
            stopped = f"HTTP {e.code} after {b:,} of {len(todo):,}: {e.read()[:300]!r}"
            break
        new = pl.DataFrame(rows, schema={"openalex_id": pl.Utf8, "topic": pl.Utf8, "subfield": pl.Utf8,
                                         "field": pl.Utf8, "domain": pl.Utf8, "topic_score": pl.Float64})
        (pl.concat([pl.read_parquet(cache), new]) if cache.exists() else new).write_parquet(cache)
        if (b // bs) % 50 == 0:
            print(f"  {b + len(batch):,}/{len(todo):,}")
        time.sleep(config["sleep_s"])

    got = pl.read_parquet(cache)
    summ = (f"sample {len(ids):,}; fetched {got.height:,} ({got.height / len(ids):.1%}); with a field "
            f"{got['field'].is_not_null().sum():,}\n" + (f"STOPPED: {stopped}\n" if stopped else "complete\n")
            + str(got.group_by("domain", "field").len().sort("len", descending=True)) + "\n")
    (out / "summary.txt").write_text(summ)
    print(summ)


if __name__ == "__main__":
    main()
