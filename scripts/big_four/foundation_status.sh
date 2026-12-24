#!/bin/bash
# Are the "most cited" papers foundations? F/E/G inside Lacuna vs a baseline, plus paper kind.
uv run python src/big_four/scripts/foundation_status.py configs/big_four/foundation_status.yaml "$@"
