#!/bin/bash
# Bridged vs unbridged new concept pairs (convergent vs divergent recombination), per paper.
uv run python src/shaky_foundations/scripts/build_convergence.py configs/shaky_foundations/build_convergence.yaml "$@"
