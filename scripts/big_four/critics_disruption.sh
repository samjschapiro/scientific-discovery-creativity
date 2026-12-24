#!/bin/bash
# Are papers that critique a top foundation more disruptive (overall and among Generalization papers)?
uv run python src/big_four/scripts/critics_disruption.py configs/big_four/critics_disruption.yaml "$@"
