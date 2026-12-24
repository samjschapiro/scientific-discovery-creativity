#!/bin/bash
# Scale-up on the most-cited 2024-2025 foundations, critiques through Nov 2026 (2026 partial).
uv run python src/big_four/scripts/scale_foundations.py configs/big_four/scale_foundations_2024plus.yaml "$@"
