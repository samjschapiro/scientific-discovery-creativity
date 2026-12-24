#!/bin/bash
# Exploratory factor structure of the creativity measures (parallel analysis + varimax).
uv run python src/big_four/scripts/analyze_factors.py configs/big_four/analyze_factors.yaml "$@"
