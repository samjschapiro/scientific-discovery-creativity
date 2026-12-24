#!/bin/bash
# Build the retrospective idea-generation benchmark (cards, ground truth, pools) and validate scoring.
uv run python src/big_four/scripts/ideagen_build.py configs/big_four/ideagen_build.yaml "$@"
