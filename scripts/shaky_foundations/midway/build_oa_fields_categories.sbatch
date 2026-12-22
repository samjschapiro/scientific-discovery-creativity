#!/bin/bash
#SBATCH --job-name=sdc_oa_cat
#SBATCH --account=pi-jevans
#SBATCH --partition=jevans
#SBATCH --time=2:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=240G
#SBATCH --output=build_oa_fields_categories_%j.log
module load python/anaconda-2023.09
python build_oa_fields_categories.py
