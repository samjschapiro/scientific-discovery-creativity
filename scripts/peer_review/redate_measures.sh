#!/bin/bash
# Recompute creativity measures for ICLR-linked papers dated by first public appearance (needs link_iclr_v1).
uv run python src/peer_review/scripts/redate_measures.py configs/peer_review/redate_measures.yaml "$@"
