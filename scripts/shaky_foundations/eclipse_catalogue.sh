#!/bin/bash
# Catalogue of eclipses and the profile of eclipsing papers (needs eclipse_scan_v3).
uv run python src/shaky_foundations/scripts/eclipse_catalogue.py configs/shaky_foundations/eclipse_catalogue.yaml "$@"
