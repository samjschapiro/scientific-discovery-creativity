#!/bin/bash
# Notable papers across the factor space (report Section 2.6). (all OpenAlex CS 2010-2019)
uv run python src/shaky_foundations/scripts/factor_case_studies.py configs/shaky_foundations/factor_case_studies_v6.yaml "$@"
