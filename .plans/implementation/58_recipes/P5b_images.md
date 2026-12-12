# P5b · The installer's image modes

Blocked by: P5 · Size: M

Today: `heimdall u-env image build` (`framework/runner/image.py:94`) renders `recipes/platforms/container/heimdall.def`
and runs `apptainer build --fakeroot`, binding `forge/downloads`; the image's `%post` runs `build_stack.py`
(`heimdall.def:28`). The shim (`--install-shim`, `shim.sh`) runs commands in an image. The tests use a fake runtime
(`tests/runner/test_image.py`, 16 tests). No real image has been built (I-85); this phase builds none.

## P5b.1 · The first question: the mode (S)

- Acceptance:
  - Before 1/4, `install.py` asks "how": `n` native here (default), `i` build an image, `f` from an image. On a Mac,
    `i` and `f` are listed and refused when chosen: "an image runs on Linux of its own architecture; on a Mac, native".
  - `--mode native|image|from-image` answers it; `[install] mode` saves it.
- Files: `recipes/install.py`, `tests/runner/test_install.py`.
- Check: `python -m pytest -q tests/runner/test_install.py -k mode`
- Log:

## P5b.2 · Build an image (M)

- Acceptance:
  - The questions of 2/4 and 3/4 as for native; then: the image's name (default the toolkit's, or `heimdall`), and
    **just the file** (where to write it: default `<Himinbjorg>/images/<name>.sif`, or any folder; with no Himinbjorg,
    nothing else is made) or **use it here too** (then P5b.3's install of that file).
  - Preflight, each failure named with what to do: the runtime (`image.runtime()`); `--fakeroot` (a minimal
    definition, `Bootstrap: scratch`, built to a scratch file: refused → names `/etc/subuid` and `/etc/subgid`, and
    offers native); 25 GB free under the output's folder and the temp folder; a clean checkout (`image.dirty()`,
    `--dirty` passes through).
  - The answers are written to a file in the build's stage and `heimdall.def`'s `%post` runs
    `python3 /opt/heimdall/recipes/install.py --answers /opt/answers.toml --yes machine=/opt/himinbjorg shell_rc=false`
    in place of `build_stack.py` (`heimdall.def:28-29`); `image.build()` takes an answers file (its `packages`, `cores`,
    `root_cores`, `settings` arguments become that file's, the CLI's `heimdall u-env image build key=value…` writing it).
  - The labels gain `heimdall.arch` (`uname -m` inside) and `heimdall.answers` (the answers' sha256, 12 characters).
  - On a login node (`[slurm]` in machine.toml): offered as one Slurm job (`site.py`'s build job, its command the
    image build), as `install.sh --slurm` is.
  - Progress: the build's own output read for the stack's progress lines (P5.4–P5.5's, printed plain inside the image)
    and redrawn as the native build's.
- Files: `recipes/install.py`, `framework/runner/image.py`, `recipes/platforms/container/heimdall.def`,
  `framework/runner/site.py`, `tests/runner/test_image.py`, `tests/runner/test_install.py`.
- Seam: the fake runtime of `test_image.py` (it records argv and the rendered definition).
- Check: `python -m pytest -q tests/runner/test_image.py tests/runner/test_install.py -k image`
- Log:

## P5b.3 · Install from an image (S)

- Acceptance:
  - The source: a path, or `host:path` (a Host of `~/.ssh/config`; copied with `rsync --partial --progress`, else
    `scp`; its bytes shown as a download's). Never a registry URL (refused, naming doc:images).
  - Checked before anything is written: the runtime; the labels (`image.labels()`): `heimdall.arch` equals this
    machine's (`uname -m`), else refused; revision, packages and built date shown.
  - Copied into `<Himinbjorg>/images/<name>.sif` (Himinbjorg made if missing, `machine.toml` from its template); then
    `<runtime> run <sif> --install-shim ~/bin --shell` (asked: the shim's folder, default `~/bin`).
  - Saved: `[install] mode = "from-image"`, `image`, `source`. A rerun with no questions checks the image is there and
    the shim points at it; nothing is copied again unless `--ask`.
- Files: `recipes/install.py`, tests (the fake runtime; `host:path` with a fake `rsync` on `PATH`).
- Check: `python -m pytest -q tests/runner/test_install.py -k from_image`
- Log:

## P5b.4 · Docs and the scripted sessions (XS)

- Acceptance: `docs/live/recipes.md` holds the modes; P5.7's scripted sessions gain one per mode (image with `d`:
  the definition and the argv printed, nothing built; from-image with a fake `.sif` and the fake runtime).
- Check: the sessions' last 30 lines in this log.
- Log:
