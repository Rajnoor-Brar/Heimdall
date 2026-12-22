#!/usr/bin/env bash
# The drills of the new staff on a Slurm (round 64 P7d1; tests/drills/drills.py says each).
#
#   tests/drills/run.sh <site> [drill …] [--wait SECONDS]
#                                            on the site's login node, from a copy of the fixture work in this checkout's
#                                            forge/drills/<site>/work, its [slurm] the site's; venv3 made there first
#                                            (env/overhaul.sh)
#   SHIM=~/bin/heimdall tests/drills/run.sh <site> …
#                                            the same inside the image that shim names, this checkout over its Heimdall;
#                                            venv-image made there first (env/overhaul.sh, by the shim)
#   tests/drills/run.sh emulated [drill …]  here, over tests/fake_slurm.py, in <Himinbjorg>/forge/scratch/v3/drills/
#                                            and the scratch work tests builds (forge/scratch/v3/work)
#
# One line a drill goes to a report (forge/drills/report.md in this checkout; a site's, <its work>/report.md): what was
# done, what was seen, pass or fail, the Run's AER. It exits 0 only when every drill passed.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
site="${1:?usage: run.sh <site>|emulated [drill …]}"
shift
himinbjorg="${HIMINBJORG:-$HOME/Himinbjorg}"
image="${HIMINBJORG_IMAGE:-}"
work="$repo/forge/drills/$site/work"
if [[ "$site" != emulated && -z "$image" && ! -d "$work" ]]; then
    mkdir -p "${work%/*}"
    cp -r "$repo/tests/fixtures/work" "$work"
fi
if [[ -n "${SHIM:-}" && -z "$image" ]]; then     # the rest of this script, in the image, from the work dir
    cd "$work"
    HEIMDALL_DEV="$repo" exec "$SHIM" --raw bash /opt/heimdall/tests/drills/run.sh "$site" "$@"
fi
if [[ -z "${PY3:-}" ]]; then                     # the venv where the base has not got Heimdall's packages yet
    venv=venv3
    [[ -n "$image" ]] && venv=venv-image
    PY3="$himinbjorg/$venv/bin/python"
    [[ -x "$PY3" ]] || PY3="${image:-$himinbjorg}/base/.pixi/envs/default/bin/python"
fi
export PY3
light=(nice -n 10)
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
    light=(taskset -c 0-5 nice -n 10)
    more=(--advertise 127.0.0.1 --report "$repo/forge/drills/report.md")
else                                             # nothing outside the work dir is written: its registry is its own too
    if [[ -n "$image" ]]; then work="${HEIMDALL_WORK:?run this by SHIM=, from the checkout}"; fi
    for old in records results cache; do         # a drill's Run is new each time
        if [[ -d "$work/$old" ]]; then mkdir -p "$work/before"; mv "$work/$old" "$work/before/$old.$(date +%s)"; fi
    done
    mkdir -p "$work/registry/runs"
    export HEIMDALL_WORK="$work" HEIMDALL_WORKDIRS="$work/registry/workdirs.toml" HEIMDALL_RUNS="$work/registry/runs"
    unset HEIMDALL_CONFIGS HEIMDALL_RECORDS HEIMDALL_RESULTS HEIMDALL_CACHE HEIMDALL_REPORTS
    cd "$work"
    if [[ -z "$image" ]]; then set +eu; source "$repo/gjallarhorn.sh" >/dev/null; set -eu; fi
    "${light[@]}" make --no-print-directory -j2 all
    more=(--report "$work/report.md")
fi
exec "${light[@]}" "$PY3" "$here/drills.py" "$site" "$@" "${more[@]}"
