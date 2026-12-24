#!/bin/bash
# Pairwise and partial Spearman correlations of the factor measures (report Section 2.1).
uv run python src/big_four/scripts/analyze_relationships.py configs/big_four/analyze_relationships_v4.yaml "$@"
