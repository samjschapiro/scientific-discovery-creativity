#!/bin/bash
# Shakiness (critique concentration) and citation displacement for the top-N cited foundations.
uv run python src/big_four/scripts/scale_foundations.py configs/big_four/scale_foundations.yaml "$@"
