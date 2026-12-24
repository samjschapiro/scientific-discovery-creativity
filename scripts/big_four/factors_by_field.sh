#!/bin/bash
# Four-dimension factor model refit per field and era (19 OpenAlex fields, 1993-2019); congruence with CS.
uv run python src/big_four/scripts/factors_by_field.py configs/big_four/factors_by_field.yaml "$@"
