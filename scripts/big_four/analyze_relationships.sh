#!/bin/bash
# Correlations / AUCs / crosstabs between CD, F/E/G, gap-opening and atom measures.
uv run python src/big_four/scripts/analyze_relationships.py configs/big_four/analyze_relationships.yaml "$@"
