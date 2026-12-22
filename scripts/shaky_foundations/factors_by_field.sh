#!/bin/bash
# Four-dimension factor model refit per field and era (19 OpenAlex fields, 1993-2019); congruence with CS.
uv run python src/shaky_foundations/scripts/factors_by_field.py configs/shaky_foundations/factors_by_field.yaml "$@"
