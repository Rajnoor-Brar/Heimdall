#!/bin/bash
# heimdall through an Apptainer (or SingularityCE) image, on a host with no stack of its own (design 19 P3 steps 4–6):
# written by `apptainer run <image>.sif --install-shim <dir>` as <dir>/heimdall. Every command reads as a native one.
#
#   heimdall <command…>          Heimdall's command, in the image, in this folder
#   heimdall --raw <argv…>       any program in the image, with Heimdall's environment loaded (a probe's node side)
#   heimdall --raw --gjallarhorn an interactive shell in the image, its stack loaded (an image host's gjallarhorn)
#
# Binds, one rule: the host's Himinbjorg (the state root: runs, machine.toml, forge), this folder, the work dir found
# upward from it, the relay's folder, each of $HEIMDALL_BINDS (colon-separated), and <work>/build-images/<revision> as
# <work>/build. A Heimdall checkout ($HEIMDALL_DEV, else the one --install-shim's --dev named) is bound over the
# image's /opt/heimdall: its code on the image's stack and apps (round 48). The environment is clean: only
# Heimdall's variables, Slurm's and the terminal's go in. Slurm stays on the host: while the command runs, this script
# serves a relay (a private folder) through which the image asks for sbatch, squeue, sacct, scancel, sinfo or
# scontrol, and nothing else (V583).
set -uo pipefail
sif=${HEIMDALL_IMAGE:-@SIF@}
[ -f "$sif" ] || { echo "heimdall: no image $sif (this shim names it; HEIMDALL_IMAGE overrides)" >&2; exit 1; }
if ! runtime=$(command -v apptainer || command -v singularity); then     # a cluster's: a module (param)
    if ! type module >/dev/null 2>&1; then
        for init in /etc/profile.d/modules.sh /usr/share/lmod/lmod/init/bash /etc/profile.d/lmod.sh; do
            [ -f "$init" ] && source "$init" >/dev/null 2>&1 && break
        done
    fi
    module load apptainer >/dev/null 2>&1 || module load singularity >/dev/null 2>&1
    runtime=$(command -v apptainer || command -v singularity) || {
        echo "heimdall: no apptainer or singularity here, nor a module of either" >&2; exit 127; }
fi
raw=0
[ "${1-}" = --raw ] && { raw=1; shift; }

if [ -z "${HIMINBJORG-}" ] && [ -n "${HEIMDALL_MACHINE-}" ]; then
    echo "shim: HEIMDALL_MACHINE is now HIMINBJORG; the old name is no longer read: export HIMINBJORG=... (an old rc block: bifrost --shell install rewrites it)" >&2
    exit 2
fi
state=${HIMINBJORG:-$HOME/Himinbjorg}
mkdir -p "$state" || exit 1
work=${HEIMDALL_WORK-}
if [ -z "$work" ]; then
    d=$PWD
    while [ "$d" != / ] && [ -n "$d" ]; do [ -f "$d/heimdall.toml" ] && { work=$d; break; }; d=$(dirname "$d"); done
fi
dev=${HEIMDALL_DEV-@DEV@}
if [ -n "$dev" ] && [ ! -f "$dev/launch.sh" ]; then
    echo "heimdall: no Heimdall checkout in $dev (HEIMDALL_DEV, or the shim's --dev)" >&2; exit 1
fi
relay=$(mktemp -d "${TMPDIR:-/tmp}/heimdall-relay.XXXXXX") || exit 1

binds=()
declare -A seen=()
IFS=: read -r -a more <<< "${HEIMDALL_BINDS-}"
for b in "$state" "$PWD" "$work" "$relay" ${more[@]+"${more[@]}"}; do      # bash 4.2: an empty array, guarded
    [ -n "$b" ] && [ -e "$b" ] && [ -z "${seen[$b]-}" ] && { seen[$b]=1; binds+=(--bind "$b"); }
