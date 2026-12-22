---
id: live-overhaul-moved
summary: where the code, schemas, tools and tests a stable page names are now; the pages here hold but for those paths
affects: base, build, build-fixes, build-fixes-generators, build-fixes-mac, caches, chains, connections, cxx-kits, docs-system, documents, engine, environment, example-looks, example-plot-any-files, example-rank, example-sweep, extending, layout, metrics, model, overlay, paths, platforms, plot-backends, plots-across, plots-curves, plots-data, plots-figures, plots-statistics, plots-style, plots-summary, plot-stage, programs, rank, ranking, reports, testing, tool-contract, toolkits, tools-delphes, tools-exec, tools-hadd, tools-herwig, tools-madgraph, tools-merge, tools-module, tools-overview, tools-plotmerge, tools-pythia, tools-rivet, tools-rt2yd, tools-whizard, tools-yd2rt
---

# Where things moved

The pages this one affects say what still holds: only the paths and module names in their prose are old. Their `code:` lists name today's files.

## Now holds

| A page says | It is |
|---|---|
| `framework/runner/` | `framework/core/`, by layer: `primitives`, `logging`, `errand`, `tools`, `execution`, `offices`, `watcher`, `ui`, `cli` |
| `runner/config*.py`, `sweep.py`, `quantities.py` | `core/errand/` |
| `runner/tools*.py`, `cards.py`, `identity.py`, `record*.py`, `serials.py`, `library.py`, `results.py` | `core/tools/` |
| `runner/paths.py`, `fileio.py`, `formats.py`, `image.py` | `core/primitives/` |
| `runner/plot*.py`, `plotdoc`, `look`, `measure*`, `statstable`, `progress` | `framework/plots/`; the summary, `plots/summary/` |
| `framework/plot/engine/`, `mpl/`, `figures/`, `scale.py`; `framework/draw/` | the same names in `framework/painter/`, which reads no plot TOML |
| `framework/plot/style/`, `framework/plot/palettes.toml` | `framework/schemas/style/` |
| `framework/schema/`, `framework/presets/` | `framework/schemas/`, `framework/schemas/presets/` |
| `framework/tools/<tool>/` | `framework/standard/tools/<tool>/` |
| `framework/templates/work/` | `framework/standard/templates/work/` |
| `framework/rules.mk` | `framework/make/rules.mk`; `framework/work.mk` still answers a work dir's `include` |
| `tests/runner/test_<x>.py` | `tests/`, laid out as `framework/` is: `core/errand/test_sweeps.py`, `core/primitives/test_palettes.py`, `plots/test_figure_classes.py`, `plots/test_plot_stage.py`, `painter/test_mpl_drawing.py`, `golden/test_identity_golden.py`; `test_docs.py`, `test_encoding.py`, `test_imports.py` and `helpers.py` at its top |

- **Python for notebooks and tool plugins.** `from runner import results` still works: the `runner` package keeps `errors`, `formats` and `results` alone. A work dir's tool folder that imported another `runner` module imports it from `core` now.
- **Ranks** ([layout](../stable/internals/layout.md)) are pyproject.toml's `[tool.importlinter]` contracts, a layer importing only those below it.
- **Tests** run by `python -m pytest -q tests` with the stack loaded. A test marked `slow` runs only with `-m slow`.
- The patches a recipe applies: [recipes-layout](recipes-layout.md).

## Stable pages need

Each page named above: the paths of the table, wherever its prose has an old one.
