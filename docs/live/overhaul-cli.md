---
id: live-overhaul-cli
summary: the command line: its one tree, the carried, renamed and refused flags, how a launch starts, and what ships beside it
affects: runner, everyday, verify, scale, example-scale, tools-sherpa
---

# The command line

`framework/bin/heimdall <command> …` is `framework/core/cli/`. What it does to a Run: [overhaul-running](overhaul-running.md); the rest: [overhaul](overhaul.md). Its decisions: [V696–V707](overhaul-decisions-65.md).

- **One tree.** `core/cli/parse.py` holds every command, its groups (`utils`, `u-res`, `u-rec`, `u-lib`, `u-env`, `core/cli/groups.py`) and its flags. The Run's commands (`run`, `runs`, `status`, `show`, `log`, `u-rec`'s, `u-lib`'s, `unify`) keep their own parsers in their modules; `parse.adopt` puts each into the tree, so `help`, completion and the inventory read one tree, and each module still parses its own argv.
- **Handlers.** `core/cli/commands.py` holds the commands with no module of their own (`check`, `ls`, `explain`, `site`, `retrieve`, `sites`). `core/cli/drawing.py` holds `plot`, `stats` and `report`; `plot` and `stats` draw in the calling process. `utils sites --probe` dispatches to `core.offices.probe`, including its pending-job refusal. `staff` and `stage` are a launch's own commands and stand outside the tree. An error before anything runs exits 2.
- **The inventory.** `core/cli/INVENTORY.toml` lists Heimdall 2's 47 commands and 200 flags. Each is `carried`, `renamed` (refused, naming its new spelling) or `refused` (refused, naming its reason); Heimdall 3's own flags are `new`. `parse.refuse_inventoried` reads it, and `tests/core/cli/test_inventory.py` holds the tree to it.
- **Refused, for want of the run registry and the local queue**: `run --queue|--queued-to|--priority|--on|--via|--overwrite-twin`; `runs`' list, queue and clean flags; `plot|stats --detach`.
- **Refused for other reasons:**
  - A Slurm site's: `run --force`, `runs --sync`.
  - `run --keep|--restat|--redraw` are carried. The launch stores these options in `work.db`; workers and late-stage subprocesses read them. `--keep logs` retains verbose tool output; `--keep journal` retains all event records in the new logstreams.
  - Retired: `run --journal`, `runs --file`; the logstreams hold every event.
- **Renamed:**

  | Heimdall 2 | Now |
  |---|---|
  | `run --here` | `--with direct` |
  | `run --logs` | `--log-intensity verbose` |
  | `runs --no-wait` | `--stop` |
