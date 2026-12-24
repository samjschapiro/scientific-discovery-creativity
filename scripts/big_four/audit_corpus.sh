#!/bin/bash
# Data audit: can the Lacuna corpus see the foundations we want to score?
uv run python src/big_four/scripts/audit_corpus.py configs/big_four/audit_corpus.yaml "$@"
