#!/bin/bash
# Established-only factor structure, computer science 2010-2019, with Lockhart measures and hole filling. (all OpenAlex CS 2010-2019)
uv run python src/big_four/scripts/analyze_factors.py configs/big_four/analyze_factors_v9.yaml "$@"
