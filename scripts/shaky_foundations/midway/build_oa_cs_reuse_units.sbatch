#!/bin/bash
#SBATCH --job-name=sdc_reuse_units
#SBATCH --account=pi-jevans
#SBATCH --partition=jevans
#SBATCH --time=12:00:00
#SBATCH --cpus-per-task=32
#SBATCH --mem=700G
#SBATCH --output=build_oa_cs_reuse_units_%j.log
module load python/anaconda-2023.09
python build_oa_cs_reuse_units.py
