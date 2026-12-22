#!/bin/bash
# Cross-field rigor: pooled reference, CIs, ceiling/floor, annual fits, multi-group CFA, leave-one-out, robustness.
uv run python src/shaky_foundations/scripts/cross_field_rigor.py configs/shaky_foundations/cross_field_rigor.yaml "$@"
