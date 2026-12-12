#!/bin/bash
# Robustness of the factor structure, incl. decades (report Section 2.4).
uv run python src/shaky_foundations/scripts/factor_robustness.py configs/shaky_foundations/factor_robustness_v4.yaml "$@"
