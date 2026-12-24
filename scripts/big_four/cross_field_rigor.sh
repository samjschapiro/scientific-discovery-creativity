#!/bin/bash
# Cross-field rigor: pooled reference, CIs, ceiling/floor, annual fits, multi-group CFA, leave-one-out, robustness.
uv run python src/big_four/scripts/cross_field_rigor.py configs/big_four/cross_field_rigor.yaml "$@"
