#!/usr/bin/env python3
"""recipes/engine/build_stack.py — build the HEP stack from source into Himinbjorg, as recipes/toolkits/ and settings.toml say.

    python3 recipes/engine/build_stack.py                          # the core stack into Himinbjorg (~/Himinbjorg)
    python3 recipes/engine/build_stack.py packages=all cores=8     # everything, 8 compilers at once
    python3 recipes/engine/build_stack.py packages="rivet pythia8" root.release=6.40.06
    python3 recipes/engine/build_stack.py --config my.toml         # [settings], [env], [packages.<name>] from a file
    python3 recipes/engine/build_stack.py --list                   # each package: release, needs, state
    python3 recipes/engine/build_stack.py --list @primary          # a toolkit's set: why each package, which layer set what
    python3 recipes/engine/build_stack.py --toolkits               # the toolkits: Heimdall's and this machine's
    python3 recipes/engine/build_stack.py packages=@bsm-recast     # a toolkit (toolkits/bsm-recast.toml), with what it needs
    python3 recipes/engine/build_stack.py packages=@gpu-sim        # an isolated toolkit: its own C++20 stack in stacks/gpu-sim/
    python3 recipes/engine/build_stack.py --dry-run > build.sh     # the whole build as a bash script; nothing is run
    python3 recipes/engine/build_stack.py --dry-run --resume       # … only what this prefix still lacks
    python3 recipes/engine/build_stack.py --check-urls             # ask every chosen package's URLs; nothing is downloaded
    python3 recipes/engine/build_stack.py --sha256                 # the checksums of the archives downloaded, as recipe lines
    python3 recipes/engine/build_stack.py --rebuild thepeg         # build it again, and what depends on it (Herwig)
    python3 recipes/engine/build_stack.py --rebuild-all            # build again every installed package (or packages=...)
    python3 recipes/engine/build_stack.py --rebuild-broken         # after an OS upgrade: what links a library that is gone
    python3 recipes/engine/build_stack.py thepeg.extra+=--foo env.CXXFLAGS="…"   # append to a list; one variable
    python3 recipes/engine/build_stack.py --platform mac --dry-run # another platform's build, as a script
    python3 recipes/engine/build_stack.py --packages-sh            # env/packages.sh, from the recipes (make registry)
    python3 recipes/engine/build_stack.py --base                   # make (or bring up to date) the base only
    python3 recipes/engine/build_stack.py --update-base            # the base's packages to their newest, then the build
    python3 recipes/engine/build_stack.py from=conda-forge         # ready-made what conda-forge carries: minutes, not hours

A key=value sets; key+=value appends to a list. A list value is split like a shell line (quote an item
with spaces: thepeg.extra+="'LDFLAGS=-L/x -lc++'"), or on commas when it has no spaces.

A setting is a key of settings.toml, given as key=value; a package's key as <package>.<key>=value.
The layers, lowest first: recipes/toolkits/standard.toml (every recipe) and settings.toml; the
platform's settings and env (recipes/config/platforms.toml's [mac] on macOS); the toolkits asked for, each after what it
extends; Himinbjorg's machine.toml; --config files; the command line. Each layer's [settings],
[env] and [packages.<name>] change what is below: a list appends unless the table says
replace = ["key"], a table merges, anything else replaces.
Where things go: Himinbjorg ($HIMINBJORG, or the `machine` setting; ~/Himinbjorg by default),
apart from Heimdall's checkout: downloads in forge/downloads/,
unpacked sources in forge/src/, build trees in forge/build/, logs in forge/logs/, installs in stack/,
this machine's shell lines in machine.sh.
The base (base = "conda", the default; doc:base): before any build, pixi (fetched into forge/pixi/)
makes base/ a conda-forge environment from recipes/config/base.toml: the compilers, the build tools, the
libraries the stack links, Python and its packages. The stack is built inside it, from source, into
stack/; a recipe taken ready-made (from = "conda-forge") is installed into the base instead. gjallarhorn.sh
loads the base through base/activate.sh. It is the only base: base = "system" (apt or Homebrew, and a venv) is
retired.
A toolkit is one file (recipes/toolkits/<name>.toml, and your own in <Himinbjorg>/toolkits/, which
come first): which recipes it takes ([standard]), what it extends, what it changes. One that
changes the C++ standard is isolated: it builds a whole stack of its own in Himinbjorg's
stacks/<toolkit>/ (installs, build trees, venv, apps), loaded by its gjallarhorn.sh; downloads are shared.
A finished package is stamped (stack/.stamps/<name>-<release>, holding a digest of the recipe it was
built with) and skipped after, so a rerun resumes; --rebuild <package> builds it again, with what
depends on it. A package installed some other way (its probe file there, no stamp) is used as it is.
A recipe changed since a package was built is named, not rebuilt on its own. Every tarball is fetched before the first build, so a
dead link stops the run at once: each package's url may be a list (mirrors, tried in order), a
download resumes and retries, and an archive is kept only when it is one (a web page or a cut-off
file is refused, and a sha256 is checked when the recipe gives one). Each package logs to
forge/logs/<name>.log.

Linux and macOS (a recipe's [[when]] blocks; recipes/config/platforms.toml). Standard library only: Python
3.11+ (tomllib), or an older Python with tomli.
"""

from __future__ import annotations

import copy
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import hashlib
import json
import threading
import http.client
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NoReturn

try:
    import tomllib
except ModuleNotFoundError:                                        # Python < 3.11
    try:
        import tomli as tomllib
    except ModuleNotFoundError:
        sys.exit("build_stack.py reads TOML: it needs Python 3.11+, or the tomli package")

HERE = Path(__file__).resolve().parent                             # recipes/engine/: the engine's modules
RECIPES = HERE.parent                                              # recipes/
CONFIG = RECIPES / "config"                                        # its shared TOML (round 61 P11)
REPO = RECIPES.parent                                              # Heimdall: recipes/ is in it
if str(HERE) not in sys.path:                                      # its sibling modules (recipe.py), also when
    sys.path.insert(0, str(HERE))                                  # loaded by path (bifrost, the tests)
import recipe as recipes                                           # noqa: E402
import progress as drawn                                            # noqa: E402
FIELDS = {"release", "url", "sha256", "kind", "needs", "group", "install", "probe", "args", "extra", "optional",
          "patch", "strip", "env", "pre", "post", "cores", "status", "how", "verify", "conda", "conda_std",
          "from", "base", "exports", "when", "releases", "default", "patches", "gb", "minutes"}
KINDS = ("autotools", "cmake", "unpack", "none", "external")
#: CMake on the conda base (Linux): the OS's prefixes ignored, so a find_package or find_path never takes a header
#: from /usr that conda's compiler, searching its own sysroot, cannot see (ROOT found gl2ps, libxml2 and
#: nlohmann/json there, then failed to compile).
BASE_CMAKE = ["-DCMAKE_IGNORE_PREFIX_PATH=/usr;/usr/local",
              "-DCMAKE_IGNORE_PATH=/usr/include;/usr/lib;/usr/lib64;/usr/lib/x86_64-linux-gnu;"
              "/usr/lib/aarch64-linux-gnu;/usr/local/include;/usr/local/lib"]
#: The groups a recipe may be in, and "all", both: what packages = "core" or a toolkit's [standard] names.
#: A recipe in no group joins a build only by name.
GROUPS = {"core": ("core",), "extra": ("extra",), "all": ("core", "extra")}
#: The toolkits: standard.toml (every recipe; @standard) and one file per toolkit, Heimdall's here and
#: a machine's own in <Himinbjorg>/toolkits/, which come first (doc:toolkits).
SHIPPED = RECIPES / "toolkits"
STANDARD = SHIPPED / "standard.toml"
#: Heimdall's recipes: one file each, recipes/packages/<name>/recipe.toml, built in recipes/config/order.toml's order.
ORDER = CONFIG / "order.toml"
KIT_FIELDS = {"description", "note", "extends", "isolated", "standard", "settings", "env", "packages"}
#: The base (base = "conda"): its packages, pixi, and the layer its builds get (doc:base).
BASE_FILE = CONFIG / "base.toml"
BASES = ("conda",)
#: What a build on the retired system base is told (a setting, or a Himinbjorg with venv/ and no base/).
RETIRED = ('base = "system" is retired: Heimdall builds on its conda base; '
           "`python3 recipes/engine/build_stack.py --base` makes it")
#: Where a recipe comes from: built here, or ready-made from conda-forge into the base.
FROM = ("source", "conda-forge")
#: A new Himinbjorg's recipes.toml: yours to edit, never in git.
RECIPES_TOML = ("# recipes.toml — this machine's own recipes, [packages.<name>] tables laid after Heimdall's "
                "(doc:recipe-format)\n")
#: python_packages under their conda-forge names, where pip's differ.
CONDA_NAMES = {"tomli_w": "tomli-w", "matplotlib": "matplotlib-base"}
#: What a base's activation sets that the build sets itself, and the shell leaves unset (rules.mk's own).
CONDA_FLAGS = ("CFLAGS", "CXXFLAGS", "CPPFLAGS", "LDFLAGS", "FFLAGS", "FCFLAGS", "FORTRANFLAGS", "DEBUG_CFLAGS",
               "DEBUG_CXXFLAGS", "DEBUG_CPPFLAGS", "DEBUG_FFLAGS", "DEBUG_FCFLAGS", "DEBUG_FORTRANFLAGS")
#: Settings that change the ABI: a toolkit that changes one must be isolated (a stack of its own).
ABI = ("cxx_std", "opt_flags")
PLACEHOLDER = re.compile(r"\{(\w+)\}")
MAC = sys.platform == "darwin"
TARBALLS = (".tar.gz", ".tar.bz2", ".tar.xz", ".tgz")
#: What an archive's first bytes are: gzip, bzip2, xz, zip. A web page starts with "<".
MAGIC = (b"\x1f\x8b", b"BZh", b"\xfd7zXZ\x00", b"PK\x03\x04")
#: A download's patience: attempts per URL, seconds between them (doubling), and a read's timeout.
ATTEMPTS, BACKOFF, TIMEOUT = 5, 3, 60

#: <machine>/stacks/<toolkit>/gjallarhorn.sh: an isolated stack's loader (`quit` the default environment first).
STACK_SETUP = """#!/bin/bash
# stacks/{stack}/gjallarhorn.sh — the isolated stack of toolkit @{stack} (C++{cxx_std}), written by recipes/engine/build_stack.py.
# Load it instead of Heimdall's gjallarhorn.sh, in a shell of its own (or after `quit`): its ABI differs.
export HIMINBJORG="{root}" HEIMDALL_STACK_REQUEST={stack}
source "{repo}/gjallarhorn.sh" "$@"
"""

#: <machine>/machine.sh: this machine's lines from the setup_extra setting; gjallarhorn.sh sources it.
MACHINE = """# machine.sh — this machine's lines for Heimdall's gjallarhorn.sh, written by recipes/engine/build_stack.py from
# the setup_extra setting.
"""


COLOUR = sys.stderr.isatty() and not os.environ.get("NO_COLOR")


def die(message: str, hint: str = "") -> NoReturn:
    """An error in heimdall's format: `heimdall: what`, then `  hint:  what to do`."""
    text = f"heimdall: {message}" + (f"\n  hint:  {hint}" if hint else "")
    sys.exit(f"\033[31m{text}\033[0m" if COLOUR else text)


def say(message: str) -> None:
    print(f"\033[1m==> {message}\033[0m" if COLOUR else f"==> {message}", file=sys.stderr, flush=True)


# ── the files and the command line ─────────────────────────────────────────────────────────────

