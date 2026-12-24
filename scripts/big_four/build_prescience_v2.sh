#!/bin/bash
# Prescience / adoption / emergence for the build_measures_v3 pool (1990-2019).
uv run python src/big_four/scripts/build_prescience.py configs/big_four/build_prescience_v2.yaml "$@"
