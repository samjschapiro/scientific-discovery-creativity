#!/bin/bash
# Camera-ready figure: four dimensions across 19 fields and three eras (needs factors_by_field_v1).
uv run python src/shaky_foundations/scripts/nature_fields_figure.py configs/shaky_foundations/nature_fields_figure.yaml "$@"
