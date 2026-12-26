# big_four: notes

## Limitation atoms do not point at the papers they criticise

"Limitation" is an atom *type*. The `lens` column records which extraction pass produced the atom,
and it changes what the limitation is about:

| lens | n (best run) | what the limitation is about |
|---|---|---|
| limitations_and_open_questions | 2.46M | the paper's own shortcomings |
| problems_and_motivation | 0.83M | **prior work**, as "existing approaches…", "standard X…" |
| findings / methods | ~5K | the paper's own method |

Only the problems_and_motivation lens carries a critique of other work, and even there it never
names the paper being criticised. Example: *"Many existing approaches to multi-class ranking
simplify the problem by reducing it to a collection of independent binary tasks…"*

So "paper B cites foundation A **while noting its limitations**" is a join the data can't do by
itself. Matching keywords against a foundation's citers gives the wrong results: among ResNet's
citers, "residual" hits compression residuals and video-codec residuals, not critiques of residual
connections. Attribution will need either semantic matching against the foundation's own atoms or
citation-context text.

## Landmark matching is broken for some of the most important papers

From `landmarks.csv` in the audit (2026-11-16):

| paper | OpenAlex cited_by | in-corpus citations | problem |
|---|---|---|---|
| Attention Is All You Need | null | **0** | unmatched to OpenAlex |
| AlexNet (ImageNet Classification…) | 754 | 352 | matched to the wrong record (real count is >100K) |
| GANs | 4,472 | 1,406 | far too low |
| GPT-3 (Few-Shot Learners) | 2,847 | 4,876 | in-corpus count *higher* than OpenAlex's, so the record is split across versions |
| ResNet, Adam, BERT, VAE, Dropout, LSTM | plausible | plausible | ok |

The package README says *"OpenAlex has some bad records (wrong years or DOIs on a few famous
works)"*, and its 100-paper hand audit checked title matches only. The famous papers are exactly the
foundation candidates, so this has to be fixed before ranking anything. Check `top_cited.csv`
against a hand list of foundations.

## Atom coverage

- The share of papers with atoms rises steadily: 16% (2010), 27% (2015), 47% (2020), 56% (2025).
  Normalise any per-year count of critiques by the number of citers that have atoms.
- Some classic foundations have **no atoms**: LSTM, the ImageNet dataset paper, DQN, SSIM. The
  pre-2010 ones are expected. DQN (Nature 2015) suggests that missing full text, not age, is the
  cause.
- Two extraction models (gemini-3-flash, gemini-2.5-flash-lite) produce different mixes of atoms
  and correlate with year. Control for `concept_model`.

## Environment

- DuckDB 2.0 changed its API. A relation from `con.sql(...)` no longer has `fetchone()`; use
  `con.execute(...).fetchall()`. Window `ORDER BY random()` is rejected, so sample with
  `hash(atom_id, seed)` instead.
- Query the parquet files in place through `open_lacuna()` views. Don't load `atoms.parquet`
  (2.4 GB) into memory.

## The reference graph is split across two tables

The package README says `references_openalex` holds "each paper's full OpenAlex reference list,
including works outside Lacuna". In fact it holds **only** the outside works: 0% of its ids are Lacuna
ids (sample of 200K rows). References to Lacuna papers exist only in `citations` (by pid). A paper's
full reference list is the union. My first CD run used only `references_openalex` and got CD = 0
for every paper. `disruption.build_edges` now builds the union in one integer node space. Worth
telling Alejandro so the README gets fixed.

## Kedrick's files have conflicting duplicates

`figure2_real.csv` repeats ~3.2K paperids and `figure4_data_cdtile.csv` ~1.5K, some with conflicting
labels (e.g. W1977289091 is both gap_opener and novel_pair_non_opener). `external.py` sets conflicting
ids to NULL with `kedrick_conflict = true`. Only 2 such ids are in our pool.

## Package v2 (2026-11-18)

- `papers` gains `wid`, `canonical_pid`, `cites_lacuna(_2025)`, `cites_total(_2025)`,
  `cites_total_source`; `cited_by_count` is gone. Use the `_2025` counts (fixed end for every paper).
- 47,480 duplicate entries. `citations` uses canonical pids only, but `references_openalex` still
  carries 1.1M rows under duplicate pids and `atoms` 326K best-run atoms. Filter to
  `pid = canonical_pid` wherever papers are counted (done in disruption, atom_measures, analogy).
