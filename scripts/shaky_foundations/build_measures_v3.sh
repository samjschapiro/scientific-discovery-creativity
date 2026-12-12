#!/bin/bash
# Paper-level measures for 1990-2019 (v3: window extended back from 2010).
uv run python src/shaky_foundations/scripts/build_measures.py configs/shaky_foundations/build_measures_v3.yaml "$@"
