#!/bin/bash
# Notable papers across the factor space (report Section 2.6). (all OpenAlex CS 2010-2019)
uv run python src/big_four/scripts/factor_case_studies.py configs/big_four/factor_case_studies_v6.yaml "$@"
