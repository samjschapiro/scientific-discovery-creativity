#!/bin/bash
# Reference eclipsing: v2 credits only factor-sample papers (Section 3.9 audience test); v3 any corpus paper (eclipse catalogue).
uv run python src/shaky_foundations/scripts/eclipse_scan.py configs/shaky_foundations/eclipse_scan_v2.yaml "$@"
uv run python src/shaky_foundations/scripts/eclipse_scan.py configs/shaky_foundations/eclipse_scan_v3.yaml "$@"
