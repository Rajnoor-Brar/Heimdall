#!/bin/bash
# Demo/jets/single: a foreman of 8 CPUs: written by heimdall run --with slurm (design 31 · 01).
#SBATCH --job-name=heimdall-0f1e2d3c-f8
#SBATCH --output=<RECORD>/logs/001/staff/foreman-8-%j.std
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --time=04:00:00
#SBATCH --partition=day
#SBATCH --account=gen
#SBATCH --signal=B:USR1@1800

module load gcc
export HIMINBJORG=<HIMINBJORG>
source <HEIMDALL>/gjallarhorn.sh
set -eo pipefail
export HEIMDALL_WORK=<WORK>
cd <WORK>
echo "heimdall slurm: Demo/jets/single: a foreman of 8 CPUs (job ${SLURM_JOB_ID:-?}, ${SLURM_CPUS_PER_TASK:-?} CPUs) on $(hostname)"
exec <HEIMDALL>/framework/bin/heimdall staff foreman Demo/jets/single --job "$SLURM_JOB_ID" --cores 8 --slots 6 --runs '{"lease": 60}' --stop-before 1800 "$@"
