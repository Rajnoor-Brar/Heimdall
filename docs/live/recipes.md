---
id: live-recipes
summary: round 58: one recipe system and one installer; what the recipes, the engine and the installer now hold
affects: stack, base, build-fixes, platforms, toolkits, environment
issue: I-80, I-60, I-61
code: recipes/build_stack.py, recipes/recipe.py, recipes/madgraph.py, recipes/settings.toml, gjallarhorn.sh, framework/runner/bifrost.py
---

# One recipe system, one installer (live)

## Now holds

- `pdf_sets` is the developer's sets (2026-12-11) and the sets Heimdall reads itself: `CT14lo` (Pythia8's and
  pdfsets' checks), `CT10` and `cteq6l1` (Whizard's configure), `CT14nlo`, `CT18NLO`, `PDF4LHC21_40` (tests, fixtures).
  `tests/runner/test_recipes_load.py` holds the second part.
- A recipe's `exports = { VAR = "…" }` (placeholders filled) is written, when the package is built, into
  `stack/.stamps/exports` (`<package> <VAR> <value>`, a rebuild replacing its own lines); `env/heimdall_env.sh`
  exports each after its own defaults. Not in the digest.
- LHAPDF is built with `--datadir={install}/data`: its own data folder, where `lhapdf install` puts the sets, is
  `stack/LHAPDF/data/LHAPDF`, and its `exports` sets `LHAPDF_DATA_PATH` there. A stack whose LHAPDF was built before
  keeps `share/LHAPDF` (no exports line) until it is rebuilt.

- A recipe may list releases: `default = "<v>"` and `[releases."<v>"]` tables (`sha256`, `status` = `proven`, `new`
  or `broken`, `why`, any recipe key). A layer's `release` (machine.toml, `--config`, `<name>.release=` on the command
  line) wins over `default`; a prefix (`root.release=6.42`) takes the newest listed release it starts. An unlisted
  release is refused naming the nearest listed one; `--try` builds it on that one's table, as `new`. A `broken` release
  is refused without `--try`. A recipe with `release` and no `releases` works as before. `--list @<toolkit>` shows the
  release, its status, and the others listed.
- A recipe may hold `[[when]]` blocks (in a layer, `[[packages.<name>.when]]`): conditions `os` (`linux`, `mac`),
  `arch` (`x86_64`, `arm64`; `aarch64` is `arm64`), `release` and `compiler` (`"gcc >=13"`) as version specs, and `has`
  (`"root >=6.30"`). A block whose conditions all hold is laid over the recipe as a layer is, in order, after its
  release's table. A `has` block sets only `args`/`extra` and becomes an `optional` entry. Any other key in a block is
  refused. `--platform mac` and `--arch arm64` set the host for a dry run anywhere.
- `patches = [...]`: after `patch`, in order; a bare file name is the recipe's own (`recipes/packages/<name>/`), a path
  with a folder is from the repo's root. A missing or failing patch stops the build naming it, the release and the
  layers that set it. A single patch hashes as `recipes/patches/<file>` wherever it is, so moving it rebuilds nothing.
- A recipe's digest holds the helper scripts its commands run (`{repo}/recipes/<x>.py|sh`) and the files each names
  under `recipes/packages/`: `hdf5`, `madanalysis5` and `madgraph` show `changed` once (I-61).
- `{cc}`, `{cxx}`, `{fc}`: the base's compilers, read from its conda activation (`etc/conda/activate.d/`), else
  `cc`, `c++`, `gfortran`.
- MadGraph's offline HEPToolsInstallers are patched by `recipes/packages/madgraph/heptools-installers.patch`
  (`madgraph.py loop-tools`, `patch -p0` in `HEPTools/`), in place of a text rewrite that stopped on the `._*.sh`
  files MadGraph 3.8.1's tarball holds.

## No longer holds

- `base = "system"` (apt's `apt_packages`, or Homebrew's Brewfile, and a venv): retired (I-80). build_stack.py,
  gjallarhorn.sh and bifrost refuse it, and a Himinbjorg with a `venv/` and no `base/`, naming
  `python3 recipes/build_stack.py --base`. Gone with it: the settings `apt_packages`, `system` and `python`, a
  recipe's `apt` key, `recipes/platforms/mac/system.toml`, `Brewfile` and its README; `build.sh` is the conda path
  only. `HEIMDALL_VENV` is still set: the base's environment.

- The lab PC's earlier sets that nothing in the repo reads (`CT18NNLO`, the `MSTW2008lo*_nf*` family,
  `nNNPDF30_nlo_as_0118_A208_Z82`) are not installed by default; a machine adds them in `machine.toml`'s `pdf_sets`.

## Decisions

- Every TOML under `recipes/` must load (`test_recipes_load.py`).

## Stable pages need

- `setup/stack.md`: the PDF sets' rule.
- `setup/build-fixes-generators.md` (or the Mac's): MadGraph's installers patched by a patch file.
- `setup/platforms.md`, `setup/base.md`, `setup/stack.md`: the system base and Homebrew path are gone.
