#!/bin/bash
#SBATCH --job-name=sdc_sources
#SBATCH --account=pi-jevans
#SBATCH --partition=jevans
#SBATCH --time=4:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=256G
#SBATCH --output=lookup_sources_%j.log
module load python/anaconda-2023.09
python lookup_sources.py
