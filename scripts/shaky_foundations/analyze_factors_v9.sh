#!/bin/bash
# Established-only factor structure, computer science 2010-2019, with Lockhart measures and hole filling. (all OpenAlex CS 2010-2019)
uv run python src/shaky_foundations/scripts/analyze_factors.py configs/shaky_foundations/analyze_factors_v9.yaml "$@"
