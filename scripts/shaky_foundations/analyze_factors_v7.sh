#!/bin/bash
# Factor structure, 1990-2019, Fang & Evans matched on all OpenAlex ids (measures_v4).
uv run python src/shaky_foundations/scripts/analyze_factors.py configs/shaky_foundations/analyze_factors_v7.yaml "$@"
