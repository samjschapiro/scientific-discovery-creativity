#!/bin/bash
# Link ICLR submissions to the corpus and the creativity factors.
uv run python src/peer_review/scripts/link_iclr.py configs/peer_review/link_iclr.yaml "$@"
