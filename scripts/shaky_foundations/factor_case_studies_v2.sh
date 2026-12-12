#!/bin/bash
# Case studies: most-cited papers in each octant of variation x selection x displacement (factors_v4).
uv run python src/shaky_foundations/scripts/factor_case_studies.py configs/shaky_foundations/factor_case_studies_v2.yaml "$@"