done
[ -n "$dev" ] && binds+=(--bind "$dev:/opt/heimdall")
# The work dir's compiled code is the image's own: <work>/build-images/<its revision>/ seen as <work>/build in it, so
# a tool's {work}/build/… reads as natively and the host's build/ is never mixed with it
if [ -n "$work" ]; then
    if [ "$sif" = "@SIF@" ]; then revision=@REVISION@
    else revision=$("$runtime" inspect --labels "$sif" 2>/dev/null | sed -n 's/^heimdall.revision: *//p'); fi
    own=$work/build-images/${revision:-unknown}
    mkdir -p "$own" "$work/build" && binds+=(--bind "$own:$work/build")
fi

# What goes in: a clean environment but these (Apptainer's and Singularity's prefix both, for any version)
pass() { export "APPTAINERENV_$1=$2" "SINGULARITYENV_$1=$2"; }
pass HIMINBJORG "$state"
pass HEIMDALL_IMAGE "$sif"
pass HEIMDALL_SHIM "$(readlink -f "${BASH_SOURCE[0]}")"
pass HEIMDALL_RELAY "$relay"
[ -n "$work" ] && pass HEIMDALL_WORK "$work"
if [ -n "$dev" ]; then                      # the image has no git: the checkout's revision, read here, for the record
    pass HEIMDALL_DEV "$dev"
    rev=$(cd "$dev" && git rev-parse HEAD 2>/dev/null) || rev=unknown           # git 1.8 (param's) has no -C
    [ -n "$(cd "$dev" && git status --porcelain --untracked-files=no 2>/dev/null)" ] && rev=$rev+dirty
    pass HEIMDALL_DEV_REVISION "$rev"
fi
for var in $(compgen -e); do
    case $var in
        HEIMDALL|HEIMDALL_INSTALL|HEIMDALL_APPS|HEIMDALL_FORGE|HEIMDALL_BASE|HEIMDALL_VENV|HEIMDALL_STACK|\
        HEIMDALL_ENV_LOADED|HEIMDALL_MACHINE|HEIMDALL_IMAGE|HEIMDALL_SHIM|HEIMDALL_RELAY|HEIMDALL_WORK|HEIMDALL_BINDS|\
        HEIMDALL_DEV|HEIMDALL_DEV_REVISION) ;;
        HEIMDALL_*|SLURM_*|TERM|LANG|LC_*|USER|LOGNAME|TZ|COLUMNS) pass "$var" "${!var}" ;;
    esac
done

serve() {                                  # the host's side: one request at a time, Slurm's commands only
    local req id a
    while :; do
        for req in "$relay"/*.req; do
            [ -e "$req" ] || continue
            id=${req%.req}
            local argv=()
            while IFS= read -r -d '' a; do argv+=("$a"); done < "$req"
            rm -f "$req"
            case ${argv[0]-} in
                sbatch|squeue|sacct|scancel|sinfo|scontrol)
                    "${argv[@]}" > "$id.out" 2> "$id.err" < /dev/null; echo $? > "$id.part" ;;
                which)
                    command -v "${argv[1]-}" > "$id.out" 2> "$id.err"; echo $? > "$id.part" ;;
                *)
                    : > "$id.out"; echo "the relay runs Slurm's commands only, not '${argv[0]-}'" > "$id.err"
                    echo 126 > "$id.part" ;;
            esac
            mv "$id.part" "$id.rc"
        done
        sleep 0.1
    done
}
serve &
server=$!
trap 'kill "$server" 2>/dev/null; rm -rf "$relay"' EXIT

if [ "$raw" = 1 ]; then inner=(/opt/heimdall/launch.sh "$@"); else inner=(/opt/heimdall/launch.sh heimdall "$@"); fi
exec 3<&0                                  # the terminal stays the command's (a background job's would be /dev/null)
"$runtime" exec --cleanenv "${binds[@]}" --pwd "$PWD" "$sif" "${inner[@]}" <&3 &
child=$!
trap 'kill -USR1 "$child" 2>/dev/null' USR1          # [slurm] stop_before's signal, to the run
trap 'kill -TERM "$child" 2>/dev/null' TERM INT
while :; do
    wait "$child"
    rc=$?
    kill -0 "$child" 2>/dev/null || break
done
exit "$rc"