- **`run` carries** `--show-config`, `--card` (with `--plan`), `--overwrite`, `--new-serial` and `--mark`, and gives a Run its configuration's `mark`. A record named for its config is read as its snapshot (V158), and the errand file's `[heimdall]` flags are added (V188).
- **How a Run logs.** `run --log-intensity` takes a level's name or number (V706; `--logs` was `verbose`), `--log-packaging` how the logs are packed. Their first spellings, `--intensity` and `--packaging`, are still accepted.
- **Set words.** Tab completion offers the words of `--stages`, `--keep` and `--formats` one after another, past each comma (`completion.words_of`); the app shows the same words as chips.
- **Where `run`'s points run** (`run.scheduler_of`): `--with`, else `[run] with` in `heimdall.toml` or `machine.toml`, else Slurm on a Slurm login node (`[slurm]` in `machine.toml`; one line says so, and `--with direct` keeps them on the node), else this process. A direct launch while another direct Run is live on this machine (found as `runs` finds Runs) names it on stderr and in a Warning `run.beside_live`: nothing waits for another until G25's local queue.
- **A launch** (`core/execution/initiator.py`), before it writes anything: refused under `[disk] free_gb` (V443), and checks every configuration of `sweep_runs` (or an event-count family) before starting anything: a Run is one configuration. Direct launches run in order, continuing after failures; `--detach` uses one hidden chain process. Each begin line holds the chain's pid and start time. Slurm submits every overseer at once, combining singleton with `afterany` of its predecessor. A chain that stops early (Ctrl-C, SIGTERM, a closed terminal, a refused `sbatch`, an error) ends each Run it never started: `stopped`, by `chain`, with the cause; the going Run and the submitted jobs go on. `runs` says `queued` for a Run waiting its turn, and `stopped (chain gone)` when its chain was killed outright; `runs -s` ends such a Run. Then an `o` (`--overwrite`) removes the points the config no longer has, the Run's pooled points are linked into the library and the launch says what the library gives and whom a `--rerun` replaces (`library.pool`, V704), and `configs/` is written. The launch also says the serial choice and the library modes' notices.
- **The plan's record estimate.** `--plan` uses the measured costs of the new point folder and its config snapshot; the constants live in `core/tools/record.py` (V707).
- **A Run without a drawing.** A launch with the `points` and `post` stages but no `stats`, `plot` or `report` stage has a `document` task: the plot document is written, nothing is drawn, and a line after the launch's says `heimdall plot <AER>` draws it (V705).
- **A Run's end.** A shard whose point its spares completed fails nothing, so the verdict is `done` (V596). `[errand] notify = "desktop"` sends a notify-send at a direct Run's end (V76).
- **A failure's words.** A failed tool's message carries the last reason its rules reported. A tool folder's `[diagnose]` runs the tool once more after an exit it names, and its quoted lines follow `; asked again: ` (V203). The plain `<tag>.diagnose.log` keeps the rerun’s tag, origin and actual exit code above its output.
- **Heimdall's own processes.** The overseer, a worker's stage task, the app's commands and `reproduce` start Python with `-P`, so a work dir's file named like a standard module (`copy.py`) is never imported in its place.
- **`runs`** lists each Run as `<AER> [<mark>]`; `--json` has `mark`.
- **`run --with slurm`** refuses a `[slurm] image` it is not itself running in.
- **Preferences.** A `[heimdall]` or `[heimdall.<command>]` key in `heimdall.toml` is a flag's default. `log_intensity` and `log_packaging` are preferences (`intensity` and `packaging` are read too); a key whose flag the inventory renames or refuses is refused, naming the new spelling or the reason.
- **Where the rest went:**
  - `core/cli/`: `docs.py` and `completion.py` (they read the tree), `bifrost.py`.
  - `utilities/knowledge/`: `knowledge` with its page, and `house_explain` as `explain.py`.
  - `utilities/overlay/`: `overlay`.
  - `utilities/rank/`: `rankcmd`.
- **What ships beside the tree:**
  - `bin/`: `heimdall` runs `bin/run` on the base's Python (or `$PY3`), and `run` calls `core.cli`; `bifrost` is `heimdall bifrost`; `rt2yd` is Heimdall 2's, byte for byte.
  - `standard/tools/<tool>/`: the tool folders, the shipped root of the tool search (`paths.shipped_tools()`, under `paths.tree()`, which is `framework/`). Pythia's `diagnose` and Sherpa's `prepare` name `{heimdall}/framework/standard/tools/…`, their canonical path; no identity holds it (F3).
  - rt2yd's plugin hashes `core/primitives/formats.py`, Heimdall 2's `runner/formats.py` byte for byte, so no rt2yd identity moves; `tests/core/tools/test_rt2yd_converter.py` pins the digest.
  - `make/`: `work.mk` and `rules.mk`; `work.mk` includes `rules.mk` from beside itself, so a work dir's `include $(HEIMDALL)/framework/work.mk` keeps working through a one-line file (A29).

- Bash completion reads the same parser: retired flags and their values are not offered, while supported flags, choices and paths still complete through the shell function.
- **`runner`** keeps only `errors`, `formats` and `results`; tool plugins import `core`. `parallelism` is refused, naming `[local] workers` and `[slurm] sizes`.

**Stable pages need:** `scale`, `example-scale` and `tools-sherpa` write `[local] workers` (or `[slurm] sizes`) for `parallelism`, which is refused; `everyday`'s § The commands' shape, the flags renamed and refused here.
