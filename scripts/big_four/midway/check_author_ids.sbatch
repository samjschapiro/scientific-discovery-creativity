#!/bin/bash
#SBATCH --job-name=sdc_check_author_ids
#SBATCH --account=pi-jevans
#SBATCH --partition=jevans
#SBATCH --time=8:00:00
#SBATCH --cpus-per-task=32
#SBATCH --mem=450G
#SBATCH --output=check_author_ids_%j.log
/scratch/midway3/$USER/sdc_tagger/venv/bin/python check_author_ids.py
