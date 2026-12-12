#!/bin/bash
# Factor structure with CD-nok (CD without n_k) as the disruption measure.
uv run python src/shaky_foundations/scripts/analyze_factors.py configs/shaky_foundations/analyze_factors_v4.yaml "$@"
