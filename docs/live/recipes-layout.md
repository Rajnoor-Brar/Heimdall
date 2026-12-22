---
id: live-recipes-layout
summary: recipes/ reorganised (round 61 P11): the engine in recipes/engine/, the shared TOML in recipes/config/, each recipe in recipes/packages/<pkg>/recipe.toml
affects: stack, recipe-format, fresh-machine, build-fixes-generators, cxx-kits, verify
---

# recipes/, reorganised

**Now holds:**
- The engine's Python is in `recipes/engine/`: `install.py`, `build_stack.py`, `recipe.py`, `verify.py`, `progress.py`, `machine.py`, `machine_toml.py`, `images.py`. `./install.sh`, `heimdall u-env stack …` and the docs name these paths; run one as `python recipes/engine/build_stack.py --list`.
- The shared TOML and lists are in `recipes/config/`: `base.toml`, `settings.toml`, `order.toml`, `platforms.toml`, `texlive.toml`, `machine.template.toml`, `devtools.txt`.
- Each recipe is `recipes/packages/<pkg>/recipe.toml`, beside that package's patches where it has them. The engine finds a recipe by its folder's name.
- The scripts a recipe's commands run stay where they were, byte for byte: `recipes/pth.py`, `madgraph.py`, `madanalysis5.py`, `helpers/`, and `texlive.py` beside them. A package's digest hashes each of them by its path and its bytes, so moving one would make every package that runs it rebuild. `recipes/toolkits/` and `recipes/platforms/` are where they were; `recipes/patches/` is gone, each patch beside its recipe.
- MadGraph has two recipes, named by the developer: `madgraph5` (MadGraph5_aMC@NLO 3.8.1, the default; it was `madgraph`, and still installs in `stack/madgraph`) and `madgraph7` (MadGraph 7 1.0.0, in `stack/madgraph7`; listed, not built, built by name only). The tool `madgraph` and its version label keep their name and run `madgraph5`.
- Nothing rebuilds for the move: every package's digest and `build_stack.py --list` are the same before and after it. Himinbjorg's `machine.toml` and `recipes.toml` name recipe paths only in comments and are not changed.

**Decisions:** V623 · design 05's `recipes/installers/` is not made: the scripts it would hold are in digests by path.

**Stable pages need:** `build-fixes-generators` and `cxx-kits` name `recipes/patches/<file>`: now `recipes/packages/<pkg>/<file>`. `stack` says `madgraph.url`: now `madgraph5.url`; its list of extra packages, too.
