#!/bin/bash
# Factor structure, 1990-2019 window, CD-nok as the disruption measure.
uv run python src/shaky_foundations/scripts/analyze_factors.py configs/shaky_foundations/analyze_factors_v5.yaml "$@"
