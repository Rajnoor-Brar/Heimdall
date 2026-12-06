#!/bin/sh
# recipes/bootstrap.sh — find a Python that runs recipes/build_stack.py, then run the build, here or as a Slurm job.
#
#   sh recipes/bootstrap.sh [--module NAME]… [--slurm --time T [--partition P] [--account A] [--cpus N]] [--] BUILD_ARGS…
#
#   sh recipes/bootstrap.sh -- --dry-run                    # which Python, then the build as a script
#   sh recipes/bootstrap.sh --module python/3.11            # a site's module, when no Python on PATH will do
#   sh recipes/bootstrap.sh --slurm --time 23:00:00 --partition day --account gen --cpus 8
#
# The Python, the first that is ≥ 3.9 (with tomli below 3.11), in order: $HEIMDALL_PYTHON; python3.14 … python3.9,
# then python3, on PATH; each --module loaded (`module`, from $MODULESHOME/init/sh when undefined), then PATH again;
# pixi's Python 3.12, pixi fetched as recipes/base.toml's [pixi] pins it (release, url, sha256) into the same places
# build_stack.py keeps it (<Himinbjorg>/forge/pixi/, its archive in forge/downloads/), so the build finds it there.
# A site's modules only bootstrap: the stack is Heimdall's own (doc:stack).
#
# --slurm writes <Himinbjorg>/forge/bootstrap-<stamp>.sbatch (the same line, the same Python, --cpus-per-task N,
# default 8; --time is required; never --mem) and submits it. Inside the job, build_stack.py's cores = 0 counts the
# job's CPUs (its affinity), so the build never runs more than N compilers.
# POSIX sh: a Mac's /bin/sh is not bash.

set -eu

here=$(cd "$(dirname "$0")" && pwd)
repo=$(dirname "$here")
machine=${HIMINBJORG:-${HEIMDALL_MACHINE:-$HOME/Himinbjorg}}    # (its old name until 2027-01-01)
say() { printf 'bootstrap: %s\n' "$*" >&2; }
die() { printf 'bootstrap: %s\n' "$*" >&2; exit 2; }

modules="" slurm=0 partition="" time="" account="" cpus=8
while [ $# -gt 0 ]; do
    case $1 in
        --module) [ $# -ge 2 ] || die "--module takes a module's name"; modules="$modules $2"; shift 2 ;;
        --slurm) slurm=1; shift ;;
        --partition) [ $# -ge 2 ] || die "--partition takes a partition"; partition=$2; shift 2 ;;
        --time) [ $# -ge 2 ] || die "--time takes a limit, as sbatch does (23:00:00)"; time=$2; shift 2 ;;
        --account) [ $# -ge 2 ] || die "--account takes an account"; account=$2; shift 2 ;;
        --cpus) [ $# -ge 2 ] || die "--cpus takes a count"; cpus=$2; shift 2 ;;
        -h|--help) sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        --) shift; break ;;
        *) break ;;
    esac
done
case $cpus in ''|*[!0-9]*) die "--cpus takes a count, not '$cpus'" ;; esac
if [ "$slurm" = 0 ] && [ -n "$partition$time$account" ]; then die "--partition, --time and --account go with --slurm"; fi
if [ "$slurm" = 1 ] && [ -z "$time" ]; then die "--slurm needs --time: a site's default limit is a surprise TIMEOUT"; fi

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

