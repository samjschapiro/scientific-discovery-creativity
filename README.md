# The Big Four

Code for the Big Four paper. Fourteen established metrics of scientific novelty and impact reduce to four
dimensions in every field: portability (named disruption before 2026-12-24; the CD index and generalization share), surprise, impact and convergence. We measure them for 18.5M papers in
19 fields (OpenAlex, 1993–2019), then use them to profile award-winning work.

The main findings:
- Award winners score high on impact and surprise but low on portability.
- Winners close gaps 1.4 to 3 times as often as other papers, and the mix of gap opening and gap closing
  differs by discipline.
- Winners come disproportionately from top institutions, and this effect is separate from the Big Four.

The manuscript is in `papers/big_four/`. It is a separate git repo that syncs with Overleaf.

## Setup

```bash
uv sync
cp .env.example .env   # add API keys
```

Data is not in git. Inputs and outputs live under `data/big_four/` (about 14 GB). The per-paper OpenAlex
measures are built on Midway3 with `scripts/big_four/midway/build_oa_fields*.py`.

## Pipeline

Every analysis is one script in `src/big_four/scripts/` that takes a YAML config from `configs/big_four/`
and writes to `data/big_four/<run>/`. Run from the repo root with `PYTHONPATH=.`:

```bash
PYTHONPATH=. uv run python src/big_four/scripts/<script>.py configs/big_four/<config>.yaml [--overwrite]
```

| Step | Script | Config |
|---|---|---|
| Per-paper metrics, 19 fields | `build_metrics14.py` | `build_metrics14.yaml` |
| Factor model (five factors, four named) | `pooled14.py` | `pooled14_v4.yaml` |
| Robustness by field and period | `factor_robustness.py` | `factor_robustness_v4.yaml` |
| Award winners on the Big Four | `award_profile.py` | `award_profile_v5.yaml` |
| Other measures of winners (team, references, institution) | `award_correlates.py` | `award_correlates_v1.yaml` |

Scoring on the factor model is in `src/big_four/metrics14.py` (`load_field`, `score`).

## Paper figures

Camera-ready figures are written to `data/big_four/figures/camera_ready/` in the Evans-lab style
(`src/big_four/evans_style.py`).

| Figure | Script | Config |
|---|---|---|
| Fig 1, overview | `evans_fig1_overview.py` | `evans_fig1_overview_v2.yaml` |
| Fig 2, award winners over time | `award_trends_figure.py` | `award_trends_figure_v4.yaml` |
| Fig 3, by discipline | `evans_fig_disciplines.py` | `evans_fig_disciplines.yaml` |
| Fig 4, paper types | `evans_fig_paper_types.py` | `evans_fig_paper_types.yaml` |
| Fig 5, factor loadings | `evans_fig3_loadings.py` | `evans_fig3_loadings_v2.yaml` |
| Fig 6, surprise and convergence landscape | `evans_fig_landscape.py` | `evans_fig_landscape_v2.yaml` |
| Fig 7, other measures of winners | `evans_fig_correlates.py` | `evans_fig_correlates.yaml` |

## Layout

- `src/big_four/`, `configs/big_four/`, `scripts/big_four/`: code, configs and bash wrappers.
- `docs/tracks/big_four/progress.md`: running log of results. Conventions are in `docs/repo_usage.md`.
- `src/format_sensitivity/`, `peer_review/`, `sci_twist/`, `time_capsule/`: earlier projects, not maintained.
- Some modules in `src/big_four/` (critiques, displacement, ideagen) come from an earlier aim of this
  project, finding the limitations later papers raise against foundational papers. They are not used in the
  paper.
