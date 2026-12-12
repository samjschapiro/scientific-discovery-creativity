#!/bin/bash
# Taxonomy refit with established metrics only (drops our own selection measures); needs hole_fillers and build_convergence runs (inputs are loaded, not used).
uv run python src/shaky_foundations/scripts/divergent_convergent.py configs/shaky_foundations/established_only.yaml "$@"
