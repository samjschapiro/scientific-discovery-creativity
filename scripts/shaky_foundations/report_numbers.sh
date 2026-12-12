#!/bin/bash
# Report numbers not printed by the factor and figure scripts (promax, forced k+1, citation hits, landmark medians).
uv run python src/shaky_foundations/scripts/report_numbers.py configs/shaky_foundations/report_numbers.yaml "$@"
