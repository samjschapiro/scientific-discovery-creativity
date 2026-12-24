#!/bin/bash
# Factor structure, 1990-2019 window, CD-nok as the disruption measure.
uv run python src/big_four/scripts/analyze_factors.py configs/big_four/analyze_factors_v5.yaml "$@"
