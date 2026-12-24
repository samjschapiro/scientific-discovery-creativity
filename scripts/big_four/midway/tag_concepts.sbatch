#!/bin/bash
#SBATCH --job-name=sdc_tag
#SBATCH --account=pi-jevans
#SBATCH --partition=jevans
#SBATCH --time=4:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --output=tag_concepts_%j.log
# Usage: sbatch tag_concepts.sbatch input.parquet output.parquet
/scratch/midway3/$USER/sdc_tagger/venv/bin/python tag_concepts.py "$1" "$2"
