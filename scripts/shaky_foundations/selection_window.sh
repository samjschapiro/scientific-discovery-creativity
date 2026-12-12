#!/bin/bash
# 5-year vs 10-year selection window for papers up to 2015 (delayed uptake vs thin corpus).
uv run python src/shaky_foundations/scripts/selection_window.py configs/shaky_foundations/selection_window.yaml "$@"
