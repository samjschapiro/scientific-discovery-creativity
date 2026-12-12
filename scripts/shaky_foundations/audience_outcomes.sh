#!/bin/bash
# Where does a paper's audience come from? Within-reference audience outcomes (needs eclipse_scan_v2).
uv run python src/shaky_foundations/scripts/audience_outcomes.py configs/shaky_foundations/audience_outcomes.yaml "$@"
