"""Fetch every Agents4Science 2025 submission (papers written by AI systems) from OpenReview, with decisions,
review scores and PDFs.

Status per paper: outstanding (best-paper award), spotlight, accepted, rejected, desk_rejected or withdrawn. OpenReview
records only accept or reject, so the outstanding and spotlight titles come from the config (copied from the
conference's accepted-papers page) and are matched to submissions by normalised title. The script fails if any listed
title does not match exactly one accepted paper.

Login: OPENREVIEW_TOKEN in .env (an access token from a logged-in browser session; the account uses passkey MFA, which a
script cannot complete).

Outputs (output_dir):
  papers.parquet   one row per submission: forum id, number, title, abstract, keywords, TLDR, status, n_reviews,
                   mean review score (rating_field of the review form), pdf file name
  reviews.parquet  one row per official review: forum id and every numeric or short text field of the form
  summary.txt
PDFs go to pdf_dir (outside output_dir, so --overwrite keeps them) as <forum>.pdf; ones already there are skipped.
Each PDF request times out after 60 s (the openreview client sets no timeout and can hang).

Usage:
    uv run python src/big_four/scripts/fetch_agents4science.py configs/big_four/fetch_agents4science_v1.yaml
"""
import argparse
import os
import re
import shutil
import time
from pathlib import Path

import openreview
import polars as pl
import requests
from dotenv import load_dotenv

from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "invitation", "venue_status", "outstanding", "spotlight", "pdf_dir", "rating_field"]


def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def val(content, key):
    v = content.get(key, {})
    return v.get("value") if isinstance(v, dict) else v


def leading_number(x):
    """Review fields like '4: borderline accept' -> 4.0; plain numbers pass through."""
    if isinstance(x, (int, float)):
        return float(x)
    m = re.match(r"\s*(-?\d+(\.\d+)?)", str(x)) if x is not None else None
    return float(m.group(1)) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    cfg = load_config(args.config)
    missing = [k for k in REQUIRED if k not in cfg]
    if missing:
        raise ValueError(f"FATAL: config missing keys: {missing}")
    out = init_directory(cfg["output_dir"], args.overwrite)
    shutil.copy(args.config, out / "config.yaml")

    load_dotenv(".env")
    client = openreview.api.OpenReviewClient(baseurl="https://api2.openreview.net", token=os.environ["OPENREVIEW_TOKEN"])
    notes = client.get_all_notes(invitation=cfg["invitation"], details="replies")
    print(f"{len(notes)} submissions")

    papers, reviews = [], []
    for n in notes:
        c = n.content
        venueid = val(c, "venueid")
        status = cfg["venue_status"].get(venueid)
        if status is None:
            raise ValueError(f"FATAL: unknown venueid {venueid} on {n.id}")
        revs = [r for r in n.details["replies"] if r["invitations"][0].endswith("Official_Review")]
        ratings = []
        for r in revs:
            row = {"forum": n.id}
            for k, v in r["content"].items():
                x = v.get("value") if isinstance(v, dict) else v
                if isinstance(x, (int, float)) or (isinstance(x, str) and len(x) <= 80):
                    row[k] = str(x)
            reviews.append(row)
            if cfg["rating_field"] in r["content"]:
                ratings.append(leading_number(r["content"][cfg["rating_field"]]["value"]))
        ratings = [x for x in ratings if x is not None]
        papers.append({"forum": n.id, "number": n.number, "title": val(c, "title"), "abstract": val(c, "abstract"),
                       "keywords": "; ".join(val(c, "keywords") or []), "tldr": val(c, "TLDR"), "status": status,
                       "n_reviews": len(revs), "mean_rating": sum(ratings) / len(ratings) if ratings else None,
                       "has_pdf": bool(val(c, "pdf")), "pdf": None})

    # Outstanding and spotlight labels by title.
    by_title = {}
    for p in papers:
        if p["status"] == "accepted":
            by_title.setdefault(norm(p["title"]), []).append(p)
    for label in ["outstanding", "spotlight"]:
        for t in cfg[label]:
            hits = by_title.get(norm(t), [])
            if len(hits) != 1:
                raise ValueError(f"FATAL: {label} title matched {len(hits)} accepted papers: {t}")
            hits[0]["status"] = label

    pdf_dir = Path(cfg["pdf_dir"])
    pdf_dir.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(reviews, infer_schema_length=None).write_parquet(out / "reviews.parquet")
    pl.DataFrame(papers).drop("has_pdf", "pdf").write_parquet(out / "papers.parquet")  # metadata first
    headers = {"Authorization": f"Bearer {os.environ['OPENREVIEW_TOKEN']}", "User-Agent": "research-script/1.0"}
    for i, p in enumerate(papers):
        path = pdf_dir / f"{p['forum']}.pdf"
        if p["has_pdf"] and not path.exists():
            for attempt in range(8):
                try:
                    r = requests.get("https://api2.openreview.net/attachment", params={"id": p["forum"], "name": "pdf"},
                                     headers=headers, timeout=60)
                    if r.status_code == 429:  # rate limited: wait as long as the server asks
                        wait = int(r.headers.get("retry-after", 60)) + 2
                        print(f"rate limited, waiting {wait}s", flush=True)
                        time.sleep(wait)
                        continue
                    r.raise_for_status()
                    if not r.content.startswith(b"%PDF"):
                        raise ValueError("not a PDF")
                    path.write_bytes(r.content)
                    break
                except Exception as e:  # transient network errors; give up after three tries
                    if attempt == 7:
                        print(f"pdf failed {p['forum']}: {e}")
                    time.sleep(3)
            time.sleep(cfg.get("pdf_pause_s", 2))
        p["pdf"] = path.name if path.exists() else None
        if i % 50 == 0:
            print(f"pdfs {i}/{len(papers)}", flush=True)

    pp = pl.DataFrame(papers).drop("has_pdf")
    pp.write_parquet(out / "papers.parquet")

    counts = pp.group_by("status").len().sort("len", descending=True)
    lines = [f"{len(pp)} submissions; {len(reviews)} reviews; {pp['pdf'].is_not_null().sum()} PDFs"]
    lines += [f"  {r['status']}: {r['len']}" for r in counts.iter_rows(named=True)]
    lines.append("mean review rating by status:")
    for r in pp.group_by("status").agg(pl.col("mean_rating").mean()).iter_rows(named=True):
        lines.append(f"  {r['status']}: {r['mean_rating']}")
    (out / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
