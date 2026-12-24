#!/bin/bash
# Catalogue of eclipses and the profile of eclipsing papers (needs eclipse_scan_v3).
uv run python src/big_four/scripts/eclipse_catalogue.py configs/big_four/eclipse_catalogue.yaml "$@"
