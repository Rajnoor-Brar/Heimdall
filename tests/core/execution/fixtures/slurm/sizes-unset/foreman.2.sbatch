#!/bin/bash
# Demo/jets/single: a foreman of 2 CPUs: written by heimdall run --with slurm (design 31 · 01).
#SBATCH --job-name=heimdall-0f1e2d3c-f2
#SBATCH --output=<RECORD>/logs/001/staff/foreman-2-%j.std
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --time=02:00:00
#SBATCH --partition=day

export HIMINBJORG=<HIMINBJORG>
source <HEIMDALL>/gjallarhorn.sh
set -eo pipefail
export HEIMDALL_WORK=<WORK>
cd <WORK>
echo "heimdall slurm: Demo/jets/single: a foreman of 2 CPUs (job ${SLURM_JOB_ID:-?}, ${SLURM_CPUS_PER_TASK:-?} CPUs) on $(hostname)"
exec <HEIMDALL>/framework/bin/heimdall staff foreman Demo/jets/single --job "$SLURM_JOB_ID" --cores 2 --slots 1 --runs '{"lease": 60}' "$@"
