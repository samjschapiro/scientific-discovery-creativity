# Track: peer_review

Does peer review favour the four creativity dimensions found in the shaky_foundations taxonomy report
(`docs/reports/2026-11-21_creativity_taxonomy_bvsr/`): **variation** (unusual combinations), **selection**
(the field later adopts the paper's new concept pairs), **dispersal** (citers don't cite the paper's sources) and
**consolidation** (a community forms around the paper)? A pointed version: do reviewers recognise the rare papers
high on all four, which look like the start of new lines of work?

This track reads shaky_foundations outputs (factor percentiles, measures) but imports none of its code.

## Data

- **ICLR Database** (Zhang, Zhang, Deng & Roth 2022, arXiv 2211.06398; cogcomp.github.io/iclr_database; MIT).
  SQLite release of every non-withdrawn ICLR submission 2017–2022 from OpenReview, accepted and rejected:
  10,298 submissions, 35,717 reviews (ratings, confidence, text), decisions. Downloaded 2026-12-06 to
  `data/peer_review/iclr_database_raw/cs_conf_release.db` (1.2 GB, sha256 `ceeaa431…20ed2`). It also contains
  author emails, gender and affiliations; we do not read those fields.
- Alternatives surveyed (2026-12-06): OpenReview API directly; SNOR (Zenodo 15866613, ICLR 2017, 2019–25 and
  NeurIPS 2021–25, no 2018); PeerRead; ASAP-Review; NLPeer; ARR data. NeurIPS public reviews are mostly accepted
  papers only. ICLR 2022–23 reviews have separate technical / empirical novelty scores.
- Closest prior study: Huang 2026 (arXiv 2607.05401, preprint), ICLR 2017–25: review scores uncorrelated with
  later disruption (CD index). Others: Tran et al. 2020 (score–citation ρ ≈ 0.5 overall, ≈ 0.2 within accepted
  or rejected); Cortes & Lawrence 2021 (NeurIPS 2014). No study found that uses combinatorial novelty or
  later adoption with ML review scores.

## Progress

### 2026-12-06: stage 1, linking (`link_iclr_v1`)

`bash scripts/peer_review/link_iclr.sh`. Submissions matched to canonical corpus papers by arXiv ID or by
normalised title plus at least one shared author surname, corpus year in [ICLR year − 1, + 4].

- 8,319 of 10,298 submissions matched (317 by arXiv ID, 8,002 by title + authors). Accepted: ~99%. Rejected:
  56–64% in 2017–2020 (unmatched rejects were probably never posted or published), 80% in 2021–22.
- Many matches are dated the year before the ICLR year: the arXiv preprint precedes the conference.
- **In the factor sample (all four factors):** 1,203 submissions (597 accepted, 548 rejected, 58 workshop), from
  ICLR 2017–2019 plus 2020 submissions whose preprint is dated 2019. The binding constraint is the Fang &
  Evans indices: ~1,900 have every measure that does not depend on them.

**First look (no controls; not yet in any report):**
- Mean review rating vs factor percentile (Spearman, within ICLR year): consolidation 0.21–0.28 and five-year
  citations 0.26–0.39, but selection −0.20 to +0.01, variation −0.08 to −0.01, dispersal −0.13 to +0.04.
- Accepted vs rejected mean percentiles: selection 0.66 vs 0.70, variation 0.49 vs 0.51, dispersal 0.53 vs 0.49,
  consolidation 0.71 vs 0.58.
- Papers high on all four: 24 (12 accepted, 12 rejected or workshop); their ratings sit at the 49th percentile
  within year. Rejected examples include FastText.zip (2017).
- Caveats: citation-based factors are partly caused by acceptance (venue visibility), which inflates
  consolidation for accepted papers; matched rejected papers are those later posted or published (selection);
  percentiles are within the corpus year. Variation (content at publication) is the cleanest comparison.

### 2026-12-06: stage 2, ratings and acceptance vs the factors (`review_factors_v1`)

`bash scripts/peer_review/review_factors.sh`. OLS of mean rating (z within ICLR year) and acceptance on the four
percentiles, with ICLR year, primary keyword (top 20), log authors and author prominence (most earlier corpus
papers by any author before the ICLR year); SEs clustered by corpus paper. Two score versions: the varimax factors
(factor sample) and composites of the non-Fang-Evans measures (composite vs factor Spearman: selection 0.98,
variation 0.93, dispersal 0.81, consolidation 0.76).

**Dating artefact found and fixed.** Accepted papers are dated in the corpus by their proceedings (ICLR) year
(98%), most rejected papers by an earlier arXiv preprint (71% dated the year before). In the full sample this
made accepted papers look less novel and less selected (variation −0.25 s.d. on rating, selection −0.32; both
"significant"), presumably because an accepted paper's ideas can be taken up from its preprint before its dated
year. Restricting to papers dated in the ICLR year (same basis for both groups; 774 factor / 1,245 composite
submissions) removes these effects. The same-year sample is the headline; the full-sample coefficients are kept
in coefficients.csv only to document the artefact. The "pre-review preprint" subsample was dropped as a check: it
is almost entirely rejected papers.

**Results (same-year samples, model B, bottom-to-top of each percentile):**
- Variation: rating +0.07 (±0.23, 95%) / +0.02 (composite); acceptance +0.03 / +0.02. Reviewers are neutral to
  combinatorial novelty.
- Selection: rating +0.19 (±0.26) / −0.06; acceptance +0.06 / −0.08. No sign that reviewers anticipate which
  papers' ideas the field will adopt.
- Dispersal: rating −0.13 / +0.18; acceptance +0.05 / +0.19 (composite only, which includes reference count; not
  robust across score versions).
- Consolidation: rating +0.94 / +1.33; acceptance +0.37 / +0.66. Partly the venue's own effect on citations.
- Within decision (rating vs each dimension, among accepted and among rejected, within-year ranks): |ρ| ≤ 0.11 for
  selection, variation and dispersal; consolidation 0.13–0.28 (cf. Tran et al. 2020: 0.17 / 0.22 for citations).
- Papers high on all four: 15 (factor) / 43 (composite); acceptance 80% / 81% vs 75% / 74% for others; ratings at
  the 59th percentile. Small n; no strong signal either way.

Figure: `data/peer_review/figures/review_factors_v1_coefficients.png`.

Caveats: rejected papers enter only if they appeared later (same-year rejects were published or posted in the
ICLR year: 190 / 318); citation-based dimensions are partly caused by acceptance; percentiles are within the
corpus factor sample, not within ICLR.

### 2026-12-06: dating fixed at the source; stage 3 (`redate_measures_v1`, `review_redated_v1`)

`bash scripts/peer_review/redate_measures.sh`, then `bash scripts/peer_review/review_redated.sh`.
Each linked paper is dated at min(first ICLR year − 1, corpus year) (OpenReview submissions are public at the
autumn deadline) and every date-dependent measure is recomputed there (`src/peer_review/measures.py`, own record
moved to that date). Validation: 2,000 measures_v4 papers recomputed at their own year reproduce every value.
Percentile references: measures_v4 through 2019, 30k random corpus papers per year for 2020–21. Composite
dimensions as in stage 2. Four dimensions: 2,917 submissions (ICLR 2017–2020); variation: 6,495 (2017–2022).

Bug fixed on the way: the linking output's corpus-dated factor columns collided with the re-dated composites in
the join (polars suffixed the new ones `_right`), leaving Variation null after 2019.

**Results (bottom-to-top of each percentile, 95% = ±1.96 SE, clustered by paper):**
- Model C (no consolidation): rating, selection +0.02 (±0.15), variation −0.03 (±0.13), dispersal −0.31
  (±0.11); acceptance −0.03 / +0.02 / −0.09 (±0.06). Dispersal's effect runs through both components
  (disruption −0.14, short reference lists −0.26 on rating).
- Model B: consolidation +1.83 s.d. rating (±0.16), +1.00 acceptance; selection −0.30 (±0.15) / −0.20 (±0.08)
  given consolidation.
- Variation alone, 2017–2022: rating −0.05 (±0.08), acceptance +0.01 (±0.05); same in 2017–19 and 2020–22.
- Within decision: consolidation ρ = 0.16 (accepted) / 0.21 (rejected); selection, variation |ρ| ≤ 0.04;
  dispersal −0.07 / −0.14.
- All four high: 46 papers, accepted 70% vs 56%, rating percentile 0.55.
- **ICLR 2022 novelty scores** (1,774 papers with variation): technical and empirical novelty vs variation
  ρ = 0.01 / 0.01 (±0.05); vs rating 0.60. Reviewers' "novelty" is not combinatorial novelty.

Figure: `data/peer_review/figures/review_redated_v1_main.png`. Written up as Results section "Peer review rewards
consolidation but not variation or selection" (Fig. 12) in the taxonomy report.

## Next

0. **In progress (paused 2026-12-06): test-of-time awards.** `src/peer_review/scripts/test_of_time.py`
   (config `configs/peer_review/test_of_time.yaml`, wrapper `scripts/peer_review/test_of_time.sh`) is written and
   smoke-tested on four winners. It links award papers to the corpus, then compares their factor levels and
   matched differences against same-year papers with equal log total citations (k = 20). It still needs
   `data/peer_review/test_of_time_raw/awards.csv` (columns: award, venue, award_year, paper_title,
   first_author, authors, paper_year, paper_venue, doi_or_arxiv, source_url, notes), compiled from the official
   award pages (NeurIPS, ICML, ICLR, CVPR Longuet-Higgins, ICCV Helmholtz, ECCV Koenderink, ACL, AAAI Classic,
   IJCAI-JAIR, KDD, SIGIR, UAI, COLT, AISTATS, ICDM, robotics). The compilation was stopped before it saved.
1. Extend variation to ICLR 2023–25 via OpenReview/SNOR (2023 also has novelty sub-scores).
2. Rejected-then-published papers: did reviewers miss later selection?
3. Review text: do reviewers' novelty comments mention the combinations the measure flags?
