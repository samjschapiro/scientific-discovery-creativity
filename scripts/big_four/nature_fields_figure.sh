#!/bin/bash
# Camera-ready figure: four dimensions across 19 fields and three eras (needs factors_by_field_v1).
uv run python src/big_four/scripts/nature_fields_figure.py configs/big_four/nature_fields_figure.yaml "$@"
