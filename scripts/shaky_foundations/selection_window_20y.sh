#!/bin/bash
# 5-year vs 20-year selection window for papers up to 2005 (delayed uptake vs thin corpus).
uv run python src/shaky_foundations/scripts/selection_window.py configs/shaky_foundations/selection_window_20y.yaml "$@"
