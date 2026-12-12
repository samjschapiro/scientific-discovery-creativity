#!/bin/bash
# Lockhart et al. measures (his own scores) per paper; needs lockhart_scores_raw from Midway3.
uv run python src/shaky_foundations/scripts/build_lockhart.py configs/shaky_foundations/build_lockhart.yaml "$@"
