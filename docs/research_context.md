# Research context

## Goal

Can AI systems generate *transformational*, not just combinatorial, scientific ideas? LLMs are good at
combinatorial creativity; transformational creativity, which replaces a prevailing frame, is unproven. The current
cross-lab project ("Alien space of science meets combinatorial/transformational creativity": Stanford AI for
Science, Griffiths lab, UvA CreAILab, Penn State, Knowledge Lab) has two objectives:

1. **An empirical taxonomy of scientific creativity.** How do existing metrics (disruption, Foundation /
   Extension / Generalization, gap opening and closing, prescience and emergence, combinatorial novelty) relate,
   and what do they miss? This is Paper 1.
2. **(Dropped 2026-12-24.) A methodology to propose transformative or foundational ideas.** Localise where in the epistemic landscape
   to aim (shaky foundations: foundational papers whose limitations later work keeps raising). Then generate the
   content of ideas with combinatorial operators (analogy, blending) and single- vs multi-agent setups. Working
   title, if supported: "LLMs can't jump, but teams of them can".

As of 2026-12-24 the repo is only about Paper 1, the Big Four paper (`papers/big_four/`). The shaky foundations
work (objective 2) is no longer pursued.

## Tracks

| Track | Status | One line |
|---|---|---|
| format_sensitivity | parked (2026-07-10) | does presentation format change whether models make a frame-replacing jump? Blocked by retrieval. |
| time_capsule | wound down (2026-07-17) | vintage-cutoff LLMs solve contamination but sit below the capability floor for reasoning |
| sci_twist | prototype (2026-07-18) | retrieval-resistant synthetic environments with forced-artifact grading |
| **big_four** | **active** | the Big Four paper: four dimensions of 14 established metrics, and award winners profiled on them |

## Key findings so far (big_four, 2026-12-22)

- **The Big Four.** 14 established creativity metrics on 18.5M papers in 19 fields (1993–2019) reduce to four
  nearly independent dimensions, the same in every field and decade: portability (formerly "disruption"), surprise, impact and convergence
  (gap and loop closing), plus a reference-list method factor. Paper draft in progress (Google Doc; Overleaf next).
- **What wins awards.** CS best papers, test-of-time awards, Cozzarelli and Nobel Prizes are high on impact and
  surprise, close gaps 1.5–3x as often as other papers, and are low on portability. CS best papers have become less
  portable since the 1990s (about −1 percentile point a year).
- **Portability tracks tool use.** Titles with software, tool or tutorial are 1.5–1.8x as common among highly
  portable papers but not among highly cited ones, so portability captures a contribution awards rarely recognise.
- **Gap openers and closers are distinct**, and award winners include both. Surprise is the trait winners share.
- Earlier (2026-11): limitations of foundational papers can be identified from Lacuna's idea atoms; fixing a known
  limitation does not earn citations (`docs/reports/2026-11-22_fixer_impact/`).

## Where we are

Paper 1 (taxonomy, "The Big Four"): results, figures, captions and abstract drafted; next is the Overleaf
manuscript. Idea generation: Alien-Space-style design (atom-space generator validated temporally, LLM ideas
judged prospectively on current limitations) still to come.
