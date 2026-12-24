#!/bin/bash
#SBATCH --job-name=sdc_a4s_access
#SBATCH --account=pi-jevans
#SBATCH --partition=jevans
#SBATCH --time=36:00:00
#SBATCH --cpus-per-task=32
#SBATCH --mem=1150G
#SBATCH --output=a4s_accessibility_%j.log
/scratch/midway3/$USER/sdc_tagger/venv/bin/python a4s_accessibility.py
