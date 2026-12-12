#!/bin/bash
# Divergent vs convergent recombination factors; needs build_convergence and hole_fillers runs.
uv run python src/shaky_foundations/scripts/divergent_convergent.py configs/shaky_foundations/divergent_convergent.yaml "$@"
