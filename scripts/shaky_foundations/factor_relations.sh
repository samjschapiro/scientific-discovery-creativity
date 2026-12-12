#!/bin/bash
# Pairwise factor correlations and each factor with citations, by period and field (needs factors_v6).
uv run python src/shaky_foundations/scripts/factor_relations.py configs/shaky_foundations/factor_relations.yaml "$@"
