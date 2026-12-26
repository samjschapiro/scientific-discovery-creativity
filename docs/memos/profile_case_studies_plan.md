# Plan: case studies across the 16 factor profiles (AI arm + expert survey)

Status: direction only, not started (2026-12-26).

## Goal
Show what papers look like in every combination of high and low on the four named factors (Portability, Surprise,
Impact, Convergence), and test whether readers, AI and human, can see the factors in the papers themselves. The survey
arm is the counterpart of observer ratings in personality psychology: do experts perceive the four dimensions the
metrics recover?

## Design
- **Profiles:** 2^4 = 16 (high/low on each factor). This includes the six "two factors high" cells (4 choose 2) plus
  all-high, all-low and single-factor profiles.
- **Paper selection:** high = top third, low = bottom third on each factor (factors are near-orthogonal, so each
  profile holds ~1% of papers). Match on field and year; do *not* filter on citations, because citations are part of
  Impact and the filter would empty the low-Impact cells. About 5 papers per profile in one or two fields
  (e.g. computer science + biology), ~80-160 papers.
- Starting point: `src/big_four/scripts/factor_case_studies.py` (octants of the older three-factor solution); extend
  to the 14-metric, four-factor model (`src/big_four/metrics14.py`).

## AI arm
1. Blind rating: a model reads each paper (abstract or full text) without its scores, rates short plain-language
   descriptions of each factor, and summarizes what the paper does. Compare ratings with metric scores.
2. Explained profile: given the profile, the model writes the case study (what a surprising-but-not-portable paper
   looks like, etc.). Keep agent cost low.

## Survey arm
- Scientists rate ~8 papers from their own field, mixed across profiles, blind to scores; one or two plain items per
  factor plus overall "how creative" and "how important".
- Rate from abstracts so famous (high-Impact) papers do not get an unfair familiarity advantage.
- Needs University of Chicago IRB review (expert surveys are usually exempt, but must be filed).
- Compare AI and expert ratings: can the AI arm stand in for experts at scale?

## First step when picked up
Build the 16-profile paper selection; both arms depend on it.
