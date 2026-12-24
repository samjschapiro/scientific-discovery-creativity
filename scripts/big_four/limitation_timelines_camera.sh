#!/bin/bash
# Camera-ready one-row version of the limitation timelines (Transformer, VGG).
uv run python src/big_four/scripts/limitation_timelines.py configs/big_four/limitation_timelines_camera.yaml "$@"
