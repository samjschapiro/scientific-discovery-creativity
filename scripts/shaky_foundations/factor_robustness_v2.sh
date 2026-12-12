#!/bin/bash
# Robustness checks for the factors_v4 structure (CD-nok); standard CD enters as a measure swap.
uv run python src/shaky_foundations/scripts/factor_robustness.py configs/shaky_foundations/factor_robustness_v2.yaml "$@"
