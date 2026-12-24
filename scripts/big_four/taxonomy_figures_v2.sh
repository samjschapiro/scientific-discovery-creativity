#!/bin/bash
# Taxonomy figures for factors_v4 (CD-nok): named loadings; selection vs variation map; landmark scores.
uv run python src/big_four/scripts/taxonomy_figures.py configs/big_four/taxonomy_figures_v2.yaml "$@"
