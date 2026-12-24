#!/bin/bash
# Critique profile per recent foundation: critics split into top limitation groups vs everything else.
uv run python src/big_four/scripts/critique_profiles.py configs/big_four/critique_profiles.yaml "$@"
