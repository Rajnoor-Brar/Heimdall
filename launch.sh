#!/usr/bin/env bash
# launch.sh — Heimdall's environment from any shell (zsh, fish, bash; Linux and macOS): `gjallarhorn`.
#
#   ~/Github/Heimdall/launch.sh                              an interactive bash with gjallarhorn.sh loaded
#   ~/Github/Heimdall/launch.sh --gjallarhorn [title]        the same, in the work dir of that title (zsh's
#                                                            gjallarhorn, which Heimdall writes into ~/.zshrc)
#   ~/Github/Heimdall/launch.sh heimdall run Starter/starter one command in that environment
#   ~/Github/Heimdall/launch.sh --image <name> [--dev] [--gjallarhorn [title] | command…]
#                                                            the same in an Apptainer image (heimdall u-env image)
#   apptainer run <image>.sif --install-shim <dir> [--dev CHECKOUT] [--shell]
#                                                            <dir>/heimdall: a host's heimdall through that image
#
# The environment (gjallarhorn.sh, env/heimdall_env.sh) is bash. In a bash already, `source gjallarhorn.sh` loads
# it into that shell itself instead. On macOS this runs the base's bash, or Homebrew's (the system's is 3.2).

set -euo pipefail
# Inside an image (its %runscript): write the shim, a host's `heimdall` that runs this image (design 19 P3 step 5)
if [ "${1-}" = --install-shim ]; then
    usage="--install-shim takes a folder: apptainer run <image>.sif --install-shim ~/bin [--dev CHECKOUT] [--shell]"
    [ $# -ge 2 ] || { echo "$usage" >&2; exit 2; }
    dir=$2 dev="" rc=0
    shift 2
    while [ $# -gt 0 ]; do                      # --dev: a checkout over the image's Heimdall (round 48)
        case $1 in
            --dev)   [ $# -ge 2 ] && [ -f "$2/launch.sh" ] || { echo "--dev: no Heimdall checkout in ${2-}" >&2; exit 2; }
                     dev=$(cd "$2" && pwd); shift 2 ;;
            --shell) rc=1; shift ;;
            *)       echo "$usage" >&2; exit 2 ;;
        esac
    done
    sif=${APPTAINER_CONTAINER:-${SINGULARITY_CONTAINER:-}}
    [ -n "$sif" ] || { echo "--install-shim is the image's: apptainer run <image>.sif --install-shim $dir" >&2; exit 2; }
    mkdir -p "$dir" && dir=$(cd "$dir" && pwd)
    revision=$(sed -n 's/.*"heimdall.revision": *"\([^"]*\)".*/\1/p' /.singularity.d/labels.json 2>/dev/null | head -1) || true
    sed "s|@SIF@|$(readlink -f "$sif")|; s|@REVISION@|${revision:-unknown}|; s|@DEV@|$dev|" \
        "$(dirname "${BASH_SOURCE[0]}")/recipes/platforms/container/shim.sh" > "$dir/heimdall"
    chmod 755 "$dir/heimdall"
    echo "wrote $dir/heimdall: heimdall through $sif${dev:+, its Heimdall the checkout $dev} (put $dir on PATH)"
    if [ "$rc" = 1 ]; then                      # gjallarhorn in ~/.bashrc, ~/.zshrc: an image host's (round 48)
        state=${HIMINBJORG-}
        { [ -z "$state" ] || [ "$state" = "${HIMINBJORG_IMAGE-}" ]; } && state=$HOME/Himinbjorg    # the host's root
        py=python3
        [ -x "${HIMINBJORG_IMAGE-}/base/.pixi/envs/default/bin/python" ] && py=$HIMINBJORG_IMAGE/base/.pixi/envs/default/bin/python
        "$py" "$(dirname "${BASH_SOURCE[0]}")/framework/core/offices/shell.py" image "$state" "$dir/heimdall" || exit 1
    fi
    exit 0
