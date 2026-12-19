#!/bin/sh
# install.sh — install Heimdall's stack: find a Python, then recipes/engine/install.py asks where, what and how, and builds;
# here, or as a Slurm job. On macOS, a native shell with Xcode's command-line tools first.
#
#   ./install.sh [--module NAME]… [--slurm --time T [--partition P] [--account A] [--cpus N] [--sbatch ARGS]] [--] INSTALL_ARGS…
#
#   ./install.sh                                   # the questions, the summary, then build, dry run or save
#   ./install.sh --yes                             # the saved answers (machine.toml's [install]), no questions
#   ./install.sh --module python/3.11              # a site's module, when no Python on PATH will do
#   ./install.sh --slurm --time 23:00:00 --partition day --cpus 8 --sbatch "--exclude=n76"
#
# The Python, the first that is >= 3.9 (with tomli below 3.11), in order: $HEIMDALL_PYTHON; python3.14 … python3.9,
# then python3, on PATH; each --module loaded (`module`, from $MODULESHOME/init/sh when undefined), then PATH again;
# pixi's Python 3.12: Himinbjorg's own pixi (<Himinbjorg>/forge/pixi/) when a build set it up; else a throwaway in
# ~/.pixi, fetched as recipes/config/base.toml's [pixi] pins it (release, url, sha256), until the build sets pixi up in the
# Himinbjorg chosen and removes ~/.pixi (install.py's settle). Someone's own ~/.pixi is used: only its bin/ gains
# install.sh's heimdall-python, which the build removes.
# A site's modules only bootstrap: the stack is Heimdall's own (doc:stack).
#
# --slurm writes <Himinbjorg>/forge/install-<stamp>.sbatch and submits it: install.py --yes with the saved answers
# (<Himinbjorg>/machine.toml, or --answers FILE), the same Python, --cpus-per-task N (default 8); --time is required;
# never --mem. --sbatch's words go to sbatch as they are (--exclude=n76). Answer the questions first: ./install.sh, s.
# Inside the job, cores = 0 counts the job's CPUs (its affinity), so the build never runs more than N compilers.
# POSIX sh: a Mac's /bin/sh is not bash.

set -eu

repo=$(cd "$(dirname "$0")" && pwd)
say() { printf 'install: %s\n' "$*" >&2; }
die() { printf 'install: %s\n' "$*" >&2; exit 2; }
[ -z "${HIMINBJORG-}" ] && [ -n "${HEIMDALL_MACHINE-}" ] && die "HEIMDALL_MACHINE is now HIMINBJORG; the old name is no longer read: export HIMINBJORG=... (an old rc block: bifrost --shell install rewrites it)"
machine=${HIMINBJORG:-$HOME/Himinbjorg}

modules="" slurm=0 partition="" time="" account="" cpus=8 sbatch_args=""
while [ $# -gt 0 ]; do
    case $1 in
        --module) [ $# -ge 2 ] || die "--module takes a module's name"; modules="$modules $2"; shift 2 ;;
        --slurm) slurm=1; shift ;;
        --partition) [ $# -ge 2 ] || die "--partition takes a partition"; partition=$2; shift 2 ;;
        --time) [ $# -ge 2 ] || die "--time takes a limit, as sbatch does (23:00:00)"; time=$2; shift 2 ;;
        --account) [ $# -ge 2 ] || die "--account takes an account"; account=$2; shift 2 ;;
        --cpus) [ $# -ge 2 ] || die "--cpus takes a count"; cpus=$2; shift 2 ;;
        --sbatch) [ $# -ge 2 ] || die "--sbatch takes sbatch's words (\"--exclude=n76\")"; sbatch_args="$sbatch_args $2"; shift 2 ;;
        -h|--help) sed -n '2,24p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        --) shift; break ;;
        *) break ;;
    esac
done
case $cpus in ''|*[!0-9]*) die "--cpus takes a count, not '$cpus'" ;; esac
if [ "$slurm" = 0 ] && [ -n "$partition$time$account$sbatch_args" ]; then
    die "--partition, --time, --account and --sbatch go with --slurm"
fi
if [ "$slurm" = 1 ] && [ -z "$time" ]; then die "--slurm needs --time: a site's default limit is a surprise TIMEOUT"; fi

# ── macOS: a native shell, and Xcode's command-line tools (the SDK the base's clang compiles against) ──────────

if [ "$(uname -s)" = Darwin ]; then
    xcode-select -p >/dev/null 2>&1 || die "no Xcode command-line tools: run 'xcode-select --install'"
    if [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = 1 ] && [ "$(uname -m)" != arm64 ]; then
        die "this shell runs under Rosetta (x86_64) on an Apple Silicon Mac: open a native terminal"
    fi
