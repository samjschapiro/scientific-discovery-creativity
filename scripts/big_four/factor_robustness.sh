#!/bin/bash
# Robustness checks for the variation/selection/retention factor structure (samples, methods, measure sets).
uv run python src/big_four/scripts/factor_robustness.py configs/big_four/factor_robustness.yaml "$@"
