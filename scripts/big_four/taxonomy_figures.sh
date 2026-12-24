#!/bin/bash
# Camera-ready taxonomy figures (named loadings; selection vs variation map) and landmark factor scores.
uv run python src/big_four/scripts/taxonomy_figures.py configs/big_four/taxonomy_figures.yaml "$@"
