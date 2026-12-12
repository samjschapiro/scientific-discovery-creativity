#!/bin/bash
# Taxonomy figures for factors_v4 (CD-nok): named loadings; selection vs variation map; landmark scores.
uv run python src/shaky_foundations/scripts/taxonomy_figures.py configs/shaky_foundations/taxonomy_figures_v3.yaml "$@"
