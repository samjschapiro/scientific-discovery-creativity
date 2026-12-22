#!/bin/bash
# Review ratings and acceptance vs the four creativity dimensions (needs link_iclr_v1).
uv run python src/peer_review/scripts/review_factors.py configs/peer_review/review_factors.yaml "$@"
