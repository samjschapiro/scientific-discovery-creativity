#!/bin/bash
# Pairwise factor correlations and each factor with citations, by period and field (needs factors_v6).
uv run python src/big_four/scripts/factor_relations.py configs/big_four/factor_relations.yaml "$@"
