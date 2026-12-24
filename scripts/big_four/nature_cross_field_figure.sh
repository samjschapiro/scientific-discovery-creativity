#!/bin/bash
# Camera-ready cross-field figure (Nature format) from cross_field_rigor output.
uv run python src/big_four/scripts/nature_cross_field_figure.py configs/big_four/nature_cross_field_figure.yaml "$@"