fi
for arg in "$@"; do                                               # install.py's machine=… names Himinbjorg too
    case $arg in machine=*) machine=${arg#machine=} ;; esac
done

# ── the Python ──────────────────────────────────────────────────────────────────────────────────

python="" how=""
passes() {     # $1: a Python, by name or path; $2: how it was found. Sets python and how when it passes, else says why not.
    command -v "$1" >/dev/null 2>&1 || return 1
    version=$("$1" -c 'import sys; print("%d.%d.%d" % tuple(sys.version_info[:3]))' 2>/dev/null) \
        || { say "$1: does not run"; return 1; }
    if ! "$1" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
        say "$1: $version, below 3.9"; return 1
    fi
    if ! "$1" -c 'import sys
if sys.version_info < (3, 11):
    import tomli' 2>/dev/null; then
        say "$1: $version, below 3.11 and no tomli"; return 1
    fi
    python=$(command -v "$1") how="$2 ($version)"
}

on_path() {    # $1: how this search came about
    for name in python3.14 python3.13 python3.12 python3.11 python3.10 python3.9 python3; do
        passes "$name" "$name on PATH$1" && return 0
    done
    return 1
}

loaded=""
found() {
    if [ -n "${HEIMDALL_PYTHON:-}" ]; then
        passes "$HEIMDALL_PYTHON" "\$HEIMDALL_PYTHON" && return 0
        say "\$HEIMDALL_PYTHON=$HEIMDALL_PYTHON passed over"
    fi
    on_path "" && return 0
    for module in $modules; do
        if ! command -v module >/dev/null 2>&1; then
            if [ -n "${MODULESHOME:-}" ] && [ -f "$MODULESHOME/init/sh" ]; then
                . "$MODULESHOME/init/sh"
            else
                say "--module $module: no module command here (no \$MODULESHOME/init/sh)"; break
            fi
        fi
        if module load "$module" >/dev/null 2>&1; then
            loaded="$loaded $module"
            on_path " after module load $module" && return 0
        else
            say "module load $module: failed"
        fi
    done
    return 1
}

pixi_python() {    # Himinbjorg's pixi when there; else a throwaway in ~/.pixi, pinned by recipes/config/base.toml
    base="$repo/recipes/config/base.toml"
    release=$(sed -n '/^\[pixi\]/,/^\[/ s/^release *= *"\([^"]*\)".*/\1/p' "$base" | head -n 1)
    url=$(sed -n '/^\[pixi\]/,/^\[/ s/^url *= *"\([^"]*\)".*/\1/p' "$base" | head -n 1)
    set -- $(uname -sm)
    target=$(sed -n '/^PIXI_TARGETS/,/}/p' "$repo/recipes/engine/build_stack.py" \
             | sed -n "s/.*(\"$1\", \"$2\"): \"\([^\"]*\)\".*/\1/p" | head -n 1)
    [ -n "$release" ] && [ -n "$url" ] || die "recipes/config/base.toml has no [pixi] release and url"
    [ -n "$target" ] || die "pixi has no release for $1 $2 (build_stack.PIXI_TARGETS): install a Python ≥ 3.9 by hand"
    own="$machine/forge/pixi/bin"                # the base's pixi, set up by an earlier build: no throwaway
    if [ -x "$own/pixi" ] && [ "$(cat "$own/.release" 2>/dev/null)" = "$release" ]; then
        wrap "$own/bootstrap-python" "$own/pixi" "$machine/forge/pixi" "$machine/forge/downloads/conda" ""
        passes "$own/bootstrap-python" "pixi $release's Python 3.12, in $machine" && return 0
    fi
    home="$HOME/.pixi"
    if [ -d "$home" ] && [ ! -f "$home/.heimdall-bootstrap" ]; then    # someone's own pixi: used; only heimdall-python added
        [ -x "$home/bin/pixi" ] || die "$home is not pixi's, nor install.sh's: move it, or install a Python ≥ 3.9"
        wrap "$home/bin/heimdall-python" "$home/bin/pixi" "" "" "export HEIMDALL_BOOTSTRAP_PIXI='$home'"
        passes "$home/bin/heimdall-python" "$home's own pixi's Python 3.12" || die "pixi's Python 3.12 did not run (see above)"
        return 0
    fi
    sha=$(sed -n '/^\[pixi\.sha256\]/,/^\[/ s/^'"$target"' *= *"\([0-9a-f]*\)".*/\1/p' "$base" | head -n 1)
    [ -n "$sha" ] || die "recipes/config/base.toml's [pixi.sha256] has no $target"
    url=$(printf '%s' "${HEIMDALL_BOOTSTRAP_PIXI_URL:-$url}" | sed "s/{release}/$release/g; s/{target}/$target/g")
    archive="$home/downloads/pixi-$release-$target.tar.gz" binary="$home/bin/pixi"
    mkdir -p "$home/downloads" "$home/bin"
    : > "$home/.heimdall-bootstrap"             # install.sh's: the build removes it once pixi is set up in Himinbjorg
    if [ ! -f "$binary" ] || [ "$(cat "$home/bin/.release" 2>/dev/null)" != "$release" ]; then
        if [ ! -f "$archive" ] || [ "$(digest "$archive")" != "$sha" ]; then
            say "fetching pixi $release ($target) from $url into $home, until the build sets it up in Himinbjorg"
            if command -v curl >/dev/null 2>&1; then
                curl -fsSL -o "$archive.part" "$url" || die "could not fetch $url"
            elif command -v wget >/dev/null 2>&1; then
                wget -q -O "$archive.part" "$url" || die "could not fetch $url"
            else
                die "neither curl nor wget here: put $url at $archive yourself"
            fi
            got=$(digest "$archive.part")
            if [ "$got" != "$sha" ]; then
                rm -f "$archive.part"
                die "$url: sha256 $got, not recipes/config/base.toml's $sha"
            fi
            mv "$archive.part" "$archive"
        fi
        tar -xzf "$archive" -O pixi > "$binary.part" || die "$archive holds no pixi program"
        chmod +x "$binary.part" && mv "$binary.part" "$binary"
        printf '%s\n' "$release" > "$home/bin/.release"
    fi
    wrap "$home/bin/heimdall-python" "$binary" "$home" "$home/cache" \
         "export HEIMDALL_BOOTSTRAP_PIXI='$home' HEIMDALL_BOOTSTRAP_ARCHIVE='$archive'"
    passes "$home/bin/heimdall-python" "pixi $release's Python 3.12, a throwaway in $home" \
        || die "pixi's Python 3.12 did not run (see above)"
}

wrap() {    # $1 the wrapper, $2 pixi, $3 PIXI_HOME and $4 its cache (none: pixi's own), $5 a line more
    {
        printf '#!/bin/sh\n# written by install.sh: pixi'"'"'s Python 3.12\n'
        [ -z "$3" ] || printf "export PIXI_HOME='%s' PIXI_CACHE_DIR='%s' RATTLER_CACHE_DIR='%s'\n" "$3" "$4" "$4"
        [ -z "$5" ] || printf '%s\n' "$5"
        printf "exec '%s' exec --spec python=3.12 -- python \"\$@\"\n" "$2"
    } > "$1"
    chmod +x "$1"
}

digest() {
    if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | cut -d ' ' -f 1
    else shasum -a 256 "$1" | cut -d ' ' -f 1; fi
}

found || pixi_python
say "using $python: $how"

# ── the installer ───────────────────────────────────────────────────────────────────────────────

quote() { printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"; }
export HEIMDALL_INSTALL_SH=1                                     # build_stack.py's preflight on macOS: came through here

if [ "$slurm" = 0 ]; then
    cd "$repo"
    exec "$python" recipes/engine/install.py "$@"
fi

command -v sbatch >/dev/null 2>&1 || die "no sbatch here: --slurm submits from a cluster's login node"
answers=""
for arg in "$@"; do [ "$arg" = --answers ] && answers=given; done
if [ -z "$answers" ]; then                                        # a job asks nothing: the saved answers
    [ -f "$machine/machine.toml" ] || die "no $machine/machine.toml: answer the questions first (./install.sh, then s), or --answers FILE"
    set -- --answers "$machine/machine.toml" "$@"
fi
stamp=$(date +%Y%m%d-%H%M%S)
mkdir -p "$machine/forge/logs"
job="$machine/forge/install-$stamp.sbatch" log="$machine/forge/logs/install-%j.log"
line="exec $(quote "$python") recipes/engine/install.py --yes"
for arg in "$@"; do line="$line $(quote "$arg")"; done
{
    printf '#!/bin/bash\n# written by install.sh: the stack'"'"'s install as one job\n'
    printf '#SBATCH --job-name=heimdall-install\n#SBATCH --output=%s\n' "$log"
    printf '#SBATCH --nodes=1\n#SBATCH --ntasks=1\n#SBATCH --cpus-per-task=%s\n#SBATCH --time=%s\n' "$cpus" "$time"
    [ -z "$partition" ] || printf '#SBATCH --partition=%s\n' "$partition"
    [ -z "$account" ] || printf '#SBATCH --account=%s\n' "$account"
    printf 'set -eu\n'
    if [ -n "$loaded" ]; then                  # the Python came with a module: the job loads it too
        printf 'command -v module >/dev/null 2>&1 || . "$MODULESHOME/init/sh"\n'
        for module in $loaded; do printf 'module load %s\n' "$(quote "$module")"; done
    fi
    printf 'export HIMINBJORG=%s HEIMDALL_INSTALL_SH=1\n' "$(quote "$machine")"
    printf 'cd %s\n%s\n' "$(quote "$repo")" "$line"
} > "$job"
# shellcheck disable=SC2086
id=$(sbatch --parsable $sbatch_args "$job") || die "sbatch failed: $job"
id=${id%%;*}
say "submitted job $id: $job"
say "its log: $machine/forge/logs/install-$id.log"
printf '%s\n' "$id"
