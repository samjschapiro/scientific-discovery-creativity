#!/bin/bash
# Local measure table for all OpenAlex CS works 2010-2019 (after the Midway build).
uv run python src/big_four/scripts/build_openalex_cs.py configs/big_four/build_openalex_cs.yaml "$@"
