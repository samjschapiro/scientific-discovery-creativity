#!/bin/bash
#SBATCH --job-name=sdc_sourati
#SBATCH --account=pi-jevans
#SBATCH --partition=jevans
#SBATCH --time=8:00:00
#SBATCH --cpus-per-task=32
#SBATCH --mem=1200G
#SBATCH --output=probe_sourati_%j.log
module load python/anaconda-2023.09
python probe_sourati.py
