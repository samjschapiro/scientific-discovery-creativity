#!/bin/bash
# Bridged vs unbridged new concept pairs (convergent vs divergent recombination), per paper.
uv run python src/big_four/scripts/build_convergence.py configs/big_four/build_convergence.yaml "$@"
