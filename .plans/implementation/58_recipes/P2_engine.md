# P2 · The engine: `[[when]]`, `[releases]`, `patches`, hashed helpers

Blocked by: P1 · Size: M

The engine reads both the old form (`standard.toml`, `patch`, `optional`) and the new; P3 moves the recipes. New code goes
into `recipes/recipe.py` (one job: a recipe's resolution: conditions, releases, patches, what is hashed), imported by
`build_stack.py` with `HERE` on `sys.path`; `bifrost`'s `plugins.load` of `build_stack.py` must still work.

## P2.1 · `[[when]]` blocks (M)

- Acceptance:
  - A recipe (and a layer's `[packages.<name>]`, machine.toml's included) may hold `when = [{…}, …]`
    (`[[packages.<n>.when]]` in a layer; `[[when]]` in a package file).
  - Conditions: `os` (`linux`, `mac`), `arch` (`x86_64`, `arm64`; `aarch64` read as `arm64`), `release` (a version spec,
    as `optional`'s: `">=6.42"`, `"6.40.*"`), `compiler` (`gcc`/`clang` and a spec, read from the base's activation's
    compiler, `CC --version`, once), `has` (a package and a spec). All in a block must hold. An unknown condition key
    is refused naming the file. `why` is a free note.
  - Resolution: after every layer is laid (`options()` after step 6, `build_stack.py:~510`) and before validation, each
    block whose conditions hold (`has` aside) is laid over its recipe in order, as a layer (lists append, else replace,
    `replace` honoured); its origin recorded for `--list` as `<file> when os=mac`.
  - `has` blocks: only `args`/`extra`; merged into `optional` (`{"<has>": args}`), so the build and the digest treat them
    as `optional` exactly.
  - `--platform mac` (and `--arch arm64`, new) sets the host the conditions read, for dry runs anywhere.
- Files: `recipes/recipe.py` (new), `recipes/build_stack.py` (`FIELDS`, `options()`), `tests/runner/test_recipes.py` (new).
- Seam: `bs.options([...])` with a scratch machine root, as `test_stack_build.py`'s `bs` fixture does.
- Check: `python -m pytest -q tests/runner/test_recipes.py tests/runner/test_stack_build.py -m 'not slow'`
- Log: 2026-12-12 done. `recipe.apply_when`, laid in `options()` step 8 after the base's step; `--arch`. Tests failed on HEAD (worktree run): 18 of 19 (the one passing guards the old form).

## P2.2 · `[releases]`, `default`, `status`, the nearest (M)

- Acceptance:
  - A recipe may hold `default = "<v>"` and `releases = { "<v>" = { sha256, status, …keys } }`. The release taken: a
    layer's `release` (machine.toml, `--config`, the command line `root.release=…` or `root=…`), else `default`.
  - A taken release's table is laid over the recipe first (before `when` blocks), its `status` and `why` kept for
    `--list` and the installer.
  - A release not listed: refused, naming the listed ones and the nearest (the newest listed not past it, else the
    oldest); `--try` takes it with the nearest's table and `status = "new"`.
  - A prefix (`root=6.42`) takes the newest listed release it starts.
  - A recipe with `release` and no `releases` (a machine's `recipes.toml`) works as now.
  - `status = "broken"` is refused without `--try`, naming `why`.
  - `--list` shows the release, its status, and the other listed releases.
- Files: `recipes/recipe.py`, `recipes/build_stack.py` (`options()`, `show`), `tests/runner/test_recipes.py`.
- Check: `python -m pytest -q tests/runner/test_recipes.py`
- Log: 2026-12-12 done. `recipe.take_release`/`pick`; `--try`; `--list @kit` prints `release <v> (<status>); also listed: …` and each block laid.

## P2.3 · `patches`, a list (S)

- Acceptance:
  - `patches = [...]`: each a path relative to the recipe's own folder (`recipes/packages/<name>/`), or from the repo's
    root when it starts `recipes/` (the old form). Lists append across layers and `when` blocks.
  - Applied in order with `patch -d <where> -p0 -i`, `where` as today (`build_stack.py:1240`).
  - A patch that fails stops the build naming the patch, the release, and the layer or `when` block that chose it.
  - `patch = "<path>"` still read: one entry, first.
- Files: `recipes/recipe.py`, `recipes/build_stack.py` (`build()` `:1240-1243`), tests.
- Check: `python -m pytest -q tests/runner/test_recipes.py -k patch tests/runner/test_stack_build.py -k "patch or mac"`
- Log: 2026-12-12 done. `recipe.patch_paths`; `build()` names the patch, release and the layers that set `patch`/`patches` (ORIGINS) when one is missing or fails.

## P2.4 · What a build reads, in its digest (S, I-61)

- Acceptance:
  - The digest's recipe dict: `patch` (string) and `patch_sha256` exactly as now when one patch is taken
    (`build_stack.py:770-780`), so a one-patch recipe hashes as before; with more, `patches` (the list) and
    `patches_sha256` (each file's).
  - A recipe's command words (`pre`, `post`, `args`, `extra`) naming a file under `{repo}/recipes/` (`*.py`, `*.sh`)
    add `helpers_sha256` for those files; a recipe naming none hashes as before.
  - MadGraph's HEPToolsInstallers rewrite becomes a patch file `recipes/packages/madgraph/heptools-installers.patch`
    that `madgraph.py loop-tools` applies (`patch -p0`) after unpacking the vendored tarball, in place of
    `_patch_heptools_installers` (`madgraph.py:52`); `madgraph.py` names it, so its hash is the helper's and the patch's.
- Files: `recipes/recipe.py`, `recipes/build_stack.py` (`digest()`), `recipes/madgraph.py`, the new patch, tests
  (`test_the_mac_madgraph_patches_heptools_installers` rewritten to the patch).
- Check: `python -m pytest -q tests/runner/test_recipes.py -k digest tests/runner/test_stack_build.py -k madgraph`
- Log: 2026-12-12 done. One patch hashes as `recipes/patches/<file>` wherever it lives (test). `helpers_sha256`, with the files a helper names. MadGraph's patch file; its rewrite crashed on Linux (Implementation_Notes). The old test moved to `test_recipes.py`.

## P2.5 · `{cc}`, `{cxx}`, `{fc}` (XS)

- Acceptance: placeholders filled from the build environment's `CC`, `CXX`, `FC` (the base's activation sets them),
  else `cc`, `c++`, `gfortran`. Listed in the format's placeholders.
- Files: `recipes/build_stack.py` (`context()` `:675`, `scope()`), tests.
- Check: `python -m pytest -q tests/runner/test_recipes.py -k placeholder`
- Log: 2026-12-12 done. `recipe.compilers(env)` from `etc/conda/activate.d/*.sh` (first CC/CXX/FC each), `${CONDA_PREFIX}` filled; spread into `context()`.

## P2.6 · The baseline holds (XS)

- Acceptance: P1's script, rerun at this commit, gives the same `computed` column; the three dry runs are byte-equal to
  P1's `-before.sh` but for lines P2's own changes explain (in `Implementation_Notes.md`).
- Check: `python3 forge/scratch/round58/baseline.py --compare && diff forge/scratch/round58/dryrun-primary-before.sh <(…)`
  (the same three dry-run commands as P1.1)
- Log: 2026-12-12 done. `--compare`: 23 same, 3 moved by the helper hash (Implementation_Notes). The three dry runs byte-equal to P1's (stdout). 148 passed (recipes, stack, load); test_docs: rt2yd only (before the round).