pixi_python() {    # pixi, pinned by recipes/base.toml, into Himinbjorg's forge/; then a Python 3.12 of its own
    base="$repo/recipes/base.toml"
    release=$(sed -n '/^\[pixi\]/,/^\[/ s/^release *= *"\([^"]*\)".*/\1/p' "$base" | head -n 1)
    url=$(sed -n '/^\[pixi\]/,/^\[/ s/^url *= *"\([^"]*\)".*/\1/p' "$base" | head -n 1)
    set -- $(uname -sm)
    target=$(sed -n '/^PIXI_TARGETS/,/}/p' "$repo/recipes/build_stack.py" \
             | sed -n "s/.*(\"$1\", \"$2\"): \"\([^\"]*\)\".*/\1/p" | head -n 1)
    [ -n "$release" ] && [ -n "$url" ] || die "recipes/base.toml has no [pixi] release and url"
    [ -n "$target" ] || die "pixi has no release for $1 $2 (build_stack.PIXI_TARGETS): install a Python ≥ 3.9 by hand"
    sha=$(sed -n '/^\[pixi\.sha256\]/,/^\[/ s/^'"$target"' *= *"\([0-9a-f]*\)".*/\1/p' "$base" | head -n 1)
    [ -n "$sha" ] || die "recipes/base.toml's [pixi.sha256] has no $target"
    url=$(printf '%s' "${HEIMDALL_BOOTSTRAP_PIXI_URL:-$url}" | sed "s/{release}/$release/g; s/{target}/$target/g")
    downloads="$machine/forge/downloads" home="$machine/forge/pixi"
    archive="$downloads/pixi-$release-$target.tar.gz" binary="$home/bin/pixi"
    mkdir -p "$downloads" "$home/bin"
    if [ ! -f "$binary" ] || [ "$(cat "$home/bin/.release" 2>/dev/null)" != "$release" ]; then
        if [ ! -f "$archive" ] || [ "$(digest "$archive")" != "$sha" ]; then
            say "fetching pixi $release ($target) from $url"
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
                die "$url: sha256 $got, not recipes/base.toml's $sha"
            fi
            mv "$archive.part" "$archive"
        fi
        tar -xzf "$archive" -O pixi > "$binary.part" || die "$archive holds no pixi program"
        chmod +x "$binary.part" && mv "$binary.part" "$binary"
        printf '%s\n' "$release" > "$home/bin/.release"
    fi
    wrapper="$home/bin/bootstrap-python"       # pixi's places as build_stack.pixi_env sets them
    cat > "$wrapper" <<EOF
#!/bin/sh
# written by recipes/bootstrap.sh: pixi's Python, with pixi's places as build_stack.py sets them
export PIXI_HOME='$home' PIXI_CACHE_DIR='$downloads/conda' RATTLER_CACHE_DIR='$downloads/conda'
exec '$binary' exec --spec python=3.12 -- python "\$@"
EOF
    chmod +x "$wrapper"
    passes "$wrapper" "pixi $release's Python 3.12" || die "pixi's Python 3.12 did not run (see above)"
}

digest() {
    if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | cut -d ' ' -f 1
    else shasum -a 256 "$1" | cut -d ' ' -f 1; fi
}

found || pixi_python
say "using $python: $how"

# ── the build ───────────────────────────────────────────────────────────────────────────────────

quote() { printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"; }

if [ "$slurm" = 0 ]; then
    cd "$repo"
    exec "$python" recipes/build_stack.py "$@"
fi

command -v sbatch >/dev/null 2>&1 || die "no sbatch here: --slurm submits from a cluster's login node"
stamp=$(date +%Y%m%d-%H%M%S)
mkdir -p "$machine/forge/logs"
job="$machine/forge/bootstrap-$stamp.sbatch" log="$machine/forge/logs/bootstrap-%j.log"
line="exec $(quote "$python") recipes/build_stack.py"
for arg in "$@"; do line="$line $(quote "$arg")"; done
{
    printf '#!/bin/bash\n# written by recipes/bootstrap.sh: the stack'"'"'s build as one job\n'
    printf '#SBATCH --job-name=heimdall-build\n#SBATCH --output=%s\n' "$log"
    printf '#SBATCH --nodes=1\n#SBATCH --ntasks=1\n#SBATCH --cpus-per-task=%s\n#SBATCH --time=%s\n' "$cpus" "$time"
    [ -z "$partition" ] || printf '#SBATCH --partition=%s\n' "$partition"
    [ -z "$account" ] || printf '#SBATCH --account=%s\n' "$account"
    printf 'set -eu\n'
    if [ -n "$loaded" ]; then                  # the Python came with a module: the job loads it too
        printf 'command -v module >/dev/null 2>&1 || . "$MODULESHOME/init/sh"\n'
        for module in $loaded; do printf 'module load %s\n' "$(quote "$module")"; done
    fi
    printf 'export HIMINBJORG=%s\n' "$(quote "$machine")"
    printf 'cd %s\n%s\n' "$(quote "$repo")" "$line"
} > "$job"
id=$(sbatch --parsable "$job") || die "sbatch failed: $job"
id=${id%%;*}
say "submitted job $id: $job"
say "its log: $machine/forge/logs/bootstrap-$id.log"
printf '%s\n' "$id"
