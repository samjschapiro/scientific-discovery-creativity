#!/bin/bash
# OpenAlex primary topic / field / domain for the factor sample (resumable; ~1,000 requests).
uv run python src/big_four/scripts/fetch_openalex_fields.py configs/big_four/fetch_openalex_fields_v2.yaml "$@"
