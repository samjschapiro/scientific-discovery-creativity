#!/bin/bash
#SBATCH --job-name=sdc_a4s_new_pairs
#SBATCH --account=pi-jevans
#SBATCH --partition=jevans
#SBATCH --time=8:00:00
#SBATCH --cpus-per-task=32
#SBATCH --mem=450G
#SBATCH --output=a4s_new_pairs_%j.log
/scratch/midway3/$USER/sdc_tagger/venv/bin/python a4s_new_pairs.py
