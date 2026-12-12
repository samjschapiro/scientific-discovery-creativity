#!/bin/bash
# Robustness checks for the variation/selection/retention factor structure (samples, methods, measure sets).
uv run python src/shaky_foundations/scripts/factor_robustness.py configs/shaky_foundations/factor_robustness.yaml "$@"
