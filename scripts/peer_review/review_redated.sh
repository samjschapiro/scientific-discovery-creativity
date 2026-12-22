#!/bin/bash
# Peer review vs the creativity dimensions on re-dated measures, and ICLR 2022 novelty scores (needs redate_measures_v1).
uv run python src/peer_review/scripts/review_redated.py configs/peer_review/review_redated.yaml "$@"
