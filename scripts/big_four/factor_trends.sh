#!/bin/bash
# Factor structure, relations and raw citation measures over time; fields x era.
uv run python src/big_four/scripts/factor_trends.py configs/big_four/factor_trends.yaml "$@"
