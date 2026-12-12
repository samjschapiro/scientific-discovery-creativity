#!/bin/bash
#SBATCH --job-name=sdc_oa_cs
#SBATCH --account=pi-jevans
#SBATCH --partition=jevans
#SBATCH --time=12:00:00
#SBATCH --cpus-per-task=32
#SBATCH --mem=1300G
#SBATCH --output=build_oa_cs_%j.log
module load python/anaconda-2023.09
python build_oa_cs.py
