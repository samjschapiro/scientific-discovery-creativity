#!/bin/bash
# Established-only taxonomy with Lockhart's own prescience/emergence/surprise; needs build_lockhart.
uv run python src/big_four/scripts/divergent_convergent.py configs/big_four/lockhart_established_v4.yaml "$@"
