#!/bin/bash
# What each high-displacement paper displaced: references whose audience declined beyond expectation after it.
uv run python src/big_four/scripts/displaced_references.py configs/big_four/displaced_references.yaml "$@"
