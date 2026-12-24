#!/bin/bash
# Do analogy scores pick up papers that say they borrowed a method ("inspired by", "originally developed for")?
uv run python src/big_four/scripts/validate_analogy.py configs/big_four/validate_analogy.yaml "$@"
