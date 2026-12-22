#!/bin/bash
# Demo/jets/single: overseer: written by heimdall run --with slurm (design 31 · 01).
#SBATCH --job-name=heimdall-0f1e2d3c
#SBATCH --output=<RECORD>/logs/001/staff/overseer-%j.std
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --time=02:00:00
#SBATCH --partition=day
#SBATCH --dependency=singleton
#SBATCH --requeue
#SBATCH --signal=B:USR1@300

export HIMINBJORG=<HIMINBJORG>
source <HEIMDALL>/gjallarhorn.sh
set -eo pipefail
export HEIMDALL_WORK=<WORK>
cd <WORK>
echo "heimdall slurm: Demo/jets/single: overseer (job ${SLURM_JOB_ID:-?}, ${SLURM_CPUS_PER_TASK:-?} CPUs) on $(hostname)"
exec <HEIMDALL>/framework/bin/heimdall staff overseer Demo/jets/single --attempt 1 --runs '{"lease": 60}'
