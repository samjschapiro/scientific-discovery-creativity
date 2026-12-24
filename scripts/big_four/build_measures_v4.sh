#!/bin/bash
# Paper-level measures for 1990-2019 (v4: Fang & Evans matched on all OpenAlex ids).
uv run python src/big_four/scripts/build_measures.py configs/big_four/build_measures_v4.yaml "$@"
