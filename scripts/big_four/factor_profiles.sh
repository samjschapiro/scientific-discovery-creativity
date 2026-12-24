#!/bin/bash
# Factor profiles: paper-level variables by decile of each factor (needs eclipse_scan_v2, eclipse_catalogue_v1).
uv run python src/big_four/scripts/factor_profiles.py configs/big_four/factor_profiles.yaml "$@"
