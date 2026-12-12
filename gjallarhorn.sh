#!/bin/bash
# gjallarhorn.sh — Heimdall's environment: source it once per session, in bash. Tracked; it finds its own
# folder, so a clone anywhere works (doc:layout).
#
#   source gjallarhorn.sh               the default stack, in Himinbjorg ($HIMINBJORG, ~/Himinbjorg)
#   source gjallarhorn.sh <title>       and then cd to the work dir recorded under that title (heimdall
#                                       recognise); `gjallarhorn [title]`, the shell function Heimdall's
#                                       build writes into ~/.bashrc and ~/.zshrc, is this (bifrost --shell)
#   source <machine>/stacks/<toolkit>/gjallarhorn.sh
#                                       an isolated toolkit's stack (doc:stack), which asks for it
#                                       through HEIMDALL_STACK_REQUEST; the other stack is taken out first
#   launch.sh                           the same from any shell (zsh included): a bash with this loaded
#
# The checkout ($HEIMDALL) holds what git has; everything this machine built (the base, the stack,
# Heimdall's apps, downloads, builds) is in Himinbjorg.

# bash only: any other shell is turned away here, before anything is changed
if [ -z "${BASH_VERSION-}" ]; then
    echo "Heimdall's environment needs bash, and this shell is not bash: run launch.sh (beside this gjallarhorn.sh) from any shell, or start bash and source gjallarhorn.sh there" >&2
    return 1 2>/dev/null || exit 1
fi

export HEIMDALL=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
_heimdall_default=~/Himinbjorg                                        # (~ is found without $HOME too)
if [ -z "${HIMINBJORG-}" ] && [ -n "${HEIMDALL_MACHINE-}" ]; then   # its old name (an rc block of before round 46)
    HIMINBJORG=$HEIMDALL_MACHINE
    [[ $- == *i* ]] && echo "HEIMDALL_MACHINE is now HIMINBJORG (the old name is read until 2027-01-01): export HIMINBJORG" >&2
fi
export HIMINBJORG=${HIMINBJORG:-$_heimdall_default}
[ -n "${HEIMDALL_MACHINE-}" ] || _HEIMDALL_OLD_NAME_OURS=1          # quit takes it out again
export HEIMDALL_MACHINE=$HIMINBJORG                                  # the old name too, for a child of an older script
unset _heimdall_default
export HEIMDALL_STACK=${HEIMDALL_STACK_REQUEST-}
unset HEIMDALL_STACK_REQUEST
if [ ! -d "$HIMINBJORG" ]; then
    if [ -e "$HEIMDALL/stack" ] || [ -e "$HEIMDALL/env/venv" ]; then        # a checkout that still holds its stack
        echo "Heimdall's Himinbjorg is now $HIMINBJORG: this machine's stack is still in $HEIMDALL." >&2
        echo "Adopt it once (links and moves only, nothing rebuilt): python3 $HEIMDALL/recipes/machine.py adopt" >&2
    else
        echo "no Himinbjorg at $HIMINBJORG: build the stack first (python3 $HEIMDALL/recipes/build_stack.py)," >&2
        echo "or set HIMINBJORG to where it is" >&2
    fi
    return 1 2>/dev/null || exit 1
fi
# What runs is the program root: an image's own Himinbjorg ($HIMINBJORG_IMAGE, read-only), else Himinbjorg; what is
# kept (runs, machine.toml, forge/) is always $HIMINBJORG's, the host's (design 19 P3 step 3).
_heimdall_program=${HIMINBJORG_IMAGE:-$HIMINBJORG}
if [ -n "$HEIMDALL_STACK" ]; then
    _heimdall_base=$_heimdall_program/stacks/$HEIMDALL_STACK
    if [ ! -d "$_heimdall_base/stack" ]; then
        echo "no stack '$HEIMDALL_STACK' in $_heimdall_program/stacks: build it (doc:stack)" >&2
        unset _heimdall_base
        return 1 2>/dev/null || exit 1
    fi
else
    unset HEIMDALL_STACK
    _heimdall_base=$_heimdall_program
fi
export HEIMDALL_INSTALL=$_heimdall_base/stack HEIMDALL_APPS=$_heimdall_base/apps HEIMDALL_FORGE=$_heimdall_base/forge
[ -n "${HIMINBJORG_IMAGE-}" ] && export HEIMDALL_FORGE=$HIMINBJORG/forge     # builds and scratch: writable, the host's
if [ ! -f "$_heimdall_base/base/activate.sh" ]; then   # the conda base (doc:base) is the Python environment too
    if [ -d "$_heimdall_base/venv" ]; then
        echo "$_heimdall_base has a venv/ and no base/: base = \"system\" is retired, Heimdall runs on its conda base." >&2
    else
        echo "no base in $_heimdall_base: the stack's build makes it first." >&2
    fi
    echo "Make it: python3 $HEIMDALL/recipes/build_stack.py --base" >&2
    unset _heimdall_base _heimdall_program
    return 1 2>/dev/null || exit 1
fi
export HEIMDALL_BASE=$_heimdall_base/base/.pixi/envs/default
export HEIMDALL_VENV=$HEIMDALL_BASE                    # (the name of its Python environment, read by the tools)
unset _heimdall_base _heimdall_program
source "$HEIMDALL/env/heimdall_env.sh"                  # the base, the paths, the helpers; then machine.sh
# A title: go to the work dir recorded under it (an unknown one is said, and the environment stays loaded)
if [ -n "${1-}" ]; then
    _heimdall_where=$(command heimdall utils recognise --path "$1") && cd "$_heimdall_where" || {
        unset _heimdall_where; return 1 2>/dev/null || exit 1; }
    unset _heimdall_where
fi
return 0 2>/dev/null || true
