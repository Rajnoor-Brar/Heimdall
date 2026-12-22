---
id: runner
summary: the code in framework/ by layer, what each package and module owns, what may import what, what a plugin may import
code: pyproject.toml, framework/core, framework/runner/__init__.py
---

# The code, by layer

`framework/` holds one tree of packages. A layer imports only those below it, with no cycles: pyproject.toml's `[tool.importlinter]` contracts are the one table of ranks, checked by `tests/test_isolation.py` and by hand with `PYTHONPATH=framework ~/Himinbjorg/base/.pixi/envs/default/bin/lint-imports`. A name is imported from the module that owns it. A module is at most 800 lines, or opens "One job:" and names it.

From the top:

| Layer | Holds |
|---|---|
| `core.cli` | every command of one parser tree, and what each does |
| `core.ui` | the app, and the printers of plain text; never imports `core.cli`, which hands it the commands |
| `core.watcher` | a Run read while it goes and after: [views](views.md) |
| `reports`, `utilities` | the report; `archive`, `diff`, `fetched`, `knowledge`, `overlay`, `rank`, `reproduce`, `rewrite` |
| `plots` | the plot stage, the plot document, the measurement store and the stat sets, the summary (`plots/summary/`): [plot-stage](plot-stage.md) |
| `core.execution` | a launch's staff: [live-runs](live-runs.md) |
| `core.offices`, `painter` | a machine's and a work dir's upkeep; the drawing engine and its figures, which read no plot TOML: [engine](engine.md) |
| `core.tools` | a point planned, its identity, its records, the library, the task graph |
| `core.errand` | the errand file: loaded, checked, its points and page sets |
| `documents` | the documents engine: a tree, to TeX and to HTML: [documents](documents.md) |
| `core.logging`, `stats` | the logstreams, progress and rates: [events](events.md); the metrics, means and ranking |
| `core.primitives` | paths, files, formats, errors, labels, colours |

`painter` and `stats` stand on the primitives alone. `framework/runner/` is no layer: it keeps `errors`, `formats` and `results` for notebooks and tool plugins (`from runner import results`), and nothing in the tree imports it.

## `core`, module by module

| Module | Owns |
|---|---|
| `primitives/paths.py` | the roots: Heimdall, Himinbjorg, the work dir; `heimdall.toml` and `machine.toml` read |
| `primitives/errors.py` | `HeimdallError(message, where, hint)`, `did_you_mean` |
| `primitives/fileio.py` | records' one writer and reader |
| `primitives/home.py` | what of a Run never leaves the machine that ran it |
| `primitives/spec.py` | `TaskSpec`, what a task is handed, and `Outcome`, what it hands back |
| `primitives/values.py`, `labels.py`, `palettes.py`, `colormaps.py`, `hepfiles.py`, `formats.py` | value specs; labels and LaTeX; colours and maps; YODA text and Rivet's data; the files plot reads |
| `primitives/plugins.py`, `image.py`, `pidfd.py`, `processes.py`, `textlog.py`, `render.py` | a folder's Python loaded by path; Apptainer images; a process waited on and told from a reused pid; a tool's text cleaned; the terminal's colours |
| `logging/` | `stream`, `capture`, `catalogue`, `read`, `pack`, `ring`, `costs` (logs); `state` (`.state` snapshots); `progress`, `rate` |
| `errand/config*.py`, `schema.py` | the errand file loaded, imported, checked against `schemas/run.toml`, and its model (`Errand`, `Configuration`, `Tool`, `Quantity`) |
| `errand/quantities.py`, `sweep.py`, `sweep_sets.py`, `derived.py` | who consumes what; points and pages; page sets; derived axes |
| `tools/tools*.py`, `cards.py` | the tool folders ([tool-contract](tool-contract.md)), a card written, a point's plan (`PointPlan`), a step's argv, the cards checked |
| `tools/identity.py` | what an identity and a seed hash: frozen ([identity](identity.md)) |
| `tools/planning.py`, `graph.py`, `quorum.py` | a Run planned; its plans as tasks; which shards a point merges |
| `tools/record.py`, `record_snapshot.py`, `serials.py`, `library.py`, `old_runs.py` | skip and provenance; `configs/`; which Run a run goes into; the points library; a Heimdall 2 Run refused |
| `tools/request.py`, `results.py`, `targets.py` | what `heimdall run` was asked; a Run's results from Python; a Run, point or tool named on the command line |
| `execution/initiator.py`, `chain.py` | a launch written and started; `sweep_runs` as a chain |
| `execution/overseer.py`, `workdb.py`, `order.py`, `quorum.py` | the overseer; `work.db`; which task is next; a point at its quorum ([run-queue](run-queue.md)) |
| `execution/foreman.py`, `worker.py`, `point.py`, `supervisor.py`, `measures.py` | a foreman; a worker; a point as it runs it; a group of tools run to its end; what a beat says |
| `execution/wire.py`, `keys.py` | the staff's messages; CurveZMQ on Slurm |
| `execution/asks.py`, `settings.py`, `sizing.py` | asks ([run-control](run-control.md)); `[runs]`; how many workers a foreman has |
| `execution/slurm.py`, `submitter.py` | the job scripts and Slurm's commands; what the overseer submits |
| `offices/` | `setup`, `shell`, `workdirs`, `configs`, `clean`, `doctor`, `site`, `probe` |
| `watcher/` | `find`, `view`, `logs`, `record`, `runs` |
| `ui/` | `app`, `chrome`, `commands`, `child`, `given`, `about`, `formatting`, `settings`; the pages in `screens/`, their parts in `widgets/`, plain text in `printers/` |
| `cli/parse.py`, `groups.py`, `INVENTORY.toml` | the parser tree, its groups, and every flag Heimdall 2 had: carried, renamed or refused |
| `cli/run.py`, `runs.py`, `status.py`, `show.py`, `log.py`, `rec.py`, `lib.py`, `unify.py`, `drawing.py`, `commands.py` | the commands |
| `cli/staff.py`, `stage.py`, `late.py` | a launch's own commands: the overseer and foremen as processes, an internal stage as one |
| `cli/docs.py`, `completion.py`, `app.py`, `bifrost.py` | the generated pages; TAB; the app opened; `bifrost` |

## A command

`framework/bin/heimdall` runs the base's Python (or `$PY3`) on `core.cli`. `commands.py` parses with `parse.py` and calls the handler; an error before anything runs is one `HeimdallError` printed with its place and hint, exit 2. A `[heimdall]` or `[heimdall.<command>]` key of `heimdall.toml` is a flag's default.

## Plugins and dependencies

- A tool folder's plugin (`render.py`, `provider.py`) imports only what `runner.PLUGINS_MAY_IMPORT` names (`core.primitives.errors`, `core.tools.cards`, …), and never another plugin (`tests/test_imports.py`). The figures' plugins (`painter/figures/`) import nothing above `painter`.
- **Heimdall's own Python packages** (ZeroMQ, msgspec, fastavro, apsw, Textual, …) are in the base, as wheels: [base](../setup/base.md). Loaded only where needed: `yaml`, `uproot`, YODA's Python, matplotlib.

The C++ files and what each links: [cxx-kits](cxx-kits.md#the-files).
