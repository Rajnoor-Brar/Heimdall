#!/usr/bin/env bash
# M2 (round 63 PM2): a Run of the new staff on an emulated Slurm (tests/fake_slurm.py), left for a person to watch.
# Usage: tests/m2/slurm_demo.sh [NAME] [heimdall3 run options…]
#   NAME (default "slurm") is the folder under <forge>/scratch/v3/m2/ that holds the Run's every HEIMDALL_* root and
#   the fake Slurm's state; a fresh NAME is a fresh Run. The Demo work dir is copied, built, from the tests' scratch
#   (<forge>/scratch/v3/work, made by a test session) once; nothing is compiled here.
# Without options it runs Demo/jets pdf (a point a PDF) at 5,000 events a point, one thread a point (6 cores),
# foreman jobs of 6 CPUs, two at most, and waits.
# Add --detach to leave it running, then: framework/bin/heimdall runs -w <AER> (or framework/bin/heimdall, the app).
# Every command goes light (taskset -c 0-5, nice 10); it writes only under <forge>/scratch/v3/m2/.
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
forge=${HEIMDALL_FORGE:-${HIMINBJORG:-$HOME/Himinbjorg}/forge}
m2=$forge/scratch/v3/m2
name=${1:-slurm}
shift || true
root=$m2/$name
python=${PY3:-$HOME/Himinbjorg/base/.pixi/envs/default/bin/python}

if [ ! -d "$m2/work/build" ]; then
    [ -d "$forge/scratch/v3/work/build" ] || { echo "no built Demo work dir at $forge/scratch/v3/work: run a tests slow test first" >&2; exit 1; }
    mkdir -p "$m2"
    rsync -a "$forge/scratch/v3/work/" "$m2/work/"
fi
mkdir -p "$root"

export HEIMDALL_WORK=$m2/work
export HEIMDALL_RESULTS=$root/results HEIMDALL_RECORDS=$root/records HEIMDALL_CACHE=$root/cache
export HEIMDALL_REPORTS=$root/reports HEIMDALL_WORKDIRS=$root/workdirs.toml HEIMDALL_RUNS=$root/runs
unset HEIMDALL_CONFIGS HEIMDALL_CLUSTER_JOB

fake_env=$("$python" -c '
import json, sys
sys.path.insert(0, sys.argv[1])
import fake_slurm
from pathlib import Path
print(json.dumps(fake_slurm.install(Path(sys.argv[2]))))' "$here/tests" "$root/slurm")
export PATH=$("$python" -c 'import json,sys; print(json.loads(sys.argv[1])["PATH"])' "$fake_env")
export FAKE_SLURM=$("$python" -c 'import json,sys; print(json.loads(sys.argv[1])["FAKE_SLURM"])' "$fake_env")
export PY3=$python

cd "$m2/work"
args=("$@")
[ ${#args[@]} -gt 0 ] || args=(--wait)
exec taskset -c 0-5 nice -n 10 "$here/framework/bin/heimdall" run Demo/jets pdf \
    -D errand.events=5000 -D errand.threads=1 \
    -D 'slurm.time="01:00:00"' -D 'slurm.sizes=[6]' -D slurm.max_jobs=2 -D 'slurm.advertise="127.0.0.1"' \
    --with slurm "${args[@]}"
