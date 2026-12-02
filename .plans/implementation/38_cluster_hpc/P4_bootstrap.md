# P4 `recipes/bootstrap.sh`

Design: [design 19 P1](../../design_plans/19_cluster/P1_hpc.md), item 1. Audit F2. D14, D5.

## Steps

**P4.1 Finding a Python.** POSIX `sh` (dash-clean: `hpc`'s and `param`'s `/bin/sh` are bash, but a Mac's is not). In order, the first that passes `python -c 'import sys; sys.exit(sys.version_info < (3, 9))'` and, below 3.11, `import tomli`:
1. `$HEIMDALL_PYTHON` when set;
2. `python3.13` … `python3.9`, then `python3`, on PATH;
3. `--module NAME` (repeatable): `module load NAME` first (the `module` function sourced from `$MODULESHOME/init/sh` when it is not defined), then 2 again;
4. pixi: `recipes/base.toml`'s `[pixi]` release, url and sha256 (read with `sed`, one owner), its target from `uname -sm` as `build_stack.PIXI_TARGETS` names it; the archive into `$HEIMDALL_MACHINE/forge/downloads/` (default `~/Himinbjorg`), checked by `sha256sum` (or `shasum -a 256`), unpacked into `forge/pixi/bin/`; then `PIXI_HOME`, `PIXI_CACHE_DIR` as `build_stack.pixi_env` sets them, and `pixi exec --spec python=3.12 -- python`.

It says which it took and why the ones before failed (`python3: 3.6.8, below 3.9`).
- Check: `python -m pytest -q tests/runner/test_bootstrap.py -k finding`: with a PATH of stub `python3` scripts printing versions; a 3.10 without `tomli` passed over; `--module` with a stub `module` function; the pixi branch with a local archive (`file://` URL through `HEIMDALL_BOOTSTRAP_PIXI_URL`, a test seam) and a wrong sha256 refused.
- Blocked by: —. Log: done 2026-12-02; `python3.14` searched too, before `python3.13`. 7 of the 12 tests fail with the version gate and the sha check broken.

**P4.2 Running the build.** `bootstrap.sh [--module NAME]… [--slurm [--partition P] [--time T] [--account A] [--cpus N]] [--] BUILD_ARGS…` runs `"$python" recipes/build_stack.py BUILD_ARGS…` from the checkout. `--slurm` writes `$HEIMDALL_MACHINE/forge/bootstrap-<stamp>.sbatch` (`--cpus-per-task` N, default 8; `--time` required; no `--mem`) whose body is the same line with the same Python, submits it with `sbatch --parsable`, and prints the job id and log path. The build's cores follow `build_stack.py`'s own `cores`/`root_cores` settings, never more than N.
- Check: `python -m pytest -q tests/runner/test_bootstrap.py -k "build or slurm"`: the build line with a stub Python; the sbatch script's directives with a stub `sbatch`.
- Blocked by: P4.1. Log: done 2026-12-02. The job loads the module its Python came with. No `cores=` is added: in a job `build_stack.py`'s `cores = 0` is the job's affinity, so at most N.

**P4.3 Fetching without building** (only if P6.2's probe shows the nodes cannot reach conda-forge or the packages' hosts): `build_stack.py --fetch-only`, the base made and every tarball fetched, nothing configured or built; the bootstrap's `--slurm` then fetches on the login node first. Otherwise this step goes to `Postponed.md` with the probe's answer.
- Check: `python -m pytest -q tests/runner/test_stack_build.py -k fetch_only`.
- Blocked by: P6.2. Log: waiting for P6.2's network answer.

**P4.4 The setup page's line** in the live doc: on a site with no Python 3.9, `sh recipes/bootstrap.sh`; with Spack's or a module's, `--module`.
- Check: `python -m pytest -q tests/runner/test_docs.py`.
- Blocked by: P4.2. Log: done 2026-12-02 (the live doc's bootstrap lines).