def read(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        die(f"cannot read {path}: {error.strerror}")
    except tomllib.TOMLDecodeError as error:
        die(f"{path}: {error}")


def coerce(text: str, like):
    """A command-line value, as the type of the value it replaces."""
    if isinstance(like, bool):
        return text.lower() in ("1", "true", "yes", "on")
    if isinstance(like, int):
        try:
            return int(text)
        except ValueError:
            die(f"'{text}' is not a number")
    if isinstance(like, list):
        return text.split(",") if "," in text and " " not in text else shlex.split(text)
    return text


#: The tables a layer may have (a toolkit's, a platform's, machine.toml's, a --config file's); machine.toml's
#: [slurm] is heimdall run --with slurm's (framework/runner/cluster.py).
LAYER_TABLES = ("settings", "env", "packages")
MACHINE_TABLES = (*LAYER_TABLES, "install", "slurm", "run", "watch", "runs", "ui", "disk", "clients", "sites")  # [install]: the installer's
                                                                                          # answers; from [slurm] on: heimdall's
#: What changed each value, for --list: "root.extra" → ["platform mac", "@gpu-sim"]; "cores" → ["machine.toml"].
ORIGINS: dict[str, list[str]] = {}
#: Each toolkit file read, once per run (options() empties it).
KIT_CACHE: dict[Path, dict] = {}


def root_of(machine: str) -> Path:
    """Himinbjorg: the `machine` setting, else $HIMINBJORG, else ~/Himinbjorg."""
    return Path(machine or os.environ.get("HIMINBJORG") or "~/Himinbjorg").expanduser().resolve()


def lay(target: dict, values: dict, where: str, known, label: str = "", prefix: str = "") -> None:
    """One layer's table over what it changes: a list appends to the list it meets, unless the table
    names its key in `replace`; a table merges; anything else replaces. `known`: the keys it may set
    (None: any). `label` and `prefix` record the change in ORIGINS."""
    replace = values.get("replace", [])
    if not isinstance(replace, list) or not all(isinstance(key, str) for key in replace):
        die(f"{where}: replace is a list of key names")
    for key, value in values.items():
        if key == "replace":
            continue
        if known is not None and key not in known:
            die(f"{where}: no key '{key}'")
        old, value = target.get(key), copy.deepcopy(value)
        if isinstance(value, list) and old is not None and key not in replace:
            target[key] = (shlex.split(old) if isinstance(old, str) else list(old)) + value
        elif isinstance(value, dict) and isinstance(old, dict) and key not in replace:
            old.update(value)
        else:
            target[key] = value
        if label:
            ORIGINS.setdefault(prefix + key, []).append(label)


def layer(settings: dict, packages: dict, data: dict, where: str, label: str, known: set[str]) -> list[str]:
    """A layer's [settings], [env] and [packages.<name>] over what is there; the recipes it adds."""
    for table in LAYER_TABLES:
        if not isinstance(data.get(table, {}), dict):
            die(f"{where}: [{table}] is a table")
    lay(settings, data.get("settings", {}), f"{where}: [settings]", known, label)
    lay(settings["env"], data.get("env", {}), f"{where}: [env]", None, label, "env.")
    added = []
    for name, fields in data.get("packages", {}).items():
        if not isinstance(fields, dict):
            die(f"{where}: [packages.{name}] is a table")
        if name not in packages:
            added.append(name)
        lay(packages.setdefault(name, {}), fields, f"{where}: [packages.{name}]", FIELDS, label, f"{name}.")
    settings.setdefault("_layers", []).append(label)
    return added


def settable(settings: dict, *also: str) -> set[str]:
    """The settings a layer may set: settings.toml's, but Himinbjorg, the env table and `also`."""
    return {key for key in settings if not key.startswith("_") and key not in ("machine", "env", *also)}


# ── toolkits (recipes/toolkits/, doc:toolkits) ──────────────────────────────────────────────────

def kit_files(root: Path) -> dict[str, list[Path]]:
    """Each toolkit's files by name, nearest first: Himinbjorg's toolkits/, then Heimdall's."""
    found: dict[str, list[Path]] = {}
    for folder in (root / "toolkits", SHIPPED):
        for file in sorted(folder.glob("*.toml")) if folder.is_dir() else []:
            found.setdefault(file.stem, []).append(file)
    if len(found.get("standard", [])) > 1:
        die(f"{found['standard'][0]}: @standard is Heimdall's recipes; a machine changes them in machine.toml's "
            "[packages.<name>], or in a toolkit of its own")
    return found


def shipped() -> dict[str, dict]:
    """Heimdall's recipes, by name, in recipes/config/order.toml's order: each its recipes/packages/<name>/recipe.toml. A file the
    order does not name, or a name with no file, is refused. Read once per options()."""
    if ORDER not in KIT_CACHE:
        order = read(ORDER).get("order", [])
        files = {f.parent.name: f for f in recipes.PACKAGES.glob("*/recipe.toml")}
        if twice := sorted({n for n in order if order.count(n) > 1}):
            die(f"{ORDER}: {', '.join(twice)} named twice")
        if missing := [n for n in order if n not in files]:
            die(f"{ORDER} names {', '.join(missing)}, with no recipes/packages/<name>/recipe.toml")
        if unnamed := sorted(set(files) - set(order)):
            die(f"recipes/packages/{unnamed[0]}/recipe.toml is not in {ORDER}'s order: put it after what it needs")
        KIT_CACHE[ORDER] = {n: read(files[n]) for n in order}
    return KIT_CACHE[ORDER]


def kit_load(file: Path) -> dict:
    """A toolkit file, checked: its keys, [standard]'s booleans, extends."""
    if file not in KIT_CACHE:
        data = read(file)
        if unknown := sorted(set(data) - KIT_FIELDS):
            die(f"{file}: no key {', '.join(unknown)} (a toolkit has {', '.join(sorted(KIT_FIELDS))})")
        for key, on in data.get("standard", {}).items():
            if not isinstance(on, bool):
                die(f"{file}: [standard] {key} is true or false")
        extends = data.get("extends", [])
        if not (isinstance(extends, str) or isinstance(extends, list) and all(isinstance(e, str) for e in extends)):
            die(f"{file}: extends is a toolkit's name, or a list of them")
        KIT_CACHE[file] = data
    return KIT_CACHE[file]


def kit_chain(name: str, files: dict[str, list[Path]], level: int = 0,
              seen: tuple[Path, ...] = ()) -> list[tuple[str, Path]]:
    """The files that make toolkit `name`, each after the ones it extends. A toolkit that extends its
    own name extends the next file down: a machine's lab.toml over Heimdall's."""
    paths = files.get(name, [])
    if level >= len(paths):
        die(f"no toolkit '{name}'" + (f" under {paths[-1]}" if paths else "")
            + f"; there are: {' '.join('@' + n for n in files)} (--toolkits)")
    file = paths[level]
    if file in seen:
        die("the toolkits go round: " + " → ".join(f"@{f.stem}" for f in (*seen, file)))
    extends = kit_load(file).get("extends", [])
    out: list[tuple[str, Path]] = []
    for other in [extends] if isinstance(extends, str) else extends:
        other = other.removeprefix("@")
        out += kit_chain(other, files, level + 1 if other == name else 0, (*seen, file))
    return list(dict.fromkeys([*out, (name, file)]))


def members(key: str, packages: dict, where: str) -> list[str]:
    """A group's packages ("all": core and extra), or the package of that name."""
    if key in GROUPS:
        return [n for n, p in packages.items() if p.get("group") in GROUPS[key]]
    if key in packages:
        return [key]
    die(f"{where}: no group or package '{key}' (the groups: {', '.join(GROUPS)}; the packages: --list)")


def kit_of(word: str) -> str:
    """The toolkit a `packages` word lays: "@lab" (its set too), or "rivet@lab" (only its changes); "" for none."""
    return word[1:] if word.startswith("@") else word.partition("@")[2]


def gate(key: str) -> tuple[str, str]:
    """An `optional` key: a package, then a version spec it must meet ("root >=6.30", "hdf5")."""
    name, _, spec = key.strip().partition(" ")
    return name, spec.strip()


def version_ok(version: str, spec: str) -> bool:
    """`version` meets `spec`: comparisons joined by commas (">=6.30,<7"), "6.40.*", "==6.40.04"; "" any.
    Versions compare by their numbers (8.318 > 8.312; "3.03.01" is 3.3.1)."""
    if not spec:
        return True
    have = tuple(int(n) for n in re.findall(r"\d+", version))
    if not have:
        return False
    for part in (s.strip() for s in spec.split(",") if s.strip()):
        op, number = re.fullmatch(r"(>=|<=|==|!=|>|<|=)?\s*([\d.*]+)", part).groups()
        if number.endswith(".*") or op in (None, "=") and "*" in number:
            prefix = tuple(int(n) for n in re.findall(r"\d+", number))
            ok = have[:len(prefix)] == prefix
            ok = not ok if op == "!=" else ok
        else:
            want = tuple(int(n) for n in re.findall(r"\d+", number))
            width = max(len(have), len(want))
            a, b = have + (0,) * (width - len(have)), want + (0,) * (width - len(want))
            ok = {">=": a >= b, "<=": a <= b, ">": a > b, "<": a < b, "!=": a != b}.get(op, a == b)
        if not ok:
            return False
    return True


def kit_set(chain: list[tuple[str, Path]], packages: dict) -> dict[str, str]:
    """The packages a toolkit builds, each with why it is in: [standard]'s trues, then its own recipes,
    then [standard]'s falses take out, file by file (what a package needs is added later, by plan)."""
    why: dict[str, str] = {}
    for name, file in chain:
        data = kit_load(file)
        table = data.get("standard", {})
        for key in (k for k, on in table.items() if on):
            for n in members(key, packages, f"{file}: [standard]"):
                why.setdefault(n, f"@{name}: {key}")
        if file != STANDARD:
            for n in data.get("packages", {}):
                if n not in shipped():                             # a recipe of its own joins its set
                    why.setdefault(n, f"@{name}: its recipe")
        for key in (k for k, on in table.items() if not on):
            for n in members(key, packages, f"{file}: [standard]"):
                why.pop(n, None)
    return why


PLATFORMS_FILE = CONFIG / "platforms.toml"


def platform_layer(settings: dict, packages: dict, platform: str, host: dict) -> None:
    """recipes/config/platforms.toml's table for `platform`: its [settings] and [env] laid as a layer's, then each of its
    [[when]] blocks (arch, compiler) whose conditions hold on this host. Its recipes' fixes are their own [[when]]."""
    data = read(PLATFORMS_FILE)
    if platform not in data:
        die(f"no platform '{platform}' in {PLATFORMS_FILE} (it has {', '.join(sorted(data)) or 'none'})")
    table, label = data[platform], f"platform {platform}"
    if unknown := sorted(set(table) - {"settings", "env", "when"}):
        die(f"{PLATFORMS_FILE}: [{platform}] has no table {', '.join(unknown)} (it has settings, env, when)")
    layer(settings, packages, {k: table[k] for k in ("settings", "env") if k in table}, str(PLATFORMS_FILE), label,
          settable(settings, "base"))
    for i, block in enumerate(table.get("when", [])):
        where = f"{PLATFORMS_FILE}: [{platform}] when #{i + 1}"
        if unknown := sorted(set(block) - {"arch", "compiler", "why", "settings", "env"}):
            die(f"{where}: no key {', '.join(unknown)} (conditions arch and compiler; it sets settings and env)")
        if recipes.holds(block, host, "", version_ok):
            layer(settings, packages, {k: block[k] for k in ("settings", "env") if k in block}, where,
                  f"{label} (when {' '.join(f'{c}={block[c]}' for c in ('arch', 'compiler') if c in block)})",
                  settable(settings, "base"))


def options(argv: list[str]) -> tuple[str, dict, dict]:
    """The run's mode, settings and recipes, every layer laid. A recipe's release table and its own [[when]] blocks
    lie under the layers, as the recipe does (a layer's `fastjet.patch=""` wins over its release's patch, the command
    line's root.extra over its os = "mac" block's); which release is taken is known only once they are laid: so a first
    pass finds it, and the second lays the layers over each recipe at that release."""
    mode, settings, packages = laid(argv)
    taken = {name: str(packages[name].get("release", "")) for name, recipe in shipped().items()
             if name in packages and ("releases" in recipe or "when" in recipe)}
    return laid(argv, taken) if taken else (mode, settings, packages)


def laid(argv: list[str], taken: dict[str, str] | None = None) -> tuple[str, dict, dict]:
    """options(), one pass: `taken`, each recipe's release, laid first (the second pass)."""
    ORIGINS.clear()
    KIT_CACHE.clear()
    settings = read(CONFIG / "settings.toml")
    packages = copy.deepcopy(shipped())
    mode, given, configs = "build", [], []
    platform = "mac" if MAC else ""             # the fixes under every toolkit (platforms/<platform>/); --platform
    arch = os.uname().machine
    args = list(argv)

    def value(option: str) -> str:
        return args.pop(0) if args and not args[0].startswith("--") else die(f"{option} needs a value")

    while args:
        arg = args.pop(0)
        if arg in ("-h", "--help"):
            print(__doc__.split("\n", 1)[1].rstrip())
            sys.exit(0)
        elif arg in ("-n", "--dry-run"):
            mode = "script"
        elif arg == "--resume":
            settings["_resume"] = True
        elif arg == "--check-urls":
            mode = "urls"
        elif arg == "--sha256":
            mode = "sha256"
        elif arg == "--verify":
            mode = "verify"
        elif arg == "--quick":
            settings["_quick"] = True
        elif arg == "--rebuild-broken":
            settings["_rebuild_broken"] = True
        elif arg == "--rebuild-all":
            settings["_rebuild_all"] = True
        elif arg == "--rebuild":
            settings.setdefault("_rebuild", []).extend(value(arg).replace(",", " ").split())
        elif arg == "--list":
            mode = "list"
            if args and args[0].startswith("@"):                   # --list @kit: that set, and where from
                given.append(("packages", args.pop(0), "="))
                settings["_packages_given"] = settings["_list_kit"] = True
        elif arg == "--toolkits":
            mode = "toolkits"
        elif arg == "--packages-sh":
            mode = "packages-sh"
        elif arg == "--base":
            mode = "base"
        elif arg == "--update-base":
            settings["_update_base"] = True
        elif arg == "--platform":
            platform = value(arg)
        elif arg == "--arch":                                     # the host the [[when]] blocks read (with --platform)
            arch = value(arg)
        elif arg == "--try":                                      # an unlisted release, or one marked broken
            settings["_try"] = True
        elif arg == "--config":
            configs.append(Path(value(arg)))
        elif "=" in arg:
            key, text = arg.split("=", 1)
            given.append((key[:-1], text, "+=") if key.endswith("+") else (key, text, "="))
            if key == "packages":
                settings["_packages_given"] = True
        else:
            die(f"unknown argument '{arg}' (see --help)")
    root = root_of(next((text for key, text, _ in reversed(given) if key == "machine"), settings["machine"]))
    machine_file = root / "machine.toml"
    machine = read(machine_file) if machine_file.is_file() else {}
    if "cluster" in machine:
        die(f"{machine_file}: [cluster] is now [slurm]; the old name is no longer read")
    if unknown := sorted(set(machine) - set(MACHINE_TABLES)):
        die(f"{machine_file}: no table [{'], ['.join(unknown)}] (it has {', '.join(MACHINE_TABLES)})")
    extras = [(file, read(file)) for file in configs]
    for file, data in extras:
        if unknown := sorted(set(data) - set(LAYER_TABLES)):
            die(f"{file}: no table [{'], ['.join(unknown)}] (a --config file has {', '.join(LAYER_TABLES)})")
    # The set asked for: the command line's, else the last --config file's, else machine.toml's, else settings.toml's.
    wanted = next((text for key, text, _ in reversed(given) if key == "packages"),
                  next((d["settings"]["packages"] for _, d in reversed(extras) if "packages" in d.get("settings", {})),
                       machine.get("settings", {}).get("packages", settings["packages"])))
    settings["_want"] = wanted.split() if isinstance(wanted, str) else list(wanted)
    # The base, chosen as the set is. Only conda's: a setting of "system", or a Himinbjorg made before the base
    # (a venv/, no base/), is refused, never switched over silently.
    base = next((text for key, text, _ in reversed(given) if key == "base"),
                next((d["settings"]["base"] for _, d in reversed(extras) if "base" in d.get("settings", {})),
                     machine.get("settings", {}).get("base", settings["base"])))
    if base == "system" or (root / "venv").exists() and not (root / "base").exists():
        die(RETIRED + (f" ({root} has a venv/ and no base/)" if base != "system" else ""))
    if base not in BASES:
        die(f"base is {' or '.join(repr(b) for b in BASES)}, not {base!r}")
    settings["base"] = base
    files = kit_files(root)
    chains = {kit_of(w): kit_chain(kit_of(w), files) for w in settings["_want"] if "@" in w}
    isolated = [kit for kit, chain in chains.items() if any(kit_load(f).get("isolated") for _, f in chain)]
    if len(isolated) > 1:
        die(f"one isolated stack per run: {', '.join('@' + k for k in isolated)}")
    settings["_stack"], settings["_chains"] = (isolated[0] if isolated else ""), chains
    # The host the platform's and the recipes' [[when]] blocks read: its OS and arch, and the base's compiler.
    own = root / "stacks" / settings["_stack"] if settings["_stack"] else root
    meta = settings["_meta"] = conda_meta(own / "base" / ".pixi" / "envs" / "default")
    host = {"os": "mac" if platform == "mac" else "linux", "arch": recipes.arch_of(arch)}
    host["compiler"], host["compiler_version"] = (("clang", meta.get("clang", "")) if host["os"] == "mac"
                                                  else ("gcc", meta.get("gcc", meta.get("gcc_impl_linux-64", ""))))
    settings["_host"] = host
    early, own_when, own_adds = {}, {}, {}                         # each recipe's release table and [[when]] blocks,
    for name, release in (taken or {}).items():                    # under every layer (the second pass)
        p = packages[name]
        def under(target, values, where, name=name):
            lay(target, values, where, FIELDS, where, f"{name}.")
        try:
            if "releases" in p:
                p["release"] = release
                early[name] = recipes.take_release(name, p, under, trying=True)
            elif release:                                          # a recipe of one release: its conditions read it
                p["release"] = release
            if "when" in p:
                own_when[name] = recipes.apply_when(name, p, host, under, version_ok, FIELDS,
                                                    own_adds.setdefault(name, []))
        except recipes.Refused as refusal:
            die(str(refusal))
    custom = root / "recipes.toml"                                 # 0. the machine's own recipes, as standard's
    if custom.is_file():
        data = read(custom)
        if unknown := sorted(set(data) - {"packages"}):
            die(f"{custom}: no table [{'], ['.join(unknown)}] (it holds [packages.<name>], as standard.toml)")
        layer(settings, packages, data, str(custom), "recipes.toml", set())
    data = read(BASE_FILE)                                         # 1. the base's layer (recipes/config/base.toml)
    layer(settings, packages, {k: v for k, v in data.items() if k in LAYER_TABLES}, str(BASE_FILE),
          "base conda", settable(settings, "base"))
    if platform:                                                   # 2. the platform's settings and env, under
        platform_layer(settings, packages, platform, host)         # every toolkit (recipes/config/platforms.toml)
    done: set[Path] = set()
    for kit, chain in chains.items():                              # 3. the toolkits, each after what it extends
        for name, file in chain:
            if file in done or file == STANDARD:                   # (standard.toml is the recipes themselves)
                continue
            done.add(file)
            data = kit_load(file)
            abi = sorted(k for k, v in data.get("settings", {}).items() if k in ABI and v != settings.get(k))
            if abi and kit not in isolated:
                die(f"toolkit @{name} changes {', '.join(abi)}: it must be isolated (isolated = true), "
                    "or its packages would share an install with another ABI")
            layer(settings, packages, data, str(file), f"@{name}", settable(settings, "packages", "base"))
    if machine:                                                    # 4. this machine's
        layer(settings, packages, machine, str(machine_file), "machine.toml", settable(settings))
    for file, data in extras:                                      # 5. --config files
        layer(settings, packages, data, str(file), f"--config {file.name}", settable(settings))
    for key, text, op in given:                                    # 6. the command line wins
        parts = key.split(".")
        if parts[0] == "env" and len(parts) == 2:                  # env.VAR=…: one variable of the build
            settings["env"][parts[1]] = text
            ORIGINS.setdefault(key, []).append("command line")
            continue
        if len(parts) == 3 and parts[1] == "env":                  # <package>.env.VAR=…
            if parts[0] not in packages:
                die(f"no package '{parts[0]}' (--list names them)")
            packages[parts[0]].setdefault("env", {})[parts[2]] = text
            ORIGINS.setdefault(f"{parts[0]}.env", []).append("command line")
            continue
        if len(parts) == 1:
            if key.startswith("_") or key not in settings or isinstance(settings[key], dict):
                die(f"no setting '{key}' (settings.toml)")
            target, field = settings, key
        elif len(parts) == 2 and parts[0] in packages:
            if parts[1] not in FIELDS or parts[1] == "env":
                die(f"a package has no key '{parts[1]}' (recipes/toolkits/standard.toml's header says which)")
            target, field = packages[parts[0]], parts[1]
        else:
            die(f"no package '{parts[0]}' (--list names them)" if len(parts) == 2 else f"no such key '{key}'")
        old = target.get(field, "")
        if op == "+=":
            current = shlex.split(old) if isinstance(old, str) else list(old)
            target[field] = current + coerce(text, [])
        else:
            target[field] = coerce(text, old)
        if key not in ("packages", "machine"):
            ORIGINS.setdefault(key, []).append("command line")
    if settings.get("from", "source") not in FROM:
        die(f"from is {' or '.join(repr(f) for f in FROM)}, not {settings['from']!r}")
    if settings.get("from") == "conda-forge":                      # every recipe conda-forge carries, ready-made,
        for name, p in packages.items():                           # but one a layer gave its own `from`
            if p.get("conda") and "from" not in p:
                p["from"] = "conda-forge"
                ORIGINS.setdefault(f"{name}.from", []).append("from = conda-forge")
    if base == "conda":                                            # 7. what the base holds ready-made stays so
        # (a later run without the toolkit, heimdall stack doctor, heimdall stack status): a recipe no layer gave a `from`,
        # whose conda-forge package is in the base and which the stack has not built, is taken from there.
        held = meta
        settings["_held"] = []                                     # what the base keeps, whatever the run's set
        for name, p in packages.items():
            if (p.get("from", "conda-forge") == "conda-forge" and p.get("conda") and conda_name(p) in held
                    and not (own / "stack" / p.get("install", name)).exists()):
                settings["_held"].append(name)
                if "from" not in p:
                    p["from"] = "conda-forge"
                    ORIGINS.setdefault(f"{name}.from", []).append("the base (ready-made there)")
    # 8. each recipe as this host builds it: its release's table, then its [[when]] blocks (recipe.py)
    settings["_said"] = {}
    for name, p in packages.items():
        def over(target, values, where, name=name):
            lay(target, values, where, FIELDS, where, f"{name}.")
        try:
            said = (early[name] if name in early and "releases" not in p
                    else recipes.take_release(name, p, over, settings.get("_try", False)))
            said["adds"] = list(own_adds.get(name, []))              # what each block laid sets (the installer's)
            said["when"] = own_when.get(name, []) + recipes.apply_when(name, p, host, over, version_ok, FIELDS,
                                                                       said["adds"])
        except recipes.Refused as refusal:
            die(str(refusal))
        settings["_said"][name] = said
    for name, p in packages.items():
        if unknown := sorted(set(p) - FIELDS):
            die(f"[packages.{name}] has no key {', '.join(unknown)}")
        if p.get("kind") not in KINDS:
            die(f"[packages.{name}].kind must be one of {', '.join(KINDS)}")
        if p["kind"] not in ("none", "external") and not p.get("url"):
            die(f"[packages.{name}] has no url")
        if p["kind"] == "external" and not p.get("how"):
            die(f"[packages.{name}] is external: it needs a 'how' (where it comes from)")
        if p.get("group") not in (None, *GROUPS) or p.get("group") == "all":
            die(f"[packages.{name}].group is \"core\" or \"extra\", or none (joins only by name)")
        for other in [*p.get("needs", []), *(gate(key)[0] for key in p.get("optional", {}))]:
            if other not in packages:
                die(f"[packages.{name}] names '{other}', which is not a package")
        if "verify" in p and (wrong := checker().problems(name, p["verify"])):
            die("; ".join(wrong))
        if not isinstance(p.get("exports", {}), dict) or not all(
                isinstance(k, str) and k.isidentifier() and isinstance(v, str) for k, v in p.get("exports", {}).items()):
            die(f"[packages.{name}].exports is a table of variables and their values ({{ LHAPDF_DATA_PATH = \"…\" }})")
        if p.get("from", "source") not in FROM:
            die(f"[packages.{name}].from is {' or '.join(repr(f) for f in FROM)}")
        if p.get("from") == "conda-forge" and not p.get("conda"):
            die(f"[packages.{name}] is taken from conda-forge, but its recipe names no conda package (conda = …): "
                "conda-forge does not carry it; build it from source")
        # conda-forge builds some packages for given C++ standards only (ROOT: 20 or 23). Taken ready-made, such
        # a package sets the stack's standard, so what is built here against it matches (doc:build-fixes); its
        # `conda` pins that build ({cxx_std}). A standard set by a layer and not among them is refused.
        if p.get("from") == "conda-forge" and p.get("conda_std") and settings["cxx_std"] not in p["conda_std"]:
            stds = " or ".join(f"C++{n}" for n in p["conda_std"])
            if "cxx_std" in ORIGINS:
                die(f"{name} from conda-forge is built for {stds}, and cxx_std = {settings['cxx_std']} "
                    f"({', '.join(ORIGINS['cxx_std'])}): build {name} from source, or set cxx_std = {p['conda_std'][0]}")
            settings["cxx_std"] = p["conda_std"][0]
            ORIGINS["cxx_std"] = [f"{name} from conda-forge (built for {stds})"]
    # Where each package is, for {dir_<name>}: built here (stack/<install>), or ready-made in the base.
    settings["_ready"] = sorted(n for n, p in packages.items() if p.get("from") == "conda-forge")
    settings["_installs"] = {n: p.get("install", n) for n, p in packages.items()}
    settings["_releases"] = {n: (str(p.get("release", "")), conda_name(p) if p.get("conda") else "")
                             for n, p in packages.items()}
    return mode, settings, packages


# ── placeholders ───────────────────────────────────────────────────────────────────────────────

def probe(command: list[str]) -> str:
    return subprocess.run(command, capture_output=True, text=True, check=True, encoding="utf-8").stdout.strip()


def ram_kb() -> int:
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") // 1024    # Linux and macOS
    except (ValueError, OSError):
        return 8_000_000


#: Memory one ROOT or Rivet compiler takes at its peak, as root_cores = 0 counts it (the user, 2026-10-25: 12 at
#: once work on the idle 16 GB lab PC).
COMPILER_KB = 1_300_000


def available_kb() -> int:
    """Memory a build may take now: Linux's MemAvailable, what the runs going beside it leave; elsewhere the RAM."""
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1])
    except (OSError, ValueError, IndexError):
        pass
    return ram_kb()


