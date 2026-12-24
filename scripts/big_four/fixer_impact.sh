#!/bin/bash
# Impact of papers judged to fix a foundation's limitation (needs labels from the fixer judges).
uv run python src/big_four/scripts/fixer_impact.py configs/big_four/fixer_impact.yaml "$@"
