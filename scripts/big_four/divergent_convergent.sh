#!/bin/bash
# Divergent vs convergent recombination factors; needs build_convergence and hole_fillers runs.
uv run python src/big_four/scripts/divergent_convergent.py configs/big_four/divergent_convergent.yaml "$@"
