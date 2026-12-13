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
- Log: done 2026-12-13. `mode()` asks first (`n`, `i`, `f`; Enter keeps the saved mode); on a Mac the note is
  shown and `i`/`f` are refused, asked again; `--mode` answers it, refused on a Mac with exit 2; `[install] mode` is
  written only when not native (or when one was saved before). The four sessions already in test_install answer the
  new question first. `pytest -q tests/runner/test_install.py -k mode`: 1 passed.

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
- Log: done 2026-12-13. Departure: the build moved out of `framework/runner/image.py` into a new
  `recipes/images.py` (standard library, Python 3.9): the installer runs before any stack, on 3.9, and `image.py`
  imports `paths.py`, which needs 3.11's `tomllib`. `image.py` keeps `runtime`, `image_path`, `labels`, `listing`,
  `inside`. `heimdall u-env image build key=value… [--name] [--dirty] [--here]` is `install.py --mode image --yes …`,
  and on a login node `site.submit_build` of those words. The image's answers are `with_answers()` over a blank text
  with mode native and no `downloads` (no host's path inside); the line's `key=value` words go into `{{ SETTINGS }}`
  after them. `heimdall.arch` is written in `%post` through `$APPTAINER_LABELS` (`%labels` is static). Interactive on a
  login node, the installer asks before building there and names `./install.sh --slurm`; the CLI path submits.
  Progress: the build's output goes to `<image>.log`, its `==>` and `✓` lines settle, the last line is drawn under them.
  `pytest -q tests/runner/test_image.py tests/runner/test_install.py tests/runner/test_site.py -k "image or login"`:
  passed (dry run, preflight refusals, a build used here, the CLI's routing).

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
- Log: done 2026-12-13. `taken()`: 1/3 where (no downloads question), 2/3 source and shim (and the rc block,
  asked; a scripted call never writes it), 3/3 the summary; `b` take, `d` says what it would do, `s`, `q`. A source
  on a host is copied into a temp folder beside Himinbjorg and checked there; a path is checked where it is; only then
  is anything put in `images/` (and `machine.toml` from the template when missing). Saved: `mode, image, source, shim,
  rc`. A rerun checks the image and, when the shim names it, copies nothing (the test sees one `inspect` call only).
  `pytest -q tests/runner/test_install.py -k from_image`: 3 passed (copy and rerun; another arch and a registry
  refused before writing; `host:path` by a fake rsync).

## P5b.4 · Docs and the scripted sessions (XS)

- Acceptance: `docs/live/recipes.md` holds the modes; P5.7's scripted sessions gain one per mode (image with `d`:
  the definition and the argv printed, nothing built; from-image with a fake `.sif` and the fake runtime).
- Check: the sessions' last 30 lines in this log.
- Log: done 2026-12-13. `docs/live/installer.md` holds the modes (the installer's page since P5.4; `live-recipes`
  points there). `docs/stable/internals/runner.md`'s `image.py` row corrected; `setup/images.md` listed under "Stable
  pages need" for P6. Both sessions from the checkout against `forge/scratch/round58` (`$S`), exit 0.
  - An image, `d`, under a terminal: `printf 'i\na\n\nn\n\n0\n0\n\n\nf\n$S/images\nd\n' | script -qec "python3
    recipes/install.py machine=$S/Himinbjorg --ask" /dev/null`: mode `i`, @primary, the image `primary` as the file alone
    in `$S/images` (never made), the definition and the command printed, nothing built; the answers saved into that
    Himinbjorg's machine.toml (`mode = "image"`, `name`, `image`, `here = false`). The real `/usr/bin/apptainer` is on
    this machine; `d` never calls it. Last 30 lines:

    ```
        export OMPI_ALLOW_RUN_AS_ROOT=1 OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1   # --fakeroot is root: OpenMPI's check runs mpirun
        apt-get update
        apt-get install -y --no-install-recommends python3 ca-certificates bzip2 xz-utils curl
        rm -rf /var/lib/apt/lists/*
        # The host's download cache, when the build binds it at /mnt (heimdall u-env image build does): read and added to,
        # never emptied (the link goes before forge/ does)
        if [ -n "$(ls -A /mnt 2>/dev/null)" ]; then mkdir -p /opt/himinbjorg/forge && ln -sfn /mnt /opt/himinbjorg/forge/downloads; fi
        python3 /opt/heimdall/recipes/install.py --answers /opt/answers.toml --yes machine=/opt/himinbjorg \
            shell_rc=false 
        echo "heimdall.arch $(uname -m)" >> "${APPTAINER_LABELS:-$SINGULARITY_LABELS}"   # what it runs on: checked when taken
        HIMINBJORG=/opt/himinbjorg /opt/heimdall/launch.sh heimdall build --framework
        [ -L /opt/himinbjorg/forge/downloads ] && rm /opt/himinbjorg/forge/downloads
        rm -rf /opt/himinbjorg/forge
        chmod -R a+rX /opt/heimdall /opt/himinbjorg
    
    %environment
        export HIMINBJORG_IMAGE=/opt/himinbjorg                    # what runs: the image's own (design 19 P3 step 3)
        export HIMINBJORG=${HIMINBJORG:-/opt/himinbjorg}           # what is kept: the host's, which the shim passes in
        export PYTHONDONTWRITEBYTECODE=1
    
    %runscript
        exec /opt/heimdall/launch.sh "$@"
    
    %labels
        heimdall.revision 828535e36c13
        heimdall.packages @primary
        heimdall.built 2026-12-13
        heimdall.answers 04b6633e5ab1
    /usr/bin/apptainer build --fakeroot $S/images/primary.sif /tmp/heimdall-image-STAGE/heimdall.def
      (a dry run: nothing built)
    ```

  - From an image, through a pipe, with test_install's fake runtime first on PATH and a fake `$S/built/core.sif`:
    `python3 recipes/install.py machine=$S/Himinbjorg-img --mode from-image --image $S/built/core.sif --shim $S/shims
    --yes < /dev/null`: checked, copied into `$S/Himinbjorg-img/images/core.sif`, `machine.toml` from the template, the
    shim naming the copy. Its whole output:

    ```
    Heimdall's installer
      host       Linux 7.0.0-48-generic x86_64, 24 CPUs, 14 GB
      base       conda-forge, through pixi 0.85.0 · compiler gcc 15 (the base's, made by the first build)
      Python     3.12.15 (runs the installer only; the stack gets its own)
    
    ── what will happen ────────────────────────────────────────────────────────────────────────────────
      the image $S/built/core.sif  →  $S/Himinbjorg-img/images/core.sif
      its shim  $S/shims/heimdall
    
      ✓ $S/built/core.sif: built for x86_64
      ✓ core.sif: revision abc, hepmc3, built 2026-12-13, x86_64
    ```
