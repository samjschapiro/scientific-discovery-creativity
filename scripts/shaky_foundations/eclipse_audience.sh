#!/bin/bash
# Do papers reach the audience of the work they cite, or a new one? (within-reference audience overlap)
uv run python src/shaky_foundations/scripts/eclipse_audience.py configs/shaky_foundations/eclipse_audience.yaml "$@"
