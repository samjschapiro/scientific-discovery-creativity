#!/bin/bash
# Gap filling (Luo & Evans hole fillers, CS 2010-2019) against the four factors; needs cs_hole_fillers_raw.
uv run python src/shaky_foundations/scripts/hole_fillers.py configs/shaky_foundations/hole_fillers.yaml "$@"
