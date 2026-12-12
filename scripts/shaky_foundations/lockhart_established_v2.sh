#!/bin/bash
# Established-only taxonomy with Lockhart's own prescience/emergence/surprise; needs build_lockhart.
uv run python src/shaky_foundations/scripts/divergent_convergent.py configs/shaky_foundations/lockhart_established_v2.yaml "$@"
