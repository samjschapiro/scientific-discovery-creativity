#!/bin/bash
# Local measure table for all OpenAlex CS works 2010-2019 (after the Midway build).
uv run python src/shaky_foundations/scripts/build_openalex_cs.py configs/shaky_foundations/build_openalex_cs.yaml "$@"
