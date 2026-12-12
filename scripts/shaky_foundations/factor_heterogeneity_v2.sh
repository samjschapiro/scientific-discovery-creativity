#!/bin/bash
# How the factor structure differs across OpenAlex fields and CS subfields (needs fetch_openalex_fields).
uv run python src/shaky_foundations/scripts/factor_heterogeneity.py configs/shaky_foundations/factor_heterogeneity_v2.yaml "$@"
