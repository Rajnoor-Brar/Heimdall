---
id: base
summary: the conda base: what it holds, what stays the OS's, updating it, and base=system
code: recipes/config/base.toml, recipes/engine/build_stack.py, framework/core/cli/bifrost.py
---

# The base

"Base" is Heimdall's word: a pixi workspace at `<Himinbjorg>/base/`, not conda's own `base` environment. Before any package, pixi (fetched once into `forge/pixi/`, checked against `base.toml`'s sha256) makes it from conda-forge: Python (`base_python`), GCC (`base_gcc`; clang on macOS), build tools, the libraries the stack links, `python_packages` (the framework's own: numpy, matplotlib, uproot, scipy, iminuit for the plots' fits beyond polynomials, …) and `base_packages`, and PyPI's. So it needs no apt, no sudo and no Homebrew, and an OS upgrade no longer reaches the stack. HEP tools are still built from source inside it, unless taken ready-made.

`recipes/config/base.toml` lists packages by what needs them, splitting **libraries**, which the stack links and which make it stale when changed, from **tools**, which do not. A recipe's own go in its `base = [...]`; yours through `bifrost`. pixi solves them into `base/pixi.lock`. `pixi install` is tried `base_tries` times (3), `base_wait` seconds (60) before the second try and doubled before each next, so a stream cut from conda-forge fails a try, not the build; each retry is said and written in `forge/logs/base.log`.

**From PyPI**, as wheels at the versions Heimdall was tested with, come its own packages (`[base] pypi`: ZeroMQ, Textual, fastavro, apsw, …). A wheel carries the libraries it needs, so none moves one the stack links, as conda-forge's would. `base_pypi` in `machine.toml`'s `[settings]` adds to them, or names another version, which wins. Where a package is missing, `heimdall` names `python3 recipes/engine/build_stack.py --base`. Where the base may not be changed, `env/overhaul.sh` puts the same list in `<Himinbjorg>/venv3`, used by `$PY3`.

Every build runs inside it: its compilers, whose sysroot keeps `/usr/include` and `/usr/lib` out, its headers, an rpath to its libraries. Its `lib/` never joins `LD_LIBRARY_PATH`. The prefix cannot move, as it carries absolute paths; `machine.py adopt` links it.

**What stays the OS's:** glibc and the kernel, GPU and GL drivers, and TeX.

**Updating:** `--base` makes or brings it up to date alone; `--update-base` takes packages to their newest first. A stamp holds what the base's libraries were: an update changing one marks what was built on it "changed" (`--rebuild` it); a tool's update marks nothing.

Nothing keeps a separate list of what is installed: the stamps, the base's `conda-meta` and `machine.toml` are the record. `heimdall u-env stack status` shows it.

## One base

The conda base is the only one. `base = "system"` (apt's packages or Homebrew's, and a venv) is retired: `build_stack.py`, `gjallarhorn.sh` and bifrost refuse it, and refuse a Himinbjorg with a `venv/` and no `base/`, naming `python3 recipes/engine/build_stack.py --base`, which makes the base.

Why a conda base, and what it cost: [decisions](../design/decisions/stack.md).
