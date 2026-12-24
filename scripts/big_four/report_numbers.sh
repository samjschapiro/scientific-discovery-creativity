#!/bin/bash
# Report numbers not printed by the factor and figure scripts (promax, forced k+1, citation hits, landmark medians).
uv run python src/big_four/scripts/report_numbers.py configs/big_four/report_numbers.yaml "$@"
