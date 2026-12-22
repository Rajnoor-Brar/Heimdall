#!/bin/bash
# Demo/jets/single: stage post: written by heimdall run --with slurm (design 31 · 01).
#SBATCH --job-name=heimdall-0f1e2d3c-post
#SBATCH --output=<RECORD>/logs/001/staff/stage-post-%j.std
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --time=01:00:00
#SBATCH --partition=day
#SBATCH --account=gen

module load gcc
export HIMINBJORG=<HIMINBJORG>
source <HEIMDALL>/gjallarhorn.sh
set -eo pipefail
export HEIMDALL_WORK=<WORK>
cd <WORK>
echo "heimdall slurm: Demo/jets/single: stage post (job ${SLURM_JOB_ID:-?}, ${SLURM_CPUS_PER_TASK:-?} CPUs) on $(hostname)"
exec <HEIMDALL>/framework/bin/heimdall staff foreman Demo/jets/single --job "$SLURM_JOB_ID" --cores 2 --slots 1 --stage post --runs '{"lease": 60}' "$@"
