---
id: layout
summary: Heimdall's folders, Himinbjorg's and a work dir's; what is in git; how the roots are found; where a run's files go
code: framework/core/primitives/paths.py, framework/standard/templates/work, gjallarhorn.sh
---

# Layout

Three roots. **Heimdall** (`$HEIMDALL`) is a git repository: what is authored, nothing built. **Himinbjorg** (`$HIMINBJORG`, by default `~/Himinbjorg`) holds what this machine built, outside git. A **work dir** holds a study.

## Heimdall

| Path | Holds |
|---|---|
| `gjallarhorn.sh`, `launch.sh` | the environment, bash only: sets `HEIMDALL`, Himinbjorg and the loaded stack (`HEIMDALL_INSTALL`, `HEIMDALL_VENV`, `HEIMDALL_BASE`, `HEIMDALL_APPS`, `HEIMDALL_FORGE`, `HEIMDALL_STACK`), then sources `env/heimdall_env.sh`. `launch.sh` is it from any shell |
| `recipes/` | how the stack is built: `packages/` (one recipe a file), `toolkits/`, `config/` (`settings.toml`, `base.toml`, `platforms.toml`, `order.toml`), `platforms/container/`, and `engine/`: `install.py` (the installer), `build_stack.py`, `images.py`, `machine.py`, `verify.py` |
| `env/` | `heimdall_env.sh`, `flags.sh`, `stack.toml` and `stack.py` (each library's flags and version) |
| `framework/bin/` | `heimdall`, `bifrost`, `run` |
| `framework/core/` | the runner: [runner](runner.md) |
| `framework/plots/` | what is drawn: figures, pages, a Run's plot document, the measures: [plot-stage](plot-stage.md) |
| `framework/painter/` | how: the engine (`engine/`), the drawer (`mpl/`), the figures' plugins (`figures/`) |
| `framework/stats/` | the metrics, means and ranking, from the engine's measured bins: [plots-statistics](../guide/plots-statistics.md). Of Heimdall it imports `core.primitives` alone, held by `tests/test_imports.py` |
| `framework/reports/`, `documents/`, `utilities/` | reports; pages kept from Runs; result tables |
| `framework/schemas/` | `run.toml` (every key, by the errand file's tables), `report.toml`, `quantities.toml` (the vocabulary), `latex.toml`, `look.toml`, `logs.toml`, `ui_commands.toml`, `style/`, `presets/`, `defaults/` (what `machine.toml` is laid over); the editor's JSON schema, `run.schema.json`, generated |
| `framework/standard/` | `tools/<tool>/`, the tool folders ([tool-contract](tool-contract.md)), and `templates/work/`, what `heimdall utils setup` lays down |
| `framework/make/rules.mk`, `work.mk`, `heimdallkit.py` | the build's rules; a work dir's build; the kit for a Python exec tool |
| `src/` | the C++: `Status.hh`, `Kit.hh`, `Module.hh`, `PythiaRun.hh`, `App_*.cc` |
| `tests/` | laid out as `framework/`, with `integration/`, `drills/`, `golden/`, `cxx/`, `fixtures/` and `reference/`: [testing](testing.md) |
| `editor/` | VS Code tooling: `cmnd-syntax/`, `heimdall-contrast-theme/`, `heimdall-icons/`, `icon-bank/` |
| `docs/`, `.plans/` | [writing](../../rules/writing.md), [work](../../rules/work.md) |

v1 is at High-Energy's tag `rework/v1-final`, and Heimdall's history before its import commit is High-Energy's (`split/base`): consult it there, never restore it wholesale.

## Himinbjorg

| Path | Holds |
|---|---|
| `base/` | the conda base: `pixi.toml` (from `recipes/config/base.toml`), `pixi.lock`, `.pixi/envs/default/` (`$HEIMDALL_BASE`), `activate.sh`, `pkgconfig/` |
| `stack/` | the installed stack: a folder per package, `.stamps/` |
| `venv/` | with `base = "system"`, or in an older root: the Python environment |
| `apps/` | compiled apps (`$HEIMDALL_APPS`): `App_*.exe`, `Herwig/` |
| `forge/` | `$HEIMDALL_FORGE`, disposable: `downloads/`, `pixi/`, `src/`, `build/<pkg>/`, `logs/`, `make/`, `tests/`, `scratch/`, `retired/`, `docs/` |
| `stacks/<toolkit>/` | an isolated toolkit's own stack, base, forge, apps and `gjallarhorn.sh` |
| `machine.toml`, `machine.sh`, `recipes.toml`, `toolkits/`, `tools/` | this machine's settings, shell lines, recipes, toolkits and tool folders. **Live state**: see [invariants](../../rules/invariants.md) |
| `workdirs.toml` | the work dirs this machine knows, by title |
| `runs/` | the runs Heimdall 2 kept there; nothing writes in it |
| `sites/<site>.toml`, the ssh masters | a site's profile last kept, and the connection shared by every ssh to it ([sites](../guide/sites.md)) |
| `inbox/<site>/<work name>/` | the Runs a site sent here (`[slurm] sync`), read by `heimdall retrieve` |
| `images/` | Apptainer images; inside one, what runs is the image's own Himinbjorg (`$HIMINBJORG_IMAGE`), what is kept this one ([images](../setup/images.md)) |

Several checkouts may share one Himinbjorg. `recipes/engine/machine.py adopt` moves an older checkout's stack in.

A record names a file under a known root by that root's placeholder, never its absolute path: `{apps}`, `{stack}`, `{base}`, `{work}`, `{machine}`, `{heimdall}`, and the point's `{out}` and `{res}` (`paths.portable_texts`). Identities do the same: [identity](identity.md).

## A work dir

Made by `heimdall utils setup <dir>`. Its meaning for a user is in [outputs](../guide/outputs.md).

| Path | In git |
|---|---|
| `heimdall.toml`: the marker. `[work] name`, `[framework] expects`, `[slurm]`, `[sites.<site>] work` (its twin there), `[run] keep`, `log` and `with`; any other key is refused | yes |
| `Makefile`: one line, `include $(HEIMDALL)/framework/work.mk` | yes |
| `configs/<folder>/`, `modules/<A>/`, `datasets/` | yes |
| `build/`, `records/`, `.cache/`, `results/`, `reports/`, `archives/` | no |
| `build-images/<revision>/`: an image's own build, seen as `build/` inside it ([images](../setup/images.md)) | no |
| `sites/<site>/`: what `heimdall retrieve` fetched from a site, laid out as a work dir, never edited ([sites](../guide/sites.md)) | no |

## How the roots are found

- `heimdall_root()` is where the code is. A `$HEIMDALL` naming another folder is refused ("two Heimdalls"), so a shell loaded for one never runs another's code against its stack.
- `work_root()` is `$HEIMDALL_WORK`, or the first folder up from here whose `heimdall.toml` has `[work]`. Markers under Heimdall's `tests/` are skipped. The answer is kept a process (`paths.find_work`); `paths.forget_work` forgets it once a marker is made or moved. Outside a work dir, a command that needs one fails, naming `heimdall utils setup`.

An errand file's folder under `configs/` is where it is; its `[errand].assignment` (by default that folder's name) is where its Runs go: `records/<A>/`, `results/<A>/`, `build/<A>/`.
