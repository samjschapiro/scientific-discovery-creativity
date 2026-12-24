#!/bin/bash
# Analogical novelty: distance from a paper's problem to the problems its mechanisms served before.
uv run python src/big_four/scripts/build_analogy.py configs/big_four/build_analogy.yaml "$@"
