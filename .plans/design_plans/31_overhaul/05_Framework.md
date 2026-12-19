# 31 · 05 · The framework's tree

The developer's proposed folders, kept, with the additions this design needs (marked +), the import ranks that keep them apart, and where each of today's 109 `runner/` modules and the other folders go. **New** = written fresh to this plan; **moved** = carried with its tests, adapted to its new imports, its behaviour held by those tests (G1 a); **golden** = moved and held byte-for-byte against `main` (identities, seeds, cards). Until the switch (round 64) "moved" means *copied*: the old file stays for the old suite, and `framework3/COPIED.toml` records each copy's source (round 61, F2).

**Corrected at round 61's planning (2026-12-19).** The first ranks put `identity`, `serials`, `record`, `record_snapshot` and `results` at rank 0. Each imports errand or tools code, and tools imports errand, not the other way. The table and the map below are corrected by today's imports. The evidence is in [round 61's 00_Plan § Found](../../implementation/61_overhaul_ground/00_Plan.md#found-while-planning), F1, F3 and F9.

## The tree

Until P10 it is built as `framework3/` beside today's `framework/` (07, P0), so the old suite runs unchanged; P10 renames it `framework/` and deletes the old.

```
framework/
  bin/                     heimdall, bifrost, run: thin, call core.cli.main. rt2yd stays byte for byte: its path and
                           sha256 are in every identity of a chain that runs it (round 61 F9, question L1). Hidden commands the staff
                           run, never typed: `heimdall staff overseer|foreman <AER> --attempt N` and
                           `heimdall stage <stage> <AER> --attempt N --fence F` (R6), absent from help and completion
  core/
    cli/               +   the parser (one tree of commands), dispatch, help; bifrost's command
    primitives/            AER and names, serials, identity and seeds, hashing, provenance, paths and roots,
                           fileio, errors, values, quantities, formats, labels, time, the manifest reader
    errand/                loading, checking, imports, the model, chains, sweeps, the plan (the task graph's source)
    tools/                 tool folders, their contract, argv, cards, card checks, packages, plugins, point planning
    execution/             initiator, overseer, foreman, worker, the wire, work.db, leases, order policies,
                           the toolchain supervisor, Slurm, the library and prepare caches, quorum and merges
    logging/               streams (Avro), the codes catalogue's loader, capture (lines, ANSI, \r), the tail ring,
                           .state snapshots, progress and rate estimators
    watcher/               reading live/ and logs/, the view model handed to ui (no number computed)
    ui/                    the Textual app and screens, Rich printers for plain commands, completions
    offices/               work dirs and sites, machine.toml, setup, the cluster probe, house (doctor, explain, clean)
  painter/                 the renderer of plots and statistics' figures: today's plot/engine, plot/mpl, plot/figures, draw/
  plots/                   the plot command: the plot document, its checks, pages, data, style resolution
  documents/               as today (prose, TeX, HTML)
  stats/                   as today, plus statstable, ranking, measuring
  reports/                 the report command: plan, sources, fill
  schemas/                 every TOML of Heimdall's own data:
    run.toml look.toml report.toml documents.toml views.toml figure_classes.toml quantities.toml latex.toml
    run.schema.json      (generated)
    logs.toml            + the codes catalogue (03)
    logs/record.avsc     + the log record (03)
    defaults/            + run.toml (stage/task/chain weights), runs.toml (beats, leases), logs.toml (intensity, tail)
    style/               plot/style/*.toml, palettes.toml, colormaps*.toml
    presets/             presets/*.toml, documents/presets/
    strings.toml         + the plain commands' fixed sentences that are not log codes
  standard/                what ships ready-made but a user would otherwise set up:
    tools/               today's framework/tools/<tool>/ folders
    templates/work/      today's framework/templates/work/
    kits/                heimdallkit.py (the Python exec tool's kit)
  make/                +   rules.mk, work.mk (the C++ build's rules; their paths are in work dirs' Makefiles: see P10)
  utilities/
    archive/ overlay/ diff/ reproduce/ docs/ image/ knowledge/
```

`core/` holds nothing at its root but `__init__.py`: "main functionality like bifrost, cli interface" is `core/cli/`.

## Import ranks

A module imports only from its own rank or lower. Held by `import-linter` contracts in `pyproject.toml` (layers), run as a test.

| Rank | Packages |
|---|---|
| 0 | `core.primitives` (standard library, msgspec, apsw-free) |
| 1 | `core.logging` (`schemas/` is data, imported by nobody) |
| 2 | `core.errand` |
| 3 | `core.tools` (imports `core.errand`; the reverse never) |
| 4 | `core.offices`, `painter`, `stats` |
| 5 | `core.execution` |
| 6 | `plots`, `reports`, `documents`, `utilities.*` |
| 7 | `core.watcher` |
| 8 | `core.ui` |
| 9 | `core.cli` |

`core.offices` is placed by what round 61 knows. Today `house`, `house_status`, `house_clean`, `house_explain` and `site` import the runs listing, the cluster and plots (`house_status.py`, `house.py`), so round 64 places each by its imports, as round 61 did for its 35.

Plus: `painter` and `stats` import nothing from `core` but `primitives` (as `stats` imports only `runner.errors` today); a worker process imports `core.execution.worker` and below only (its start time and memory are a slot's cost; no Textual, no matplotlib, no yoda, no pyarrow in a worker). The stages that need them run as `heimdall stage …` subprocesses (R6). A test imports the worker's entry point in a fresh interpreter and fails if `sys.modules` holds any of them.

**Python (D4, Q1).** Built for 3.12 (G2 a). Nothing above needs 3.13. If the staff ever move to a newer Python while the stack stays on 3.12 (00 § Python, way b), the split already falls on this line: everything a worker or the CLI imports must not import `yoda`, `rivet`, `lhapdf`, `pythia8` or `cppyy`, and every place that does is reached by a subprocess. A test holds that line now, so the choice stays open at no cost.

## Where today's modules go

| Today (`framework/runner/` unless said) | Goes to | How |
|---|---|---|
| `errors`, `fileio`, `formats`, `labels`, `values`, `paths` (roots, portable paths), `hepfiles`, `plugins`, `colormaps`, `palettes`, `image` | `core/primitives/` (colour data to `schemas/style/`) | moved |
| `config`, `config_chain`, `config_check`, `config_imports`, `config_model`, `schema`, `derived`, `sweep`, `sweep_sets`, `quantities` | `core/errand/` | golden (they decide what is planned) |
| `tools`, `tools_argv`, `tools_cards`, `tools_check`, `tools_folders`, `tools_packages`, `tools_point`, `cards`, `identity`, `serials` | `core/tools/` | golden |
| `record` (format checks, provenance writing), `record_snapshot`, `results` (reading a Run from Python), `library` | `core/tools/` | golden (`record`), moved (the rest) |
| `session_plan`, `configure`, `stages`, `post`, `quorum`, `request` | `core/tools/graph.py` (the task graph); their checks of plots join the run command (round 64) | read for their rules; the graph's output golden against today's plans |
| `execute`, `execute_prelim`, `session`, `session_jobs`, `session_queue`, `session_signals`, `run_phases`, `stopping`, `jobqueue`, `cluster`, `cluster_watch`, `launch`, `launch_read`, `launch_view`, `job_state`, `point_live`, `runs_recorder`, `events`, `progress`, `status` | `core/execution/`, `core/logging/` | **new**; today's code read for its rules (stall, settle, counts, FIFO setup, signals) and its tests' cases carried as cases |
| `watch`, `watch_reducer`, `runs` (the listing) | `core/watcher/`, `core/ui/` | **new** |
| `cli`, `cli_parse`, `cli_runs`, `cli_house`, `cli_plot`, `groups`, `complete` | `core/cli/`, `core/ui/completion.py` | moved; one parser tree; `test_cli` cases carried |
| `bifrost`, `shellrc` | `core/cli/bifrost.py`, `core/offices/shell.py` | moved |
| `site`, `cluster_probe`, `workdirs`, `setup`, `house`, `house_clean`, `house_explain`, `house_render`, `house_status`, `doctor` | `core/offices/`, each placed by its imports at round 64 (above) | moved; the probe gains `sbatch --test-only` from a node (G6) |
| `plot`, `plotdoc`, `plot_checks`, `plot_data`, `plot_figures`, `plot_pages`, `plot_style`, `look`, `stats_pages` | `plots/` | moved |
| `framework/plot/engine`, `plot/mpl`, `plot/figures`, `plot/scale.py`, `framework/draw/` | `painter/` | moved |
| `framework/stats/`, `statstable`, `rankcmd`, `measure`, `measure_job`, `measures` | `stats/` | moved |
| `report`, `report_fill`, `report_plan`, `report_sources` | `reports/` | moved |
| `framework/documents/` | `documents/` (its `presets/` → `schemas/presets/documents/`) | moved |
| `archive`, `overlay`, `diffcmd`, `docs`, `knowledge`, `knowledge_site.html` | `utilities/<name>/` | moved |
| `framework/schema/`, `framework/presets/`, `plot/*.toml`, `plot/style/` | `schemas/` | moved; `run.schema.json` regenerated |
| `framework/tools/`, `framework/templates/` | `standard/` | moved; tool folders' search order unchanged (work dir, Himinbjorg, Heimdall: V125); the two `{heimdall}/framework/tools/…` paths in tool folders (pythia's `diagnose`, sherpa's `prepare` argv) are rewritten, and neither enters an identity or a prepare key (round 61 F9) |
| `heimdallkit.py` | stays `framework/heimdallkit.py` | your Python tools `import heimdallkit` through `heimdall.pth` (`recipes/pth.py:9`) |
| `framework/rules.mk`, `work.mk` | `make/` | moved, and a one-line `framework/work.mk` left that includes `make/work.mk`, because every work dir's `Makefile` includes `$(HEIMDALL)/framework/work.mk` (`layout.md`) |

`tests/` follows the tree: `tests/core/<package>/`, `tests/painter/`, … ; `tests/integration/`, `tests/cxx/`, `tests/fixtures/`, `tests/reference/` stay where they are.

## New dependencies (G16 a)

Until the merge they live in `~/Himinbjorg/venv3`, from PyPI's wheels, on the base's Python (round 61 RQ1). At the merge (round 65) they are added to `recipes/settings.toml`'s `python_packages` (conda-forge names), versions pinned by the pixi lock, after the dry solve:

| Package | For | Notes |
|---|---|---|
| `msgspec` | every message, `.state`, `TaskSpec`, JSON reading | 0.21.x on conda-forge (2026-12) |
| `pyzmq` | the wire | its libzmq must have CURVE (libsodium); P0 checks `zmq.has("curve")` |
| `apsw` | `work.db` | bundles its own SQLite |
| `fastavro`, `zstandard` | logstreams; `.log.zst` | fastavro is in maintenance mode (00, finding 4); P0 checks its writer takes `codec_compression_level` |
| `pyarrow` | ARCHIVE's Parquet packs (03 § Packaging) | imported only by `heimdall stage pack`, never by a staff process (Q5) |
| `uvloop` | the staff's loops | optional at import: plain asyncio if it fails to load |
| dev: `import-linter`, `pytest-asyncio`, `hypothesis`, `pytest-textual-snapshot` | ranks, async tests, the state machine's property test, the app's snapshots | |

`rich` and `textual` are already in the base (15.0.0, 8.2.8). Not added: alive-progress, any simdjson binding, structlog (our own record writer replaces it), pandas-in-workers, polars (Q5 c).

Round 65 must show that adding Python packages to the base changes no built package ("a change in what is installed … marks every package built on them changed", `recipes/base.toml:27`): a dry solve in scratch whose lock only gains packages, `build_stack.py --list` equal before and after, and the apps' hashes unchanged. If it would rebuild anything, the round stops and asks.

## `recipes/` (G26 a)

```
recipes/
  README.md
  engine/        install.py build_stack.py recipe.py verify.py progress.py machine.py machine_toml.py images.py pth.py
  installers/    madgraph.py madanalysis5.py texlive.py helpers/h5cc_plain.py
  config/        base.toml settings.toml order.toml platforms.toml texlive.toml machine.template.toml devtools.txt
  packages/<pkg>/recipe.toml  (+ the package's own patches and files, today's packages/<pkg>/ beside <pkg>.toml)
  toolkits/      as today
  platforms/     as today
```

`install.sh`, `gjallarhorn.sh`, `launch.sh` and `shellrc` (which loads `build_stack.py` by its path) are updated in the same commit. The move is one commit, contents byte-identical (`git mv`), and is committed only when `build_stack.py --list` prints the same before and after, with nothing `changed`, and `verify.py` passes (`build_stack.py` has no `--plan`).
