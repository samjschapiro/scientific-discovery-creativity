#!/bin/bash
#SBATCH --job-name=sdc_sourati
#SBATCH --account=pi-jevans
#SBATCH --partition=jevans
#SBATCH --time=48:00:00
#SBATCH --cpus-per-task=32
#SBATCH --mem=1250G
#SBATCH --output=build_oa_fields_sourati_%j.log
module load python/anaconda-2023.09
python build_oa_fields_sourati.py
