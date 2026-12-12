#!/bin/bash
# Pairwise and partial Spearman correlations of the factor measures (report Section 2.1).
uv run python src/shaky_foundations/scripts/analyze_relationships.py configs/shaky_foundations/analyze_relationships_v4.yaml "$@"
