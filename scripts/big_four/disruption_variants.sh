#!/bin/bash
# Refit the CS factor model with disruption-index variants (DI^nok, DI5) in place of CD5.
uv run python src/big_four/scripts/disruption_variants.py configs/big_four/disruption_variants.yaml "$@"
