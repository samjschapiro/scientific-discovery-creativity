#!/bin/bash
# Taxonomy refit with established metrics only (drops our own selection measures); needs hole_fillers and build_convergence runs (inputs are loaded, not used).
uv run python src/big_four/scripts/divergent_convergent.py configs/big_four/established_only.yaml "$@"
