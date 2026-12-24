#!/bin/bash
# Papers high on all four factors (needs factor_profiles_v1 and eclipse_scan_v3).
uv run python src/big_four/scripts/field_starters.py configs/big_four/field_starters.yaml "$@"
