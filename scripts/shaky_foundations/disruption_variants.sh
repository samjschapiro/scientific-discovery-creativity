#!/bin/bash
# Refit the CS factor model with disruption-index variants (DI^nok, DI5) in place of CD5.
uv run python src/shaky_foundations/scripts/disruption_variants.py configs/shaky_foundations/disruption_variants.yaml "$@"
