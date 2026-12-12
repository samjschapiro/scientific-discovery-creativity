#!/bin/bash
# Figures 1-2 and landmark factor scores (factors_v6; landmarks = most-cited 0.01% of each year). (all OpenAlex CS 2010-2019)
uv run python src/shaky_foundations/scripts/taxonomy_figures.py configs/shaky_foundations/taxonomy_figures_v8.yaml "$@"
