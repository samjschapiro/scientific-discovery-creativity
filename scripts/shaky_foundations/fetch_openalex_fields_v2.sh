#!/bin/bash
# OpenAlex primary topic / field / domain for the factor sample (resumable; ~1,000 requests).
uv run python src/shaky_foundations/scripts/fetch_openalex_fields.py configs/shaky_foundations/fetch_openalex_fields_v2.yaml "$@"
