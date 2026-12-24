#!/bin/bash
# Submit the reuse effective-rank chain on Midway3 (run from ~/sdc_tmp/oa_cs): units (CPU) -> embed (4 GPUs) -> rank (CPU).
set -e
a=$(sbatch --parsable build_oa_cs_reuse_units.sbatch)
b=$(sbatch --parsable --dependency=afterok:$a embed_reuse_units.sbatch)
c=$(sbatch --parsable --dependency=afterok:$b reuse_rank.sbatch)
echo "units $a  embed $b  rank $c"
