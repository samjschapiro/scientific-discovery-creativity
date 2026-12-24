#!/bin/bash
# Lockhart et al. measures (his own scores) per paper; needs lockhart_scores_raw from Midway3.
uv run python src/big_four/scripts/build_lockhart.py configs/big_four/build_lockhart.yaml "$@"
