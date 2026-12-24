#!/bin/bash
# Factor structure with CD-nok (CD without n_k) as the disruption measure.
uv run python src/big_four/scripts/analyze_factors.py configs/big_four/analyze_factors_v4.yaml "$@"
