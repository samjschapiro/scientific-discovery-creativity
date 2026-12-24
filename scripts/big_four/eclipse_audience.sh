#!/bin/bash
# Do papers reach the audience of the work they cite, or a new one? (within-reference audience overlap)
uv run python src/big_four/scripts/eclipse_audience.py configs/big_four/eclipse_audience.yaml "$@"
