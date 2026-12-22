#!/bin/bash
# Test-of-time awards vs the four dimensions (needs data/peer_review/test_of_time_raw/awards.csv and shaky_foundations outputs).
uv run python src/peer_review/scripts/test_of_time.py configs/peer_review/test_of_time.yaml "$@"
