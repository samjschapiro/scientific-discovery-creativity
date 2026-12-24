#!/bin/bash
#SBATCH --job-name=sdc_reuse_emb
#SBATCH --account=pi-jevans
#SBATCH --partition=jevans-gpu
#SBATCH --gres=gpu:1
#SBATCH --time=24:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --array=0-3
#SBATCH --output=embed_reuse_units_%A_%a.log
module load python/anaconda-2023.09
export HF_HOME=/scratch/midway3/$USER/hf HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=true
python embed_reuse_units.py $SLURM_ARRAY_TASK_ID 4
