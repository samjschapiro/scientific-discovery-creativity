#!/bin/bash
# Figures 1-2 and landmark factor scores (factors_v6; landmarks = most-cited 0.01% of each year). (all OpenAlex CS 2010-2019)
uv run python src/big_four/scripts/taxonomy_figures.py configs/big_four/taxonomy_figures_v8.yaml "$@"
