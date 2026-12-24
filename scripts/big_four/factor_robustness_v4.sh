#!/bin/bash
# Robustness of the factor structure, incl. decades (report Section 2.4).
uv run python src/big_four/scripts/factor_robustness.py configs/big_four/factor_robustness_v4.yaml "$@"
