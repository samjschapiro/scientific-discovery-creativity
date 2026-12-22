#!/bin/bash
# Camera-ready cross-field figure (Nature format) from cross_field_rigor output.
uv run python src/shaky_foundations/scripts/nature_cross_field_figure.py configs/shaky_foundations/nature_cross_field_figure.yaml "$@"
