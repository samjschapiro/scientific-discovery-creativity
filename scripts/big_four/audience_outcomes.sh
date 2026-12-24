#!/bin/bash
# Where does a paper's audience come from? Within-reference audience outcomes (needs eclipse_scan_v2).
uv run python src/big_four/scripts/audience_outcomes.py configs/big_four/audience_outcomes.yaml "$@"
