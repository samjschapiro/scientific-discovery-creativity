#!/bin/bash
# Factor profiles: paper-level variables by decile of each factor (needs eclipse_scan_v2, eclipse_catalogue_v1).
uv run python src/shaky_foundations/scripts/factor_profiles.py configs/shaky_foundations/factor_profiles.yaml "$@"
