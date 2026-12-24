#!/bin/bash
# CS factor model with added established measures (durability, sleeping beauty; negative citations when available).
uv run python src/big_four/scripts/factors_extended.py configs/big_four/factors_extended.yaml "$@"
