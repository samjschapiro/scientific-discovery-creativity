#!/bin/bash
# CS factor model with added established measures (durability, sleeping beauty; negative citations when available).
uv run python src/shaky_foundations/scripts/factors_extended.py configs/shaky_foundations/factors_extended.yaml "$@"
