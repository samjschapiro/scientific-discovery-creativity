#!/bin/bash
# What each high-displacement paper displaced: references whose audience declined beyond expectation after it.
uv run python src/shaky_foundations/scripts/displaced_references.py configs/shaky_foundations/displaced_references.yaml "$@"