- 9,286 duplicates have atoms while their canonical twin has none; those papers drop out of the
  atom measures (not merged; ~0.4%).
- The v2 README now states that `references_openalex` holds only works outside Lacuna (the issue
  noted above is fixed in the docs).

## Figures live in one folder

All figures for this track are written to `data/big_four/figures/`, named
`<run output dir>_<figure>.png` (e.g. `factors_v2_factors.png`), via
`src/big_four/figures.py:figure_path`. Never save figures inside a run's output directory.

## Interpretation notes (2026-12-17 to 12-20)

- **Prescience was dropped** (factors_v10). It is surprise the year before publication minus surprise two years
  after, so it shares a term with surprise (ρ 0.57 partly by construction) and reads the field's later response.
  Dropping surprise instead would not remove the shared term. With it gone, surprise predicts the most-cited tenth
  only 1.4× (top vs bottom decile), down from 1.8×.
- **Uzzi's atypicality vs Surprise are unrelated (loadings ≈ 0)** because they read different layers: Uzzi reads the
  reference list (which literatures a paper draws on; journals are containers, and CS venues span many topics),
  Surprise reads the paper's own concepts. Diversity of references sits with Uzzi and against Convergence, never
  with Surprise ("bridging is not novelty"). Framing: Surprise = novelty of content; Epistemic location = where a
  paper's sources sit among literatures. Earlier work suggests atypical journal combinations track
  interdisciplinarity more than novelty. Caveat: CS conferences/arXiv blur what a "journal" is.
- **Patent citations load on Impact** (≈0.5), slightly on Convergence (≈0.2); own factor only when forced to k=8.
- **Problem-openers vs gap-closing.** Openers close a gap 9% vs 12% of all papers (raw difference modest); their
  convergence median is the 23rd percentile, widened by rare loop closing and by new concept pairs loading −0.15 on
  convergence. With openers ~0.3% of labelled papers, any correlation is near zero: "negatively associated", not a
  tight inverse. "Gap" means different things: Kedrick = open question later taken up; Luo & Evans = empty space
  between concept clusters. Openers' higher Surprise comes from new pairs (built into Kedrick's labels: every opener
  has a novel pair in their scheme) and emergence; model-based surprise alone is average (48th percentile).
- **Cross-field invariance flipped with ten metrics**: ESEM metric vs configural ΔCFI 0.007 (< 0.01, Chen 2007), so
  equal loadings across fields are acceptable; with eleven it was 0.08. Scores are still ranked within field-year.
- **Reuse effective rank** (from Lav Varshney's bialgebra paper and a collaborator's proposal): effective rank of a
  paper's embedded citation contexts = number of separable things others take from it; backward version over the
  paper's own contexts citing its references; alignment between the two = whether decomposition matches
  composition. Design: one point per citing paper (merge near-duplicate snippets), fixed m (e.g. 20), centre
  before SVD, singular values of the m×d matrix (squared eigenvalues of the similarity matrix down-weight minor
  uses). It is a new metric, so frame it as a separate contribution.
- **Data on Midway:** lab S2AG Dec 2024 snapshot `/project/jevans/S2AG_Dec_2024_snapshot/`: `citations/` (217
  gzip JSONL named .zip, with contexts and intents); `citations_parquet/` has only the id pairs; `papers.parquet`
  externalids carry DOI and MAG. Public ODC-BY data downloaded by a lab member.

## Framing: two qualities of novelty, two qualities of usefulness (2026-12-26)

Creativity is usually defined as novelty plus usefulness. The four factors split each into two independent qualities:

| | quality A | quality B |
|---|---|---|
| **Novelty** | Surprise: unexpected given prior content (new pairs, content surprise, emergence, low accessibility) | Convergence: anticipated by the field's structure, fills a visible hole (gap and loop closing) |
| **Usefulness** | Impact: how much a paper is used (citations, foundation share, early not delayed) | Portability: how far it travels beyond its original context (CD index, generalization share) |

- Citations load negatively on Portability (-.30): the most portable papers are not the most cited.
- Imperfections: atypical combinations (Uzzi) loads on Impact (.46) rather than Surprise; content surprise has a
  secondary .32 on Convergence (the one bridge between the novelty factors).
- Awards through this lens: prizes reward one quality of each (Surprise, Impact) and ignore or penalize the other
  (Convergence at chance, Portability OR .71), i.e. the infrastructural qualities go unrecognized.