fi
shell=0 image="" dev=0 title=""
while [ $# -gt 0 ]; do
    case "$1" in
        --gjallarhorn) shell=1; shift ;;
        --image) [ $# -ge 2 ] || { echo "--image takes an image: a name of <Himinbjorg>/images, or a .sif" >&2; exit 2; }
                 image=$2; shift 2 ;;
        --dev)   dev=1; shift ;;
        *)       break ;;
    esac
done
if [ "$shell" = 1 ]; then
    [ $# -le 1 ] || { echo "gjallarhorn takes one work dir's title (heimdall utils recognise --list)" >&2; exit 2; }
    title=${1-}
    set --
fi
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
setup=$here/gjallarhorn.sh
if [ -z "${HIMINBJORG-}" ] && [ -n "${HEIMDALL_MACHINE-}" ]; then
    echo "launch: HEIMDALL_MACHINE is now HIMINBJORG; the old name is no longer read: export HIMINBJORG=... (an old rc block: bifrost --shell install rewrites it)" >&2
    exit 2
fi
machine=${HIMINBJORG:-~/Himinbjorg}

# An Apptainer image (V150): its Heimdall and stack, the work dir bound at its own path; a clean environment,
# so this shell's paths never reach it. --dev binds this checkout over the image's /opt/heimdall.
if [ -n "$image" ]; then
    runtime=$(command -v apptainer || command -v singularity) || {
        echo "no apptainer (or singularity) on PATH: the system's (apt install apptainer; module load apptainer)" >&2; exit 127; }
    case "$image" in */*|*.sif) sif=$image ;; *) sif=$machine/images/$image.sif ;; esac
    [ -f "$sif" ] || { echo "no image $sif (heimdall u-env image lists them; heimdall u-env image build makes one)" >&2; exit 1; }
    where=$PWD
    if [ -n "$title" ]; then where=$("$here/framework/bin/heimdall" utils recognise --path "$title") || exit 1; fi
    binds=(--bind "$where")
    [ "$dev" = 1 ] && binds+=(--bind "$here:/opt/heimdall")
    exec "$runtime" exec --cleanenv "${binds[@]}" --pwd "$where" "$sif" /opt/heimdall/launch.sh "$@"
fi
if [ ! -d "${HIMINBJORG_IMAGE:-$machine}/stack" ]; then                # inside an image, its own (design 19 P3)
    if [ -e "$here/stack" ] || [ -e "$here/env/venv" ]; then     # a checkout that still holds its stack
        echo "the stack is still in $here: adopt it into $machine once (nothing rebuilt):" >&2
        echo "  python3 $here/recipes/engine/machine.py adopt" >&2
    elif [ "$(uname -s)" = Darwin ]; then
        echo "no stack in $machine: build it first ($here/install.sh)" >&2
    else
        echo "no stack in $machine: build it first (python3 $here/recipes/engine/build_stack.py)" >&2
    fi
    exit 1
fi

bash=$(command -v bash)
if [ "$(uname -s)" = Darwin ]; then                           # macOS's own bash is 3.2: the base's, else Homebrew's
    bash=$machine/base/.pixi/envs/default/bin/bash
    if [ ! -x "$bash" ]; then
        if ! command -v brew >/dev/null; then
            for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)" && break; done
        fi
        command -v brew >/dev/null || { echo "no bash 4 or newer: no base in $machine, and no Homebrew (doc:platforms)" >&2; exit 1; }
        eval "$(brew shellenv)"
        bash=$HOMEBREW_PREFIX/bin/bash
        [ -x "$bash" ] || { echo "no Homebrew bash: brew install bash" >&2; exit 1; }
    fi
fi

if [ $# -eq 0 ]; then                                         # a shell: your ~/.bashrc, then the stack
    exec "$bash" --rcfile <(printf '[ -f ~/.bashrc ] && source ~/.bashrc\nsource %q %q\n' "$setup" "$title") -i
fi
# one command; "" so that the command's own words are not taken for a work dir's title
exec "$bash" -c 'source "$0" "" >/dev/null && exec "$@"' "$setup" "$@"
