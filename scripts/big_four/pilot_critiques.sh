#!/bin/bash
# Pilot: attribute citers' critique atoms to their references; critique curves for known cracks vs controls.
uv run python src/big_four/scripts/pilot_critiques.py configs/big_four/pilot_critiques.yaml "$@"
