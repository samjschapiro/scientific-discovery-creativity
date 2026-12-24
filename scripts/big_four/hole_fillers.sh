#!/bin/bash
# Gap filling (Luo & Evans hole fillers, CS 2010-2019) against the four factors; needs cs_hole_fillers_raw.
uv run python src/big_four/scripts/hole_fillers.py configs/big_four/hole_fillers.yaml "$@"
