#!/bin/bash
# Robustness checks for the factors_v4 structure (CD-nok); standard CD enters as a measure swap.
uv run python src/big_four/scripts/factor_robustness.py configs/big_four/factor_robustness_v2.yaml "$@"
