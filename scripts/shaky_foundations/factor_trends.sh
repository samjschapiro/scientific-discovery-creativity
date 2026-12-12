#!/bin/bash
# Factor structure, relations and raw citation measures over time; fields x era.
uv run python src/shaky_foundations/scripts/factor_trends.py configs/shaky_foundations/factor_trends.yaml "$@"
