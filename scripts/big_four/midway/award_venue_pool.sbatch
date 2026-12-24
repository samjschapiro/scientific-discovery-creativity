#!/bin/bash
#SBATCH --job-name=sdc_lookup
#SBATCH --account=pi-jevans
#SBATCH --partition=jevans
#SBATCH --time=6:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=500G
#SBATCH --output=award_venue_pool_%j.log
module load python/anaconda-2023.09
python award_venue_pool.py
