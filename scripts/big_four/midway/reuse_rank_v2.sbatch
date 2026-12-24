#!/bin/bash
#SBATCH --job-name=sdc_reuse_rank2
#SBATCH --account=pi-jevans
#SBATCH --partition=jevans
#SBATCH --time=12:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=300G
#SBATCH --output=reuse_rank_v2_%j.log
module load python/anaconda-2023.09
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python reuse_rank_v2.py
