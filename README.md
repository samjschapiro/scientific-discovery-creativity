# Scientific discovery & creativity

Research code for testing whether AI systems can produce transformational (frame-replacing) scientific ideas.
The active track, `shaky_foundations`, shows that 14 established creativity metrics reduce to four dimensions
(disruption, surprise, impact, convergence) across 18.5M papers in 19 fields, and profiles award-winning work on
them. It also identifies the limitations later papers raise against foundational papers, as targets for idea
generation.
Background and status: `docs/research_context.md`.

## Setup

```bash
uv sync
cp .env.example .env   # add API keys
```

Data is not in git. The Lacuna package and external datasets are expected under `data/` (see
`docs/tracks/shaky_foundations/progress.md`).

## Main scripts

```bash
bash scripts/shaky_foundations/build_measures.sh       # disruption, F/E/G, atom novelty per paper
bash scripts/shaky_foundations/build_prescience.sh     # prescience and emergence
bash scripts/shaky_foundations/analyze_factors_v3.sh   # factor structure of the metrics
bash scripts/shaky_foundations/pilot_critiques.sh      # attribute critiques to foundations (pilot)
bash scripts/shaky_foundations/evaluate_gold.sh        # score limitation identification on the gold set
bash scripts/shaky_foundations/fixer_impact.sh         # are fixes of foundation limitations more cited?
uv run python src/shaky_foundations/scripts/award_profile.py configs/shaky_foundations/award_profile_v3.yaml
uv run python src/shaky_foundations/scripts/evans_fig1_overview.py configs/shaky_foundations/evans_fig1_overview_v2.yaml
```
