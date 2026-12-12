#!/bin/bash
# Papers high on all four factors (needs factor_profiles_v1 and eclipse_scan_v3).
uv run python src/shaky_foundations/scripts/field_starters.py configs/shaky_foundations/field_starters.yaml "$@"
