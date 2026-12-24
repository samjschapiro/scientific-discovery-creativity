#!/bin/bash
# Candidate fixers of gold foundation limitations, batched for labelling by Claude subagents.
uv run python src/big_four/scripts/fixer_candidates.py configs/big_four/fixer_candidates.yaml "$@"
