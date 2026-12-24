#!/bin/bash
# 3-D figure of landmark papers on variation, selection and dispersal, coloured by consolidation (static + interactive); needs taxonomy_figures_v5. (all OpenAlex CS 2010-2019)
uv run python src/big_four/scripts/landmarks_3d.py configs/big_four/landmarks_3d_v6.yaml "$@"