def idle_cpus() -> int:
    """The CPUs this process may use that are not busy now: those it may use (Linux: its affinity), less the
    1-minute load average (runs going beside the build), at least one. In a Slurm job they are the job's own,
    at most $SLURM_CPUS_PER_TASK: the load average is the node's, other users' jobs on other CPUs (V517)."""
    usable = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else (os.cpu_count() or 4)
    if os.environ.get("SLURM_JOB_ID"):
        given = os.environ.get("SLURM_CPUS_PER_TASK", "")
        return max(1, min(usable, int(given)) if given.isdigit() else usable)
    try:
        busy = round(os.getloadavg()[0])
    except OSError:
        busy = 0
    return max(1, usable - busy)


def compilers(s: dict) -> tuple[int, int]:
    """(cores, root_cores): the settings', or for 0 what the machine has free when the build starts (V192):
    every idle CPU, and for ROOT and Rivet one compiler per COMPILER_KB of available memory, at most cores."""
    cores = s["cores"] or idle_cpus()
    return cores, s["root_cores"] or max(1, min(cores, available_kb() // COMPILER_KB))


#: This machine as pixi's release archives and conda's platforms name it.
PIXI_TARGETS = {("Linux", "x86_64"): "x86_64-unknown-linux-musl", ("Linux", "aarch64"): "aarch64-unknown-linux-musl",
                ("Darwin", "arm64"): "aarch64-apple-darwin"}
CONDA_PLATFORMS = {("Linux", "x86_64"): "linux-64", ("Linux", "aarch64"): "linux-aarch64", ("Darwin", "arm64"): "osx-arm64"}


def conda_meta(env: Path) -> dict[str, str]:
    """What is installed in a conda environment: each package's name, with its version and build
    (conda-meta/<name>-<version>-<build>.json; a name may hold dashes, a version and a build do not)."""
    folder = env / "conda-meta"
    out = {}
    for file in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        name, version, build = file.stem.rsplit("-", 2) if file.stem.count("-") >= 2 else (file.stem, "", "")
        out[name] = f"{version}-{build}"
    return out


def spec_name(entry: str) -> str:
    """A base entry's package name: "gsl 2.8.*" → gsl."""
    return entry.split()[0]


def conda_specs(p: dict, c: dict) -> list[str]:
    """A ready-made recipe's entries in the base: its conda-forge package, then what pins its build
    (`conda = ["root", "root_base * cxx{cxx_std}*"]`)."""
    return [expand(entry, c) for entry in (p["conda"] if isinstance(p["conda"], list) else [p["conda"]])]


def conda_name(p: dict) -> str:
    """A ready-made recipe's conda-forge package: the first of its `conda` entries, without a spec."""
    return spec_name(p["conda"][0] if isinstance(p["conda"], list) else p["conda"])


def base_lists(c: dict, kind: str) -> list[str]:
    """recipes/config/base.toml's libraries or tools: every platform's, then this platform's, placeholders filled."""
    data = read(BASE_FILE)["base"]
    entries = [e for group in data.get(kind, {}).values() for e in group]
    entries += data.get("platform", {}).get(c["conda_platform"], {}).get(kind, [])
    return [expand(e, c) for e in entries]


def base_hash(c: dict) -> str:
    """What a package built from source on the base depends on there: the installed versions of the base's
    libraries, its compilers and C++ runtime, and Python (doc:base). A tool's change
    (pandoc, cmake) changes nothing."""
    if not c["conda_meta"]:                                        # not made yet
        return ""
    names = sorted({"python", *map(spec_name, base_lists(c, "libraries"))})
    text = ";".join(f"{n}={c['conda_meta'].get(n, '-')}" for n in names)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def context(s: dict) -> dict:
    """The placeholders every package sees: the settings, and what follows from them."""
    prefix = root_of(s["machine"])
    stack = s.get("_stack", "")                                   # an isolated toolkit's: stacks/<it>/
    base = prefix / "stacks" / stack if stack else prefix
    system, machine = os.uname().sysname, os.uname().machine
    opt, std = s["opt_flags"], s["cxx_std"]
    env = base / "base" / ".pixi" / "envs" / "default"             # the base is the Python environment
    venv, py = str(env), s["base_python"]
    python, pyinc = f"{env}/bin/python", f"{env}/include/python{py}"
    # -isystem joined to its path: rivet-build sorts and dedups its flags word by word (`xargs -n1 | sort -u`),
    # which split "-isystem <path>" and left the bare path on the linker's command line (2026-10-15)
    include, lib = f"-isystem{env}/include", f"-L{env}/lib -Wl,-rpath,{env}/lib"
    ldflags = lib if MAC else f"{lib} -Wl,-rpath-link,{env}/lib"       # (Apple's ld has no -rpath-link)
    cores, root_cores = compilers(s)
    c = {**s, "prefix": str(prefix), "inst": str(base / "stack"), "venv": venv,
         "stash": str(Path(s["downloads"]).expanduser() if s.get("downloads") else prefix / "forge" / "downloads"),
         "sources": str(prefix / "forge" / "src"),
         "forge": str(base / "forge"), "stack": stack,
         "venv_prompt": f"HEP-{stack}" if stack else "HEP",
         "cores": cores, "root_cores": root_cores,
         "python": python, "py": py, "pyxy": py.replace(".", ""), "pyinc": pyinc,
         "cflags": f"{opt} {include}".strip(), "cxxflags": f"{opt} -std=c++{std} {include}".strip(), "ldflags": ldflags,
         "base": str(env), "base_dir": str(base / "base"), "pixi": str(prefix / "forge" / "pixi" / "bin" / "pixi"),
         "pixi_target": PIXI_TARGETS.get((system, machine), ""), "conda_platform": CONDA_PLATFORMS.get((system, machine), ""),
         "conda_meta": conda_meta(env),
         "arch": {"x86_64": "x64"}.get(machine, machine),
         "machine": machine, "dylib": "dylib" if MAC else "so",
         "repo": str(REPO), "cmake_prefix": "",                  # filled in main(): every install folder
         **recipes.compilers(env)}                                 # {cc} {cxx} {fc}: the base's, never a triple
    if not c["conda_platform"]:
        die(f"the base knows no conda platform for {system} {machine}: conda-forge builds none for it")
    c["base_hash"] = base_hash(c)
    ready = set(s.get("_ready", []))
    for name, install in s.get("_installs", {}).items():           # {dir_<package>}: where it is installed,
        key = name.replace("-", "_")                               # {bin_<package>} its programs, and
        c["dir_" + key] = venv if name in ready else f"{c['inst']}/{install}"
        c["bin_" + key] = f"{c['dir_' + key]}/bin"                 # {version_<package>}: the recipe's release,
        release, conda = s.get("_releases", {}).get(name, ("", ""))   # or the base's when it is ready-made
        c["version_" + key] = c["conda_meta"].get(conda, "").split("-")[0] if name in ready and conda else release
    return c


def ready_made(p: dict) -> bool:
    """Installed into the base from conda-forge, not built here."""
    return p.get("from") == "conda-forge"


def twice(p: dict, c: dict) -> bool:
    """Built here while the base holds conda-forge's too (its ROOT and Delphes need its Pythia)."""
    return not ready_made(p) and bool(p.get("conda")) and conda_name(p) in c.get("conda_meta", {})


def first(install: str) -> str:
    """The flags by which an install is linked, and loaded, before the base's copy of it: the base's lib/ is on every
    link line, and the linker looks for what a library needs in -rpath-link's folders before -rpath's."""
    lib = f"{install}/lib"
    return f"-L{lib} -Wl,-rpath,{lib}" + ("" if MAC else f" -Wl,-rpath-link,{lib}")


def scope(name: str, p: dict, c: dict) -> dict:
    """A package's own placeholders on top of the run's."""
    release = str(p.get("release", ""))
    own = {"release": release, "series": release.rpartition(".")[0] or release,
           "src": f"{c['sources']}/{name}", "build": f"{c['forge']}/build/{name}",
           "install": c["venv"] if ready_made(p) else f"{c['inst']}/{p.get('install', name)}"}
    if twice(p, c):
        own["cxxflags"] = f"{first(own['install'])} {c.get('cxxflags', '')}".strip()
    return {**c, **own}


def expand(text: str, k: dict) -> str:
    def one(match: re.Match) -> str:
        if match[1] not in k and match[1] not in os.environ:      # an environment variable: {HOME}
            die(f"no placeholder {{{match[1]}}} (in '{text}')")
        value = k.get(match[1], os.environ.get(match[1]))
        return " ".join(map(str, value)) if isinstance(value, list) else str(value)
    return PLACEHOLDER.sub(one, str(text))


def words(items: list[str], k: dict) -> list[str]:
    """Arguments: each item one word, but an item that is only a list placeholder gives its words."""
    out = []
    for item in items:
        whole = PLACEHOLDER.fullmatch(item)
        if whole and isinstance(k.get(whole[1]), list):
            out += [expand(value, k) for value in k[whole[1]]]
        else:
            out.append(expand(item, k))
    return out


# ── the packages ───────────────────────────────────────────────────────────────────────────────

def stamp(name: str, p: dict, c: dict) -> Path:
    return Path(c["inst"], ".stamps", name + (f"-{p['release']}" if p.get("release") else ""))


def stamp_minutes(name: str, p: dict, c: dict) -> float | None:
    """The minutes its last build here took (its stamp's second line, `minutes=<n>`), or None."""
    file = stamp(name, p, c)
    text = file.read_text(encoding="utf-8") if file.is_file() else ""
    found = re.search(r"^minutes=([\d.]+)$", text, re.M)
    return float(found[1]) if found else None


def estimate(name: str, p: dict, c: dict) -> float | None:
    """A package's build in minutes: its recipe's `minutes`, else its last build's here."""
    return float(p["minutes"]) if p.get("minutes") else stamp_minutes(name, p, c)


def building(name: str, p: dict, c: dict) -> Path:
    """The marker of a build under way: left behind, it says the last attempt did not finish."""
    return stamp(name, p, c).with_name(stamp(name, p, c).name + ".building")


def digest(name: str, p: dict, c: dict) -> str:
    """What a package's build depends on, hashed: its recipe (not where it is downloaded from), the
    ABI, and the lists it installs. Kept in its stamp; a different one means the recipe changed."""
    recipe = {k: p.get(k) for k in ("release", "kind", "args", "extra", "optional", "patch", "strip", "env",
                                     "pre", "post", "install")}
    recipe["abi"] = [c["cxx_std"], c["opt_flags"]]
    if c.get("base_hash") and p.get("kind") in ("autotools", "cmake"):   # built on the base's libraries
        recipe["base"] = c["base_hash"]
    for key, owner in (("python_packages", "python"), ("pdf_sets", "pdfsets"), ("ufo_models", "ufo-models"),
                       ("openloops_processes", "openloops")):
        if name == owner:
            recipe[key] = c.get(key)
    # Its patches by name and content. One is hashed as `patch` always was, named as it was under recipes/patches/,
    # wherever it is now and whichever key gave it; more: each, in order. None: `patch` as the recipe has it.
    patches = recipes.patch_paths(name, p)
    named = [f"recipes/patches/{f.name}" if f.parent in (RECIPES / "patches", recipes.PACKAGES / name) else
             str(f.relative_to(REPO)) for f in patches]
    if len(patches) == 1:
        recipe["patch"] = named[0]
        if patches[0].is_file():
            recipe["patch_sha256"] = sha256_of(patches[0])
    elif patches:
        recipe["patch"], recipe["patches"] = None, named
        recipe["patches_sha256"] = [sha256_of(f) if f.is_file() else "" for f in patches]
    if scripts := recipes.helpers(p):                              # what its commands run of Heimdall's
        recipe["helpers_sha256"] = {str(f.relative_to(REPO)): sha256_of(f) if f.is_file() else "" for f in scripts}
    return hashlib.sha256(json.dumps(recipe, sort_keys=True, default=str).encode()).hexdigest()[:16]


def state(name: str, p: dict, c: dict) -> str:
    """built | changed (the recipe, or the base's libraries, differ from what it was built with) | built (no
    digest) (stamped before digests) | failed (an attempt did not finish) | installed (some other way) |
    ready-made (from conda-forge, in the base) | "" (absent)."""
    if ready_made(p):
        return "ready-made" if conda_name(p) in c.get("conda_meta", {}) else ""
    file = stamp(name, p, c)
    if file.exists():
        kept = file.read_text(encoding="utf-8").partition("\n")[0].strip() if file.stat().st_size else ""
        return "built (no digest)" if not kept else "built" if kept == digest(name, p, c) else "changed"
    if building(name, p, c).exists():
        return "failed"
    marker = p.get("probe", "{install}")
    return "installed" if marker and Path(expand(marker, scope(name, p, c))).exists() else ""


def present(name: str, p: dict, c: dict) -> bool:
    """Built here (stamped), or installed some other way (its probe file is there, and no attempt of
    ours failed in it). A dry run without --resume sees an empty prefix: it prints the whole build."""
    if c.get("fresh"):
        return False
    return state(name, p, c) not in ("", "failed")


def urls_of(name: str, p: dict, c: dict) -> list[str]:
    """A package's URLs: one, or a list of mirrors tried in order."""
    given = p["url"] if isinstance(p["url"], list) else [p["url"]]
    return [expand(url, scope(name, p, c)) for url in given]


def tarball(name: str, p: dict, c: dict) -> tuple[Path, str]:
    """Where the archive goes, and its first URL (the others are mirrors: urls_of)."""
    url = urls_of(name, p, c)[0]
    ending = next((end for end in TARBALLS if any(u.endswith(end) for u in urls_of(name, p, c))), ".tar")
    return Path(c["stash"], f"{name}-{p.get('release', '')}{ending}"), url


def chosen_of(want: list[str], packages: dict, s: dict) -> list[str]:
    """Groups, names and @toolkits (options() resolved them), as package names."""
    out: list[str] = []
    for word in want:
        if word.startswith("@"):
            out += list(kit_set(s["_chains"][word[1:]], packages))
        else:                                                      # <tool>@<toolkit>: the tool, the kit's changes
            out += members(word.partition("@")[0], packages, "packages")
    return list(dict.fromkeys(out))


def checker():
    """recipes/engine/verify.py: a package's checks, and the scan for libraries that no longer resolve."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("heimdall_verify", HERE / "verify.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def shellrc():
    """framework/runner/shellrc.py: the block of `gjallarhorn` and `bifrost` in the user's rc files."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("heimdall_shellrc", REPO / "framework" / "core" / "offices" / "shell.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def shell_block(prefix: Path) -> None:
    """Once a build has set the machine up: `gjallarhorn` and `bifrost` in ~/.bashrc (and ~/.zshrc), for this
    checkout and Himinbjorg. A block another checkout's or root's is left, and said (V143)."""
    rc = shellrc()
    for shell, file in rc.rc_files(Path.home(), os.environ.get("SHELL", "")):
        happened = rc.install(file, rc.block(shell, REPO, prefix), replace=False)
        if happened == "written":
            say(f"{file}: gjallarhorn [title] and bifrost written in, for a new shell (bifrost --shell remove takes them out)")
        elif happened == "another":
            say(f"{file}: its Heimdall block is another checkout's or Himinbjorg's; bifrost --shell install points it here")


def checks(name: str, p: dict, c: dict, env: dict[str, str], quick: bool = False, slow_ok: bool = True) -> list:
    """A package's [[verify]] rows (recipes/engine/verify.py)."""
    k = scope(name, p, c)
    return checker().run(name, p.get("verify", []), lambda text: expand(text, k), f"{c['venv']}/bin/python",
                         env, quick=quick, slow_ok=slow_ok)


def doctor_rows(packages: dict, c: dict, env: dict[str, str], quick: bool = False) -> list:
    """--verify (and `heimdall stack doctor`): every installed package's checks, then each install folder's scan."""
    rows, scanned = [], set()
    v = checker()
    for name, p in packages.items():
        if p["kind"] == "external" or state(name, p, c) in ("", "failed"):
            continue
        rows += checks(name, p, c, env, quick=quick)
        if p.get("url") and not p.get("sha256") and not ready_made(p):   # built from an archive taken on trust (V193)
            rows.append((name, "archive checksum", "n/a", "no sha256 pinned: build_stack.py --sha256 prints it"))
        folder = scope(name, p, c)["install"]
        if p["kind"] != "none" and not ready_made(p) and folder not in scanned:   # each install folder once (ThePEG and Herwig share one)
            scanned.add(folder)
            n, lost = v.scan(Path(folder))
            if n:
                rows.append((name, f"libraries ({Path(folder).name}/)", "FAIL" if lost else "ok",
                             " ".join(lost)[:140] if lost else f"{n} files"))
    return rows


def broken(packages: dict, c: dict) -> dict[str, list[str]]:
    """The installed packages whose programs or libraries need a library that no longer resolves (an OS
    upgrade replaced it), each with what is missing. Packages sharing a folder (ThePEG, Herwig) go
    together."""
    v, out, seen = checker(), {}, {}
    for name, p in packages.items():
        if p["kind"] in ("none", "external") or ready_made(p) or state(name, p, c) in ("", "failed"):
            continue
        folder = scope(name, p, c)["install"]
        if folder not in seen:
            seen[folder] = v.scan(Path(folder))[1]
        if seen[folder]:
            out[name] = seen[folder]
    return out


def note_folder(folder: str, c: dict) -> None:
    """<stack>/.stamps/folders: every install folder a build made here, which env/heimdall_env.sh puts on the
    paths with env/packages.sh's (a recipe of a machine's own toolkit is on no shipped list)."""
    file = Path(c["inst"], ".stamps", "folders")
    have = file.read_text(encoding="utf-8").split() if file.is_file() else []
    if folder not in have:
        file.write_text("\n".join([*have, folder]) + "\n", encoding="utf-8")


def leaves(name: str, p: dict, c: dict, env: dict[str, str]) -> dict[str, str]:
    """The environment `env` once a package is there, for its checks and what is built after it: its `exports`, and,
    where the base holds another of it, its folder first in LDFLAGS (Whizard took the base's Pythia by them)."""
    out = {**env, **exported(name, p, c)}
    if twice(p, c):
        out["LDFLAGS"] = f"{first(scope(name, p, c)['install'])} {env.get('LDFLAGS', '')}".strip()
    return out


def exported(name: str, p: dict, c: dict) -> dict[str, str]:
    """A built package's `exports`, expanded: the variables the shell needs for it."""
    k = scope(name, p, c)
    return {var: expand(str(value), k) for var, value in p.get("exports", {}).items()}


def note_exports(name: str, p: dict, c: dict) -> None:
    """<stack>/.stamps/exports: each built package's `exports`, expanded, one `<package> <VAR> <value>` a line, which
    env/heimdall_env.sh exports after its own defaults (LHAPDF's data folder, where its recipe puts it). A package's
    lines are replaced when it is built again; the others are kept."""
    file = Path(c["inst"], ".stamps", "exports")
    lines = [line for line in (file.read_text(encoding="utf-8").splitlines() if file.is_file() else [])
             if line.split(" ", 1)[0] != name]
    lines += [f"{name} {var} {value}" for var, value in exported(name, p, c).items()]
    if lines or file.is_file():
        file.write_text("".join(line + "\n" for line in lines), encoding="utf-8")


def record_links(name: str, p: dict, c: dict) -> None:
    """Beside a package's stamp, the libraries from outside the stack its binaries link, so a later OS
    upgrade can be traced to what it took away (<stamp>.libs: one line each)."""
    v, folder, found = checker(), Path(scope(name, p, c)["install"]), set()
    for sub in ("bin", "lib", "lib64"):
        for path in sorted((folder / sub).rglob("*")) if (folder / sub).is_dir() else []:
            if len(found) > 400 or path.is_symlink() or not path.is_file() or not v.is_binary(path):
                continue
            for line in v.links_of(str(path)).splitlines():
                words = line.replace("=>", " ").split()
                lib = next((w for w in words if w.startswith("/")), "")
                if lib and not lib.startswith((c["inst"], c["prefix"], "/System/", "/usr/lib/system/")):
                    found.add(lib)
    stamp(name, p, c).with_name(stamp(name, p, c).name + ".libs").write_text(
        "".join(f"{lib}\n" for lib in sorted(found)), encoding="utf-8")


def rebuild_set(names: list[str], packages: dict, c: dict) -> list[str]:
    """--rebuild: the packages named, and every installed package that needs one of them, in turn."""
    for name in names:
        if name not in packages:
            die(f"--rebuild: no package '{name}'")
    out = list(dict.fromkeys(names))
    grew = True
    while grew:
        grew = False
        for name, p in packages.items():
            if name not in out and state(name, p, c) and set(p.get("needs", [])) & set(out):
                out.append(name)
                grew = True
    return out


def plan(s: dict, packages: dict, c: dict) -> tuple[list[str], list[str]]:
    """The packages to go through, in build order, and those of them added because others need them."""
    want = list(s["_want"])
    rebuild = s.get("_rebuild", [])
    if (rebuild or s.get("_rebuild_all")) and not s.get("_packages_given"):   # --rebuild* alone: only those, and theirs
        want = []
    chosen = chosen_of(want, packages, s) + [n for n in rebuild_set(rebuild, packages, c) if n not in want]
    chosen = list(dict.fromkeys(chosen))
    order: list[str] = []

    def visit(name: str, chain: list[str]) -> None:
        if name in order:
            return
        if name in chain:
            die("the needs go round: " + " → ".join([*chain, name]))
        for need in packages[name].get("needs", []):
            if need in chosen or not present(need, packages[need], c):
                visit(need, [*chain, name])
        for other in (gate(key)[0] for key in packages[name].get("optional", {})):   # one in the run goes first,
            if other in chosen:                                    # so its flags apply (YODA after HDF5)
                visit(other, [*chain, name])
        order.append(name)

    for name in packages:                                          # the file's order, needs first
        if name in chosen:
            visit(name, [])
    return order, [n for n in order if n not in chosen]


#: The lines of a failed step's log worth showing first: the errors, not the warnings around them.
ERRORS = re.compile(r"(error:|Error \d+|fatal error|CMake Error|undefined reference to|No such file or directory"
                    r"|command not found|\*\*\* \[|Traceback|Abort trap|Segmentation fault)")
PERCENT = re.compile(r"\[\s*(\d+)%\]")


def minutes(seconds: float) -> str:
    seconds = int(seconds)
    return (f"{seconds // 3600}h {seconds % 3600 // 60:02d}min" if seconds >= 3600
            else f"{seconds // 60}min {seconds % 60:02d}s" if seconds >= 60 else f"{seconds}s")


def log_tail(path: Path, lines: int) -> list[str]:
    try:
        with open(path, "rb") as handle:
            handle.seek(0, os.SEEK_END)
            handle.seek(max(0, handle.tell() - 16384))
            text = handle.read().decode("utf-8", errors="replace")
    except OSError:
        return []
    return [line for line in text.splitlines() if line.strip()][-lines:]


class Progress:
    """On a terminal: a status line for the step under way and a three-line window on its log,
    redrawn twice a second and cleared when the step ends. Elsewhere: nothing."""
    SPIN = "|/-\\"

    def __init__(self, shell: "Shell", step: str):
        self.shell, self.step, self.drawn, self.done = shell, step, 0, threading.Event()
        self.live = sys.stderr.isatty() and not os.environ.get("HEIMDALL_PLAIN")
        self.thread = threading.Thread(target=self.loop, daemon=True)

    def __enter__(self):
        if self.live:
            self.thread.start()
        return self

    def __exit__(self, *exc):
        self.done.set()
        if self.live:
            self.thread.join()
            self.clear()

    def clear(self):
        if self.drawn:
            sys.stderr.write(f"\x1b[{self.drawn}F\x1b[J")
            sys.stderr.flush()
            self.drawn = 0

    def loop(self):
        tick = 0
        while not self.done.wait(0.5):
            width = shutil.get_terminal_size((100, 20)).columns - 2
            tail = log_tail(self.shell.log, 40)
            pct = next((m[1] + "%" for line in reversed(tail) if (m := PERCENT.search(line))), "")
            s = self.shell
            head = (f"  {self.SPIN[tick % 4]} [{s.position}] {s.name}: {self.step}  "
                    f"{minutes(time.monotonic() - s.started)}" + (f"  {pct}" if pct else ""))
            if s.run_plan and s.name in s.run_plan.names:          # a package: its stage, then the whole
                count, fraction = drawn.compiled(tail)
                head = (f"  {self.SPIN[tick % 4]} {s.name}  {self.step}" + (f"  {count}" if count else "") + "\n"
                        + s.run_plan.line(s.name, fraction if self.step == "compile" else None,
                                          s.started, s.log))
            if s.base_watch:                                       # pixi install: its phase, from what it leaves
                label, done = drawn.base_phase(*s.base_watch)
                head = (f"  base  {drawn.bar(done) if done is not None else self.SPIN[tick % 4]}  {label}  "
                        f"{minutes(time.monotonic() - s.started)}")
            lines = [*(h[:width] for h in head.split("\n")), *("    │ " + line[: width - 6] for line in tail[-3:])]
            self.clear()
            sys.stderr.write("\n".join(lines) + "\n")
            sys.stderr.flush()
            self.drawn = len(lines)
            tick += 1


def failure_excerpt(log: Path) -> str:
    """A failed step's log, as much as helps: its first error lines with a line of context, then its end."""
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    hits = [i for i, line in enumerate(lines) if ERRORS.search(line) and "warning" not in line.lower()]
    shown: list[str] = []
    seen: set[int] = set()
    for i in hits[:12]:
        for j in range(max(0, i - 1), min(len(lines), i + 2)):
            if j not in seen:
                seen.add(j)
                shown.append(lines[j])
    end = lines[-15:]
    if shown:
        return "\n".join(["the first errors:", *("  " + line for line in shown), "", "the log's end:",
                          *("  " + line for line in end)])
    return "\n".join(["the log's end:", *("  " + line for line in end)])


def stage(argv: list[str]) -> str:
    """What a build command is, as the progress names it: unpack, patch <file>, configure, compile, install, or
    the program a recipe's pre or post runs."""
    program = Path(argv[0]).name
    if program in ("rm", "mkdir", "tar"):
        return "unpack"
    if program == "patch":
        return f"patch {Path(argv[-1]).name}"
    if program == "configure" or program == "cmake" and "-S" in argv:
        return "configure"
    if program == "make" and "install" in argv or program == "cmake" and "--install" in argv:
        return "install"
    if program == "make" or program == "cmake" and "--build" in argv:
        return "compile"
    return program


class Shell:
    """Runs the build's commands, each into its package's log; for --dry-run, prints them as bash."""

    def __init__(self, script: bool, env: dict[str, str]):
        self.script, self.env, self.name, self.log = script, env, "setup", Path(os.devnull)
        self.position, self.started = "", time.monotonic()
        self.base_watch: tuple[Path, Path, float] | None = None   # the base's lock, conda-meta, when it began
        self.run_plan: drawn.Run | None = None                     # the whole build: [i/n], weighted by minutes

    def run(self, argv: list[str], cwd: str | None = None, env: dict[str, str] | None = None) -> None:
        if self.script:
            line = " ".join([*(f"{key}={shlex.quote(value)}" for key, value in (env or {}).items()),
                             shlex.join(argv)])
            print(f"cd {shlex.quote(cwd)} && {line}" if cwd else line)
            return
        step = stage(argv)
        with open(self.log, "a", encoding="utf-8") as log:
            log.write(f"+ {shlex.join(argv)}\n")
            log.flush()
            with Progress(self, step):
                try:
                    code = subprocess.run(argv, cwd=cwd, env={**self.env, **(env or {})}, stdin=subprocess.DEVNULL,
                                          stdout=log, stderr=subprocess.STDOUT).returncode
                except OSError as error:
                    log.write(f"{error}\n")
                    code = 127
        if code:
            print(failure_excerpt(self.log), file=sys.stderr)
            die(f"{self.name}: '{shlex.join(argv)}' failed; the whole log is {self.log}")


def sha256_of(file: Path) -> str:
    digest = hashlib.sha256()
    with open(file, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def archive_problem(file: Path, sha256: str = "", full: bool = True) -> str | None:
    """Why a file is not the archive it should be, or None. `full`: also list it (tar -t), which
    reads it whole and so finds a cut-off file."""
    if not file.is_file() or not file.stat().st_size:
        return "empty or missing"
    head = file.open("rb").read(512)
    if head.lstrip()[:1] == b"<" or b"<html" in head.lower():
        return "the server sent a web page, not the archive"
    if not head.startswith(MAGIC):
        return f"not an archive (it starts with {head[:8]!r})"
    if sha256 and sha256_of(file) != sha256.lower():
        return f"sha256 differs from the recipe's ({sha256[:12]}…)"
    if full:
        listing = (["unzip", "-tq", str(file)] if head.startswith(b"PK") else ["tar", "-tf", str(file)])
        check = subprocess.run(listing, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8")
        if check.returncode:
            return "cut off or damaged: " + (check.stderr.strip().splitlines() or ["tar -t failed"])[-1]
    return None


def download(file: Path, url: str, watch: "drawn.Downloads | None" = None) -> str | None:
    """One URL into `file`, resuming a partial .part and retrying; None, or why it failed. `watch` is told its bytes
    as they come (the server's Content-Length, and a resumed .part's size)."""
    part = file.with_name(file.name + ".part")
    error = "no attempt"
    for attempt in range(ATTEMPTS):
        if attempt:
            time.sleep(BACKOFF * 2 ** (attempt - 1))
        have = part.stat().st_size if part.exists() else 0
        headers = {"User-Agent": "build_stack.py"} | ({"Range": f"bytes={have}-"} if have else {})
        try:
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                resumed = have and response.status == 206
                expected = response.headers.get("Content-Length")
                if watch:
                    watch.start(file.name, int(expected) + (have if resumed else 0) if expected else None,
                                have if resumed else 0)
                with open(part, "ab" if resumed else "wb") as out:
                    while chunk := response.read(1 << 16):
                        out.write(chunk)
                        if watch:
                            watch.add(file.name, len(chunk))
                if expected and part.stat().st_size < int(expected) + (have if resumed else 0):
                    raise http.client.IncompleteRead(b"", int(expected))
            part.replace(file)
            return None
        except urllib.error.HTTPError as failure:
            if failure.code == 416 and part.exists():              # a range past the end: the .part is whole
                part.replace(file)
                return None
            error = f"HTTP {failure.code} {failure.reason}"
            if failure.code in (403, 404, 410):                    # no point retrying a missing file
                break
        except (OSError, ValueError, http.client.HTTPException) as failure:   # IncompleteRead included
            error = f"{type(failure).__name__}: {failure}"
    return error


def fetch(items: list[tuple[Path, list[str], str]], shell: Shell) -> None:
    """Every archive the run needs, four at a time, before anything is built: kept only when it is
    one (archive_problem). An archive already there is checked the same way, and fetched again when
    it is not one."""
    if shell.script:
        for file, urls, sha256 in items:
            f = shlex.quote(str(file))
            tries = " || ".join(f"curl -fL -C - --retry 5 --retry-all-errors -o {f}.part {shlex.quote(u)}"
                                for u in urls)
            check = (f" && echo {shlex.quote(sha256)}' '{f}.part | sha256sum -c -" if sha256 else "")
            print(f"[ -s {f} ] || {{ {{ {tries}; }} && tar -tf {f}.part > /dev/null{check} && mv {f}.part {f}; }}")
        return
    todo = []
    for file, urls, sha256 in items:
        if file.exists() and (problem := archive_problem(file, sha256)):
            say(f"{file.name}: {problem}; fetching it again")
            file.unlink()
        if not file.exists():
            todo.append((file, urls, sha256))
    if not todo:
        return
    say(f"downloading {len(todo)} archive{'s' if len(todo) > 1 else ''}, four at a time, into {todo[0][0].parent}")
    watch = drawn.Downloads(drawn.Board(), len(todo))

    def get(item: tuple[Path, list[str], str]) -> str | None:
        file, urls, sha256 = item
        reasons = []
        for url in urls:
            if failure := download(file, url, watch):
                reasons.append(f"{url}: {failure}")
                continue
            if problem := archive_problem(file, sha256):
                reasons.append(f"{url}: {problem}")
                file.unlink()
                file.with_name(file.name + ".part").unlink(missing_ok=True)
                continue
            watch.done(file.name, "sha256 ok" if sha256 else "an archive (no sha256 to check)")
            return None
        watch.done(file.name, f"✗ {len(urls)} source{'s' if len(urls) > 1 else ''} failed")
        return f"{file.name}: " + "; ".join(reasons)

    with ThreadPoolExecutor(4) as pool:
        errors = [error for error in pool.map(get, todo) if error]
        watch.board.clear()
        if errors:
            die(f"downloads failed (set <package>.url=…, or put the archive in {Path(todo[0][0]).parent} yourself):\n  "
                + "\n  ".join(errors))


def check_urls(order: list[str], packages: dict, c: dict) -> None:
    """--check-urls: each chosen package's URLs asked for their headers (nothing downloaded), and what
    answered: an archive, a web page, or nothing."""
    bad = 0
    for name in order:
        p = packages[name]
        if p["kind"] in ("none", "external"):
            continue
        answered = False
        for url in urls_of(name, p, c):
            try:
                request = urllib.request.Request(url, headers={"User-Agent": "build_stack.py", "Range": "bytes=0-511"})
                with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                    head = response.read(512)
                    kind = ("web page" if head.lstrip()[:1] == b"<" else "archive" if head.startswith(MAGIC)
                            else "unknown content")
                    size = response.headers.get("Content-Range", "").rpartition("/")[2] or "?"
            except urllib.error.HTTPError as failure:
                kind, size = f"HTTP {failure.code}", "-"
            except (OSError, ValueError, http.client.HTTPException) as failure:
                kind, size = type(failure).__name__, "-"
            ok = kind == "archive"
            answered |= ok
            size = size if size not in ("0", "") else "?"
            print(f"{'ok  ' if ok else 'dead'} {name:13} {kind:15} {size:>11}  {url}")
        if not answered:
            bad += 1
            print(f"BAD  {name}: no URL answers with an archive")
        if p.get("url") and not p.get("sha256"):              # what is fetched is then taken on trust (V193)
            print(f"note {name}: no sha256 pinned: once it is downloaded, python3 recipes/engine/build_stack.py --sha256 "
                  "prints the line")
    if bad:
        die(f"{bad} package(s) cannot be downloaded: set <package>.url=…")


# A rebuild installs into an empty folder: the old install is moved aside before the first package installing there
# is configured (so its configure finds nothing stale: Rivet's found HepMC3's old lib64/ beside the new lib/), and
# removed once the last succeeds. An aside a failed try left is the older install: it is kept, the half-made one goes.
ASIDE = 'if [ -e "$1" ]; then if [ -e "$1.old" ]; then rm -rf "$1"; else mv "$1" "$1.old"; fi; fi'


def aside(folder: str) -> list[str]:
    return ["bash", "-c", ASIDE, "aside", folder]


def sharing(name: str, packages: dict, todo: list[str], c: dict) -> tuple[list[str], list[str]]:
    """The packages that install into `name`'s folder (ThePEG and Herwig share one): (those this run builds, in
    order; those it does not build that are there)."""
    folder = scope(name, packages[name], c)["install"]
    shared = [n for n, q in packages.items() if q["kind"] in ("autotools", "cmake") and not ready_made(q)
              and scope(n, q, c)["install"] == folder]
    return [n for n in todo if n in shared], [n for n in shared if n not in todo and present(n, packages[n], c)]


def build(name: str, p: dict, c: dict, shell: Shell, have: set[str]) -> None:
    k = scope(name, p, c)
    kind = p["kind"]
    if kind != "none":
        into = k["install"] if kind == "unpack" else k["src"]      # afresh, so a failed try leaves nothing
        shell.run(["rm", "-rf", into])
        shell.run(["mkdir", "-p", into])
        if kind == "cmake":                                         # its cache too: what a failed configure found
            shell.run(["rm", "-rf", k["build"]])                    # (in /usr, say) is found again from scratch
        shell.run(["tar", "xf", str(tarball(name, p, c)[0]), "-C", into, f"--strip-components={p.get('strip', 1)}"])
    where = {"unpack": k["install"], "none": c["prefix"]}.get(kind, k["src"])
    chosen = ", ".join(ORIGINS.get(f"{name}.patches", []) + ORIGINS.get(f"{name}.patch", [])) or "its recipe"
    for file in recipes.patch_paths(name, p):                      # each in order; one that fails stops the build
        if not file.is_file() and not shell.script:                # naming it, the release, and what chose it
            die(f"{name} {p.get('release', '')}: no patch {file} (named by {chosen})")
        try:
            shell.run(["patch", "-d", where, "-p0", "-i", str(file)])
        except SystemExit as failure:
            die(f"{name} {p.get('release', '')}: the patch {file.name} did not apply (named by {chosen})",
                re.sub(r"\x1b\[[0-9;]*m", "", str(failure.code)).removeprefix("heimdall: "))
    env = {key: expand(value, k) for key, value in p.get("env", {}).items()}
    for text in p.get("pre", []):
        shell.run(words(shlex.split(text), k), where, env)
    extra = p.get("extra", [])
    args = words([*p.get("args", []), *(shlex.split(extra) if isinstance(extra, str) else extra)], k)
    for key, extra in p.get("optional", {}).items():               # "<package> [version spec]": its args when it
        other, spec = gate(key)                                    # is installed or in the run, at such a version
        if other in have and version_ok(k.get("version_" + other.replace("-", "_"), ""), spec):
            args += words(extra, k)
    jobs = f"-j{expand(str(p.get('cores', '{cores}')), k)}"                 # make's and cmake's: compilers at once
    if kind == "autotools":
        shell.run(["./configure", f"--prefix={k['install']}", *args], k["src"], env)
        shell.run(["make", jobs], k["src"], env)
        shell.run(["make", "install"], k["src"], env)
    elif kind == "cmake":
        if c.get("base_hash") and not MAC:                         # on the base: nothing of the OS's /usr, whose
            args = [*BASE_CMAKE, *args]                           # headers its compiler never sees
        # lib/, never lib64/ (CMake's choice on a RHEL-like OS): what needs it names <install>/lib (Pythia's
        # configure found no HepMC3 in hepmc3/lib64 on hpc)
        shell.run(["cmake", "-S", k["src"], "-B", k["build"], f"-DCMAKE_INSTALL_PREFIX={k['install']}",
                   "-DCMAKE_INSTALL_LIBDIR=lib", "-DCMAKE_BUILD_TYPE=Release", f"-DCMAKE_CXX_STANDARD={c['cxx_std']}",
                   *args], env=env)
        shell.run(["cmake", "--build", k["build"], jobs], env=env)
        shell.run(["cmake", "--install", k["build"]], env=env)
    for text in p.get("post", []):
        shell.run(words(shlex.split(text), k), where, env)


# ── the base (base = "conda"; doc:base) ─────────────────────────────────────────

def check_ready_made(order: list[str], packages: dict) -> None:
    """A package taken ready-made brings what it needs from conda-forge too: so what it needs must not be
    built here as well (two FastJets, conda-forge's and the stack's), when conda-forge carries it."""
    for name in order:
        if not ready_made(packages[name]):
            continue
        for need in packages[name].get("needs", []):
            other = packages[need]
            if other.get("conda") and not ready_made(other):
                die(f"{name} from conda-forge brings its own {conda_name(other)}, and {need} would be built "
                    f"here too: take {need} from conda-forge as well ([packages.{need}] from = \"conda-forge\"), "
                    f"or build {name} from source")


def base_entries(order: list[str], packages: dict, c: dict) -> dict[str, str]:
    """The base's packages for this run, by name, each with its version spec ("*": any): Python, then
    recipes/config/base.toml's libraries and tools, the Python packages, what the run's recipes (and those built
    here before) need in the base, the ready-made recipes (the run's, and those the base holds), and
    base_packages. A later entry's spec wins over an earlier "*". A spec may
    name a build after its version ("root_base * cxx20*")."""
    entries = [f"python {c['py']}.*", *base_lists(c, "libraries"), *base_lists(c, "tools"),
               *(CONDA_NAMES.get(n, n) for n in c["python_packages"])]
    # The run's recipes, and what the base and the stack hold already: a run of another set (a later
    # --base, `bifrost`) must not take out a ready-made package, or a library a built one needs.
    for name, p in packages.items():
        if ready_made(p) and (name in order or name in c.get("_held", ())):
            entries += conda_specs(p, c)
        elif not ready_made(p) and p.get("base") and (name in order or stamp(name, p, c).exists()):
            entries += [expand(e, c) for e in p["base"]]
    entries += [expand(e, c) for e in c["base_packages"]]
    out: dict[str, str] = {}
    for entry in entries:
        name, _, spec = entry.strip().partition(" ")
        spec = spec.strip() or "*"
        if spec != "*" or name not in out:
            out[name] = spec
    return out


def manifest_text(order: list[str], packages: dict, c: dict) -> str:
    """base/pixi.toml: the base as a pixi workspace, for this machine's platform."""
    channels = read(BASE_FILE)["base"]["channels"]
    lines = ["# base/pixi.toml: Himinbjorg's base, written by recipes/engine/build_stack.py from recipes/config/base.toml,",
             "# settings.toml's python_packages and base_packages, and the run's recipes. Change those, not this:",
             "# the next build writes it again (docs/stable/setup/base.md).",
             "[workspace]", 'name = "heimdall-base"',
             "channels = [" + ", ".join(json.dumps(ch) for ch in channels) + "]",
             f"platforms = [{json.dumps(c['conda_platform'])}]", ""]
    if c.get("base_glibc") and c["conda_platform"].startswith("linux"):     # the floor the solve keeps to (19 P3)
        lines += ["[system-requirements]", f"libc = {{ family = \"glibc\", version = {json.dumps(str(c['base_glibc']))} }}", ""]
    lines.append("[dependencies]")
    for name, spec in base_entries(order, packages, c).items():
        version, _, build = spec.partition(" ")                    # "* cxx20*": a version, then a build
        value = (f"{{ version = {json.dumps(version)}, build = {json.dumps(build.strip())} }}" if build.strip()
                 else json.dumps(spec))
        lines.append(f"{json.dumps(name) if not re.fullmatch(r'[A-Za-z0-9_-]+', name) else name} = {value}")
    pypi: dict[str, str] = {}
    for entry in (*read(BASE_FILE)["base"].get("pypi", []), *c.get("base_pypi", [])):       # the machine's spec wins
        name, _, spec = expand(entry, c).strip().partition(" ")
        pypi[name] = spec.strip() or "*"
    if pypi:                                                       # PyPI's, solved by pixi (uv) against the above
        lines += ["", "[pypi-dependencies]"]
        lines += [f"{name if re.fullmatch(r'[A-Za-z0-9_-]+', name) else json.dumps(name)} = {json.dumps(spec)}"
                  for name, spec in pypi.items()]
    return "\n".join(lines) + "\n"


def activate_text(c: dict) -> str:
    """base/activate.sh: the base in a shell, as conda activates an environment (its activate.d scripts:
    the compilers' CC, CXX, FC …), less the compile flags, which the build and rules.mk set themselves.
    gjallarhorn.sh sources it (recorded, so `heimdall quit` takes it out); the build reads what it sets. base/pkgconfig/
    (pkgconfig_files) is on PKG_CONFIG_PATH."""
    pc = shlex.quote(str(Path(c["base_dir"], "pkgconfig")))
    return (f"# base/activate.sh: the base's environment, written by recipes/engine/build_stack.py; gjallarhorn.sh sources it.\n"
            f"export CONDA_PREFIX={shlex.quote(c['base'])}\n"
            'case ":${PATH-}:" in *":$CONDA_PREFIX/bin:"*) ;; *) export PATH="$CONDA_PREFIX/bin${PATH:+:$PATH}" ;; esac\n'
            f'case ":${{PKG_CONFIG_PATH-}}:" in *":"{pc}":"*) ;; '
            f'*) export PKG_CONFIG_PATH={pc}"${{PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}}" ;; esac\n'
            'for _heimdall_f in "$CONDA_PREFIX"/etc/conda/activate.d/*.sh; do [ -r "$_heimdall_f" ] && . "$_heimdall_f"; done\n'
            "unset _heimdall_f " + " ".join(CONDA_FLAGS) + "\n")


def pkgconfig_files(c: dict) -> dict[str, str]:
    """base/pkgconfig/<name>.pc for each of recipes/config/base.toml's [base.pkgconfig] whose package is in the base:
    the pkg-config files conda-forge's packages lack, at the version installed."""
    out = {}
    for name, entry in read(BASE_FILE)["base"].get("pkgconfig", {}).items():
        installed = c["conda_meta"].get(entry["package"], "")
        if installed:
            out[name] = (f"# written by recipes/engine/build_stack.py: conda-forge's {entry['package']} ships no {name}.pc\n"
                         f"Name: {name}\nDescription: {entry['package']}, from the base\n"
                         f"Version: {installed.split('-')[0]}\nCflags: {expand(entry.get('cflags', ''), c)}\n"
                         f"Libs: {expand(entry.get('libs', ''), c)}\n")
    return out


def activation(c: dict, env: dict[str, str]) -> dict[str, str]:
    """The build's environment with the base activated: `env` (the user's, cleaned), as base/activate.sh
    leaves it."""
    done = subprocess.run(["bash", "-c", f"source {shlex.quote(str(Path(c['base_dir'], 'activate.sh')))} "
                           ">/dev/null 2>&1; env -0"], env=env, capture_output=True)
    if done.returncode:
        die(f"the base's activation failed: {done.stderr.decode(errors='replace').strip()[-300:]}")
    out = dict(item.split("=", 1) for item in done.stdout.decode(errors="replace").split("\0") if "=" in item)
    for name in ("PWD", "OLDPWD", "SHLVL", "_"):
        out.pop(name, None)
    return out


def pixi_env(c: dict) -> dict[str, str]:
    """pixi's own places, in Himinbjorg's forge/: its settings and its package cache."""
    return {"PIXI_HOME": str(Path(c["pixi"]).parent.parent), "PIXI_CACHE_DIR": f"{c['stash']}/conda",
            "RATTLER_CACHE_DIR": f"{c['stash']}/conda"}


def place_pixi(archive: Path, binary: Path, release: str) -> None:
    """pixi's program out of its release archive, and its release beside it (`.release`): the base's pixi."""
    import tarfile
    binary.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive) as tar:
        member = next((m for m in tar.getmembers() if m.isfile() and Path(m.name).name == "pixi"), None)
        if member is None:
            die(f"{archive.name} holds no pixi program")
        binary.write_bytes(tar.extractfile(member).read())
    binary.chmod(0o755)
    binary.with_name(".release").write_text(release + "\n", encoding="utf-8")


def pixi_python(c: dict) -> Path:
    """forge/pixi/bin/bootstrap-python: pixi's Python 3.12, pixi's places as pixi_env sets them (install.sh's,
    once the base's pixi is there; a Slurm job runs the same line)."""
    env, binary = pixi_env(c), Path(c["pixi"])
    wrapper = binary.with_name("bootstrap-python")
    wrapper.write_text("#!/bin/sh\n# written by install.py: pixi's Python, with pixi's places as build_stack.py sets them\n"
                       f"export PIXI_HOME='{env['PIXI_HOME']}' PIXI_CACHE_DIR='{env['PIXI_CACHE_DIR']}' "
                       f"RATTLER_CACHE_DIR='{env['RATTLER_CACHE_DIR']}'\n"
                       f"exec '{binary}' exec --spec python=3.12 -- python \"$@\"\n", encoding="utf-8")
    wrapper.chmod(0o755)
    return wrapper


def make_base(s: dict, c: dict, packages: dict, order: list[str], shell: Shell) -> None:
    """The base: pixi fetched (once; checked against recipes/config/base.toml's sha256), base/pixi.toml written,
    `pixi install` (or `pixi update` first, with --update-base), base/activate.sh written."""
    conf = read(BASE_FILE)["pixi"]
    target, release = c["pixi_target"], conf["release"]
    if not target or target not in conf.get("sha256", {}):
        die(f"pixi has no release for {os.uname().sysname} {os.uname().machine} here (recipes/config/base.toml): no base can be made on this machine")
    archive = Path(c["stash"], f"pixi-{release}-{target}.tar.gz")
    binary, mark = Path(c["pixi"]), Path(c["pixi"]).with_name(".release")
    shell.name, shell.log = "base", Path(c["forge"], "logs", "base.log")
    say(f"the base (conda-forge, made by pixi {release}) → {c['base_dir']}")
    if shell.script or not (binary.is_file() and mark.is_file() and mark.read_text(encoding="utf-8").strip() == release):
        fetch([(archive, [expand(conf["url"], {"release": release, "target": target})], conf["sha256"][target])], shell)
        if shell.script:
            print(f"mkdir -p {shlex.quote(str(binary.parent))} && tar -xzf {shlex.quote(str(archive))} -O pixi "
                  f"> {shlex.quote(str(binary))} && chmod +x {shlex.quote(str(binary))}")
        else:
            place_pixi(archive, binary, release)
    manifest = Path(c["base_dir"], "pixi.toml")
    text = manifest_text(order, packages, c)
    if shell.script:
        print(f"mkdir -p {shlex.quote(c['base_dir'])}\ncat > {shlex.quote(str(manifest))} <<'EOF'\n{text}EOF")
    elif not manifest.is_file() or manifest.read_text(encoding="utf-8") != text:
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(text, encoding="utf-8")
    env = pixi_env(c)
    if not shell.script:
        Path(env["PIXI_CACHE_DIR"]).mkdir(parents=True, exist_ok=True)
        shell.log.write_text("", encoding="utf-8")
    shell.position, shell.started = "base", time.monotonic()
    if s.get("_update_base"):
        shell.run([str(binary), "update", "--manifest-path", str(manifest)], env=env)
    pixi_install(shell, [str(binary), "install", "--manifest-path", str(manifest)], env,
                 (manifest.with_name("pixi.lock"), Path(c["base"], "conda-meta")), int(s["base_tries"]), int(s["base_wait"]))
    activate = Path(c["base_dir"], "activate.sh")
    if shell.script:
        print(f"cat > {shlex.quote(str(activate))} <<'EOF'\n{activate_text(c)}EOF")
    else:
        activate.write_text(activate_text(c), encoding="utf-8")
        c["conda_meta"] = conda_meta(Path(c["base"]))
        c["base_hash"] = base_hash(c)
        folder = Path(c["base_dir"], "pkgconfig")
        folder.mkdir(exist_ok=True)
        for name, text in pkgconfig_files(c).items():
            Path(folder, f"{name}.pc").write_text(text, encoding="utf-8")
        say(f"the base: {len(c['conda_meta'])} packages, Python {c['conda_meta'].get('python', '?').split('-')[0]}, "
            f"in {minutes(time.monotonic() - shell.started)}")


def pixi_install(shell: Shell, install: list[str], env: dict[str, str], watch: tuple[Path, Path], tries: int,
                 wait: int) -> None:
    """`pixi install`, tried `tries` times: a stream cut from conda-forge (job 173438, after 79 min) fails a try, not
    the build. `wait` seconds before the second try, doubled before each next one; each retry said, and in the log."""
    if shell.script:
        line = " ".join([*(f"{key}={shlex.quote(value)}" for key, value in env.items()), shlex.join(install)])
        pause = f"$(( {wait} * 2 ** (try - 1) ))"
        print(f"for try in $(seq {tries}); do {line} && break; [ \"$try\" -lt {tries} ] || exit 1; "
              f"echo \"pixi install failed (try $try of {tries}): again in {pause} s\" >&2; sleep {pause}; done")
        return
    for n in range(1, tries + 1):
        shell.base_watch = (*watch, time.time())
        try:
            shell.run(install, env=env)
            return
        except SystemExit:
            if n >= tries:
                raise
            said = f"pixi install failed (try {n} of {tries}): again in {wait * 2 ** (n - 1)} s"
            with open(shell.log, "a", encoding="utf-8") as log:
                log.write(f"{said}\n")
            say(f"the base: {said}")
            time.sleep(wait * 2 ** (n - 1))
        finally:
            shell.base_watch = None


def environment(s: dict, c: dict, packages: dict) -> tuple[dict[str, list[str]], dict[str, str]]:
    """The build's paths (each install's bin/, lib/ and lib64/ and Python directory; the venv first) and [env].
    lib64/ as env/heimdall_env.sh has it: CMake installs there on a RHEL-like OS (HepMC3 on hpc, where Rivet's
    checks then found no libHepMC3.so.4)."""
    dirs = dict.fromkeys(f"{c['inst']}/{p.get('install', n)}" for n, p in packages.items() if p["kind"] != "none")
    paths = {"PATH": [f"{c['venv']}/bin", *(f"{d}/bin" for d in dirs)],
             "DYLD_LIBRARY_PATH" if MAC else "LD_LIBRARY_PATH": [f"{d}/{sub}" for d in dirs for sub in ("lib", "lib64")],
             "PYTHONPATH": [*(f"{d}/lib/python{c['py']}/site-packages" for d in dirs),
                            *(f"{d}/lib" for d in dirs)]}             # ROOT's and Pythia's modules sit in lib/
    return paths, {key: expand(value, c) for key, value in s["env"].items()}


#: The user's environment the build keeps: the rest (ROOTSYS, LD_LIBRARY_PATH, PYTHONPATH, another
#: stack's paths, a venv or conda) never reaches a configure script.
KEEP_ENV = ("HOME", "USER", "LOGNAME", "SHELL", "TERM", "TMPDIR", "LANG", "TZ", "DISPLAY", "SSH_AUTH_SOCK",
            "http_proxy", "https_proxy", "no_proxy", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "ALL_PROXY",
            "SSL_CERT_FILE", "SSL_CERT_DIR", "CURL_CA_BUNDLE", "REQUESTS_CA_BUNDLE",
            "CC", "CXX", "FC", "F77", "SUDO_ASKPASS",
            "OMPI_ALLOW_RUN_AS_ROOT", "OMPI_ALLOW_RUN_AS_ROOT_CONFIRM")      # an image's build is root (heimdall.def)
KEEP_PREFIXES = ("LC_", "XDG_")
#: Programs that mark another HEP stack's bin/ on PATH: such an entry is left out of the build's PATH.
FOREIGN = ("root-config", "thisroot.sh", "rivet-config", "yoda-config", "pythia8-config", "lhapdf-config",
           "fastjet-config", "HepMC3-config", "geant4-config")
#: System folders that may hold such a program (Homebrew's formulae): kept, and the preflight warns.
SYSTEM_BINS = ("/usr/bin", "/bin", "/usr/sbin", "/sbin", "/usr/local/bin", "/opt/homebrew/bin")


def clean_environment(c: dict) -> tuple[dict[str, str], list[str]]:
    """The user's environment, cleaned for the build: what KEEP_ENV keeps, and PATH without another
    stack's bin/ or the active venv's. Returns it, and what was left out (to say once)."""
    env = {k: v for k, v in os.environ.items() if k in KEEP_ENV or k.startswith(KEEP_PREFIXES)}
    dropped = sorted(k for k in ("ROOTSYS", "LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH", "DYLD_FALLBACK_LIBRARY_PATH",
                                 "PYTHONPATH", "CMAKE_PREFIX_PATH", "PKG_CONFIG_PATH", "CPATH", "LIBRARY_PATH",
                                 "VIRTUAL_ENV", "CONDA_PREFIX", "LHAPDF_DATA_PATH") if os.environ.get(k))
    own = c["inst"]
    venv = os.environ.get("VIRTUAL_ENV", "")
    kept = []
    for entry in os.environ.get("PATH", "").split(":"):
        if not entry or entry in kept:
            continue
        foreign = (venv and entry.startswith(venv)) or (os.environ.get("CONDA_PREFIX") and entry.startswith(os.environ["CONDA_PREFIX"]))
        if not foreign and entry not in SYSTEM_BINS and not entry.startswith(own):
            foreign = any(Path(entry, name).exists() for name in FOREIGN)
        if foreign or entry.startswith(own):                       # the stack's own come first, from paths
            dropped.append(f"PATH:{entry}")
            continue
        kept.append(entry)
    env["PATH"] = ":".join(kept)
    return env, dropped


def preflight(s: dict, c: dict, order: list[str]) -> None:
    """What will cause trouble, said before anything is downloaded."""
    if MAC and not os.environ.get("HEIMDALL_INSTALL_SH"):
        die("on macOS, build through ./install.sh (it checks Xcode's tools and finds or fetches the Python that runs "
            "this): ./install.sh --yes " + " ".join(sys.argv[1:]))
    notes = []
    if os.environ.get("ROOTSYS"):
        notes.append(f"ROOTSYS={os.environ['ROOTSYS']} is set by your shell: the build leaves it out "
                     "(remove it from your shell's startup file, or ROOT's own builds may trip on it)")
    if shutil.which("brew"):
        listed = subprocess.run(["brew", "list", "--formula", "-1"], capture_output=True, text=True, encoding="utf-8").stdout.split()
        clash = sorted(set(listed) & {"root", "hepmc3", "fastjet", "lhapdf", "pythia", "yoda", "rivet", "herwig",
                                       "thepeg", "sherpa", "geant4", "delphes"})
        if clash:
            notes.append(f"Homebrew has HEP formulae of its own ({' '.join(clash)}): their headers sit in "
                         "the build's search path; `brew uninstall` them, or expect mixed versions")
    free = shutil.disk_usage(Path(c["prefix"]) if Path(c["prefix"]).exists() else Path.home()).free / 2**30
    if free < 25 and not c.get("fresh"):
        notes.append(f"{free:.0f} GB free where the stack goes: the core needs about 20 GB while building")
    for note in notes:
        say(f"preflight: {note}")


def show(order: list[str], added: list[str], packages: dict, c: dict, s: dict) -> None:
    """Every package: built here (stamped) or installed otherwise, and whether this run builds it. With
    --list @<toolkit>, that set alone, why each package is in, and which layer changed which value."""
    rebuild = set(c.get("rebuild", []))
    why = {}
    for word in s["_want"]:
        why.update({n: r for n, r in kit_set(s["_chains"][word[1:]], packages).items() if n not in why}
                   if word.startswith("@") else {n: word for n in members(word.partition("@")[0], packages, "packages")
                                                 if n not in why})
    shown = order if s.get("_list_kit") else list(packages)
    print(f"{'package':13} {'release':10} {'group':6} {'state':18} {'this run':9} " + ("why" if s.get("_list_kit") else "needs"))
    for name in shown:
        p = packages[name]
        now = "external" if p["kind"] == "external" else state(name, p, c)
        run = ("rebuild" if name in rebuild else "conda" if name in order and ready_made(p) and not now
               else "build" if name in order and now in ("", "failed") and p["kind"] != "external" and not ready_made(p)
               else "")
        flag = " (recipe not yet proven by a build)" if p.get("status") == "new" else ""
        if s.get("_list_kit"):
            reason = why.get(name) or "needed by " + ", ".join(n for n in order if name in packages[n].get("needs", []))
        else:
            reason = " ".join(p.get("needs", []))
        release = str(p.get("release", "—"))
        if ready_made(p):                                          # conda-forge's version, once it is in the base
            release = c["conda_meta"].get(conda_name(p), "conda-").split("-")[0] or "(conda)"
        print(f"{name:13} {release:10} {p.get('group') or '-':6} {now:18} {run:9} {reason}{flag}")
        if s.get("_list_kit"):
            said = s.get("_said", {}).get(name, {})
            if said.get("listed"):                                 # its releases; the one taken, and how it stands
                others = ", ".join(r for r in said["listed"] if r != str(p.get("release")))
                print(f"{'':15}release {p.get('release')} ({said['status']}{': ' + said['why'] if said['why'] else ''})"
                      + (f"; also listed: {others}" if others else "") + (f"; {said['note']}" if said["note"] else ""))
            for block in said.get("when", []):
                print(f"{'':15}{block}: laid")
            for key, labels in ORIGINS.items():
                if key.startswith(name + "."):
                    print(f"{'':15}{key.split('.', 1)[1]} ← {', '.join(labels)}")
    if s.get("_list_kit"):
        for key, labels in ORIGINS.items():
            if key.split(".")[0] not in packages:                   # a setting, or env.<VAR>
                now = s["env"].get(key[4:], "") if key.startswith("env.") else s.get(key, "")
                print(f"setting  {key} = {now} ← {', '.join(labels)}")
        print("layers:  standard.toml, " + ", ".join(s.get("_layers", []))
              + (", command line" if any("command line" in v for v in ORIGINS.values()) else ""))
    print(base_line(c))


def base_line(c: dict) -> str:
    """What the stack is built with: the base (its prefix, Python, how many packages)."""
    if not c["conda_meta"]:
        return f"base:    conda-forge, not made yet ({c['base_dir']}): the next build makes it"
    python = c["conda_meta"].get("python", "?").split("-")[0]
    return f"base:    conda-forge, {len(c['conda_meta'])} packages, Python {python}: {c['base']}"


def show_toolkits(packages: dict, s: dict) -> None:
    """The toolkits, nearest first: each with where it is, what it is for and its packages."""
    files = kit_files(root_of(s["machine"]))
    for name in sorted(files, key=lambda n: (n != "standard", n)):
        nearest = files[name][0]
        where = "Heimdall's" if nearest.parent == SHIPPED else f"this machine's ({nearest})"
        if len(files[name]) > 1:
            where += ", over Heimdall's"
        data = kit_load(nearest)
        names = list(kit_set(kit_chain(name, files), packages))
        isolated = any(kit_load(f).get("isolated") for _, f in kit_chain(name, files))
        print(f"@{name:15} {data.get('description', '')}")
        print(f"{'':16} {where}" + (", isolated (a stack of its own)" if isolated else ""))
        print(f"{'':16} {' '.join(names)}")
        if data.get("note"):
            print(f"{'':16} note: {data['note']}")


def packages_sh() -> str:
    """env/packages.sh: the install folders of every recipe Heimdall ships, for env/heimdall_env.sh's paths."""
    standard = shipped()
    folders = []
    for table in [standard, *(read(file).get("packages", {}) for file in sorted(SHIPPED.glob("*.toml")))]:
        for name, fields in table.items():
            p = {**standard.get(name, {}), **fields}
            if p.get("kind") in ("autotools", "cmake", "unpack"):
                folders.append(p.get("install", name))
    lines = [""]
    for folder in dict.fromkeys(folders):
        if lines[-1] and len(lines[-1]) + len(folder) > 96:
            lines.append("")
        lines[-1] += (" " if lines[-1] else "") + folder
    return ("# env/packages.sh — the install folders of every recipe Heimdall ships (recipes/toolkits/); env/heimdall_env.sh\n"
            "# puts those that are there on the paths. Generated by `make registry`; tests/runner/test_stack_build.py\n"
            "# checks it is current.\n"
            '_HEIMDALL_PACKAGES="' + "\n  ".join(lines) + '"\n')


def machine_text(c: dict) -> str:
    """Himinbjorg's machine.sh: settings.toml's setup_extra lines (macOS: DYLD_LIBRARY_PATH, the GNU tools)."""
    return MACHINE + "".join(expand(line, c) + "\n" for line in c["setup_extra"])


def main(argv: list[str]) -> None:
    mode, s, packages = options(argv)
    c = context(s)
    if mode == "toolkits":
        show_toolkits(packages, s)
        return
    if mode == "packages-sh":
        sys.stdout.write(packages_sh())
        return
    script = mode == "script"
    c["fresh"] = script and not s.get("_resume")                  # a dry run prints the whole build
    if s.get("_rebuild_broken"):                                  # after an OS upgrade
        damage = broken(packages, c)
        for name, lost in damage.items():
            say(f"{name}: needs {', '.join(lost)}")
        if not damage:
            say("nothing is broken: every program and library of the stack resolves")
        s["_rebuild"] = [*s.get("_rebuild", []), *damage]
        if not s["_rebuild"]:
            return
    if s.get("_rebuild_all") and not s.get("_packages_given"):
        installed = [n for n, p in packages.items()
                     if state(n, p, c) and not ready_made(p) and p["kind"] != "external"]
        s["_rebuild"] = [*s.get("_rebuild", []), *installed]
        if not s["_rebuild"]:
            say("nothing is installed to rebuild")
            return
    c["rebuild"] = rebuild_set(s.get("_rebuild", []), packages, c) if s.get("_rebuild") else []
    order, added = plan(s, packages, c)
    if s.get("_rebuild_all"):
        c["rebuild"] = list(dict.fromkeys([
            *c["rebuild"],
            *(n for n in order if not ready_made(packages[n]) and packages[n]["kind"] != "external"),
        ]))
    check_ready_made(order, packages)
    if mode == "list":
        show(order, added, packages, c, s)
        return
    if mode == "urls":
        check_urls(order, packages, c)
        return
    if mode == "verify":                                           # in the environment the user works in
        if not os.environ.get("HEIMDALL_ENV_LOADED"):
            say("Heimdall's environment is not loaded here: the checks see only what this shell has")
        rows = doctor_rows(packages, c, dict(os.environ), quick=bool(s.get("_quick")))
        for row in rows:
            print("\t".join(row))
        if any(row[2] == "FAIL" for row in rows):
            sys.exit(1)
        return
    if mode == "sha256":                                           # for the recipes: what this machine downloaded
        for name in order:
            file = tarball(name, packages[name], c)[0] if packages[name]["kind"] not in ("none", "external") else None
            if file and file.is_file() and not archive_problem(file, full=False):
                print(f'[{name}]   # {file.name}\nsha256 = "{sha256_of(file)}"\n')
        return
    # ":" as the recipes give it in the environment, where CMake splits it as PATH (";" is for -DCMAKE_PREFIX_PATH)
    c["cmake_prefix"] = ":".join(dict.fromkeys(f"{c['inst']}/{p.get('install', n)}" for n, p in packages.items()
                                               if p["kind"] not in ("none", "external")))
    if not script:
        preflight(s, c, order)
    paths, fixed = environment(s, c, packages)
    env, dropped = clean_environment(c)
    if dropped and not script:
        say("the build leaves out of your environment: " + ", ".join(dropped))
    shell = Shell(script, dict(env))                               # the base is made in the cleaned environment
    prefix = Path(c["prefix"])
    folders = [Path(c["stash"]), Path(c["sources"]), Path(c["forge"], "logs"), Path(c["inst"], ".stamps"),
               Path(c["base_dir"])]
    if script:
        print("#!/usr/bin/env bash\n# The HEP stack's build, as `build_stack.py --dry-run` printed it"
              + (" (--resume: what this prefix still lacks)." if not c["fresh"] else ": the whole build, for a fresh\n"
                 "# prefix (it reads no stamps, and writes only the C++ standard's).") + "\nset -euo pipefail")
        print("# the build's own environment: another stack's variables never reach a configure script")
        print("unset ROOTSYS LD_LIBRARY_PATH DYLD_LIBRARY_PATH PYTHONPATH CMAKE_PREFIX_PATH PKG_CONFIG_PATH CPATH "
              "LIBRARY_PATH VIRTUAL_ENV CONDA_PREFIX LHAPDF_DATA_PATH")
        print("mkdir -p " + " ".join(shlex.quote(str(f)) for f in folders))
    else:
        for folder in folders:
            folder.mkdir(parents=True, exist_ok=True)
    std = Path(c["inst"], ".stamps", "cxx_std")                     # the stack's C++ standard: framework/rules.mk reads it
    if script:
        print(f"echo {c['cxx_std']} > {shlex.quote(str(std))}")
    elif std.is_file() and std.read_text(encoding="utf-8").strip() != str(c["cxx_std"]):
        die(f"the stack in {c['inst']} is C++{std.read_text(encoding='utf-8').strip()}; a C++{c['cxx_std']} build "
            "would mix ABIs in one install: use an isolated toolkit (stacks/<name>/), or another prefix")
    else:
        std.write_text(f"{c['cxx_std']}\n", encoding="utf-8")
    say(f"HEP stack → {prefix}: {' '.join(order)}" + (f"  (added, as needed: {' '.join(added)})" if added else ""))
    say(f"C++{c['cxx_std']} {c['opt_flags']}, {c['cores']} cores (ROOT {c['root_cores']})"
        + (", dry run: nothing is run" if script else ""))
    make_base(s, c, packages, order, shell)                        # the base first: the builds run inside it
    if script:
        print(f"source {shlex.quote(str(Path(c['base_dir'], 'activate.sh')))}")
    else:
        env = activation(c, env)
    if mode == "base":
        say(f"done: the base is {c['base']}" + (f"; source {REPO / 'gjallarhorn.sh'}" if not script else ""))
        return
    for key, items in paths.items():
        env[key] = ":".join([*items, *([env[key]] if env.get(key) else [])])
    for key, value in fixed.items():                               # "" leaves a variable unset
        if value == "":
            env.pop(key, None)
        else:
            env[key] = value
    shell.env = env
    if script:
        for key, items in paths.items():
            print(f'export {key}={shlex.quote(":".join(items))}"${{{key}:+:${key}}}"')
        for key, value in fixed.items():
            print(f"unset {key}" if value == "" else f"export {key}={shlex.quote(value)}")
    todo = [n for n in order if not ready_made(packages[n])
            and (c["fresh"] or n in c["rebuild"] or state(n, packages[n], c) in ("", "failed"))]
    for n in order:
        if not c["fresh"] and n not in todo and state(n, packages[n], c) == "changed":
            say(f"{n}: its recipe" + (" or the base's libraries" if c.get("base_hash") else "")
                + f" changed since it was built: --rebuild {n} applies it")
    fetch([(tarball(n, packages[n], c)[0], urls_of(n, packages[n], c), packages[n].get("sha256", ""))
           for n in todo if packages[n]["kind"] not in ("none", "external")], shell)
    have = {n for n, p in packages.items() if present(n, p, c)} | set(order)
    shell.run_plan = drawn.Run([(n, estimate(n, packages[n], c)) for n in todo])
    for name in order:
        p = packages[name]
        label = name + (f" {p['release']}" if p.get("release") else "")
        if p["kind"] == "external":                                 # never built here: where it comes from
            say(f"{label}: external ({'there' if present(name, p, c) else 'not there'}): {expand(p['how'], c)}")
            continue
        if ready_made(p):                                          # installed into the base, with it
            meta = c["conda_meta"].get(conda_name(p), "")
            say(f"{name}: ready-made from conda-forge" + (f" ({conda_name(p)} {meta.split('-')[0]})"
                                                          if meta else " (in the base)"))
            if not script and s["verify"] and p.get("verify"):          # what it lacks is said, not fatal:
                for _, check, result, note in checks(name, p, c, {**shell.env}, slow_ok=False):   # its build is theirs
                    say(f"{name}: check {check}: {result}" + ("" if result == "ok" else f" ({note})" if result == "n/a"
                                                               else f" ({note}; conda-forge's build lacks it)"))
            continue
        if name not in todo:
            say(f"{label}: done already" + (" (installed, not by this script)" if state(name, p, c) == "installed" else ""))
            shell.env = leaves(name, p, c, shell.env)
            continue
        position = f"{todo.index(name) + 1}/{len(todo)}"
        say(f"[{position}] {label}" + ("  (a recipe not yet proven by a build)" if p.get("status") == "new" else ""))
        shell.name, shell.log = name, Path(c["forge"], "logs", f"{name}.log")
        shell.position, shell.started = position, time.monotonic()
        if script:
            print(f"\n# == {label}")
        else:
            for older, newer in ((2, 1), (1, 0)):                      # keep the last two attempts' logs
                src = shell.log.with_name(f"{name}.log" + (f".{newer}" if newer else ""))
                if src.exists() and src.stat().st_size:
                    src.replace(shell.log.with_name(f"{name}.log.{older}"))
            shell.log.write_text("", encoding="utf-8")
            stamp(name, p, c).unlink(missing_ok=True)
            building(name, p, c).touch()
        built, kept = sharing(name, packages, todo, c) if p["kind"] in ("autotools", "cmake") else ([], [])
        folder = scope(name, p, c)["install"]
        if kept and built[0] == name:
            say(f"{label}: {folder} is also {', '.join(kept)}'s, not rebuilt here: installed over, not cleared")
        elif built and built[0] == name:
            shell.run(aside(folder))
        build(name, p, c, shell, have)
        shell.env = leaves(name, p, c, shell.env)
        if script:
            for var, value in exported(name, p, c).items():
                print(f"export {var}={shlex.quote(value)}")
        if not script and s["verify"] and p.get("verify"):
            rows = checks(name, p, c, {**shell.env}, slow_ok=False)
            for _, check, result, note in rows:
                say(f"{label}: check {check}: {result}" + (f" ({note})" if note and result != "ok" else ""))
            if bad := [row for row in rows if row[2] in ("FAIL", "MISSING")]:
                die(f"{label} is built but cannot do what its recipe checks ({', '.join(r[1] for r in bad)}): "
                    f"see the lines above; the log is {shell.log} (verify=false skips the checks)")
        if not script:
            took = (time.monotonic() - shell.started) / 60
            stamp(name, p, c).write_text(f"{digest(name, p, c)}\nminutes={took:.1f}\n", encoding="utf-8")
            if p["kind"] in ("autotools", "cmake", "unpack"):
                note_folder(p.get("install", name), c)
            if p.get("exports"):
                note_exports(name, p, c)
            building(name, p, c).unlink(missing_ok=True)
            if p["kind"] not in ("none", "external"):
                record_links(name, p, c)
            shell.run_plan.finish(name)
            checked = ("checks ok" if s["verify"] and p.get("verify") else "no checks")
            patched = ", ".join(f.name for f in recipes.patch_paths(name, p))
            print(f"  ✓ {label}  {minutes(time.monotonic() - shell.started)}  {checked}"
                  + (f"  patched: {patched}" if patched else ""), file=sys.stderr, flush=True)
        if built and not kept and built[-1] == name:              # the last of its folder built: the old install goes
            shell.run(["rm", "-rf", f"{folder}.old"])
    machine = prefix / "machine.sh"                                # gjallarhorn.sh itself is tracked
    if c["setup_extra"] or machine.exists():                       # (lines taken out go too)
        if script:
            print(f"\ncat > {shlex.quote(str(machine))} <<'EOF'\n{machine_text(c)}EOF")
        else:
            machine.write_text(machine_text(c), encoding="utf-8")
    for mine, text in (("machine", (CONFIG / "machine.template.toml").read_text(encoding="utf-8")),
                       ("recipes", RECIPES_TOML)):                 # this machine's settings and recipes: yours
        if not script and not (prefix / f"{mine}.toml").exists():
            (prefix / f"{mine}.toml").write_text(text, encoding="utf-8")
    load = REPO / "gjallarhorn.sh"
    if c["stack"]:                                                 # an isolated stack: its own loader
        load = prefix / "stacks" / c["stack"] / "gjallarhorn.sh"
        text = STACK_SETUP.format(stack=c["stack"], cxx_std=c["cxx_std"], root=prefix, repo=REPO)
        if script:
            print(f"\ncat > {shlex.quote(str(load))} <<'EOF'\n{text}EOF")
        else:
            load.write_text(text, encoding="utf-8")
    say(f"done: source {load}" + ("" if c["stack"] else " (or gjallarhorn, in a new shell)"))
    if not script and s.get("shell_rc", True) and not c["stack"]:
        shell_block(prefix)


if __name__ == "__main__":
    main(sys.argv[1:])
