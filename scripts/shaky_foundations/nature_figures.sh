#!/bin/bash
# Camera-ready (Nature format) figures 1-5 for the one-pager (all OpenAlex CS 2010-2019; factors_v9).
uv run python src/shaky_foundations/scripts/nature_figures.py configs/shaky_foundations/nature_figures.yaml "$@"
