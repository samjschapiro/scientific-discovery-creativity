#!/bin/bash
#SBATCH --job-name=sdc_snap2025
#SBATCH --account=pi-jevans
#SBATCH --partition=jevans
#SBATCH --time=12:00:00
#SBATCH --cpus-per-task=32
#SBATCH --mem=256G
#SBATCH --output=extract_snapshot_2025_%j.log
/scratch/midway3/$USER/sdc_tagger/venv/bin/python extract_snapshot_2025.py
