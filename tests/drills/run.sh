#!/usr/bin/env bash
# The drills of the new staff on a Slurm (round 64 P7d1; tests/drills/drills.py says each).
#
#   tests/drills/run.sh <site> [drill …]    on the site's login node, from the twin of the fixture work, its [slurm]
#                                            partition the site's; venv3 made there (env/overhaul.sh)
#   tests/drills/run.sh emulated [drill …]  here, over tests/fake_slurm.py, in <Himinbjorg>/forge/scratch/v3/drills/
#                                            and the scratch work tests builds (forge/scratch/v3/work)
#
# One line a drill goes to forge/drills/report.md (in this checkout): what was done, what was seen, pass or fail,
# the Run's AER. It exits 0 only when every drill passed.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
site="${1:?usage: run.sh <site>|emulated [drill …]}"
shift
himinbjorg="${HIMINBJORG:-$HOME/Himinbjorg}"
if [[ -z "${PY3:-}" ]]; then                     # venv3 where the base has not got Heimdall's packages yet
    PY3="$himinbjorg/venv3/bin/python"
    [[ -x "$PY3" ]] || PY3="$himinbjorg/base/.pixi/envs/default/bin/python"
fi
export PY3
advertise=()
if [[ "$site" == emulated ]]; then
    scratch="$himinbjorg/forge/scratch/v3/drills"
    rm -rf "$scratch/roots" "$scratch/slurm"
    mkdir -p "$scratch/roots"
    eval "$("$PY3" -c "import sys; sys.path.insert(0, '$repo/tests'); import fake_slurm, pathlib, shlex
env = fake_slurm.install(pathlib.Path('$scratch/slurm'))
print('\n'.join(f'export {k}={shlex.quote(v)}' for k, v in env.items()))")"
    for root in records results cache reports; do
        export "HEIMDALL_${root^^}=$scratch/roots/$root"
    done
    cd "$himinbjorg/forge/scratch/v3/work"
    advertise=(--advertise 127.0.0.1)
fi
exec taskset -c 0-5 nice -n 10 "$PY3" "$here/drills.py" "$site" "$@" "${advertise[@]}" --report "$repo/forge/drills/report.md"
