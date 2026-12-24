#!/bin/bash
# Shakiness over time for identified limitations (cumulative critics raising it vs all critics).
uv run python src/big_four/scripts/limitation_timelines.py configs/big_four/limitation_timelines.yaml "$@"
