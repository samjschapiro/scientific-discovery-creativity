#!/bin/bash
# How the factor structure differs across OpenAlex fields and CS subfields (needs fetch_openalex_fields).
uv run python src/big_four/scripts/factor_heterogeneity.py configs/big_four/factor_heterogeneity_v2.yaml "$@"
