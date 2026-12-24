#!/bin/bash
# Score limitation identification against the gold set (calibration = pilot cracks, test = 50 sampled foundations).
uv run python src/big_four/scripts/evaluate_gold.py configs/big_four/evaluate_gold.yaml "$@"
