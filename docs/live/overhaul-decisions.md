---
id: live-overhaul-decisions
summary: the overhaul's decisions made by its rounds' implementers (rounds 61-62), accepted 2026-12-20, and the developer's own since
affects: runner, verify
---

# The overhaul's decisions, rounds 61 and 62

What each round's implementer decided off its plan, numbered as the decisions are. [overhaul](overhaul.md) says what now holds; `recipes/`' own (V623) is in [recipes-layout](recipes-layout.md).

**Decisions** (round 61, made by its implementer, accepted by the developer 2026-12-20; .plans/Notes.md):
- V624 · The new packages are in the base as PyPI's wheels ([overhaul](overhaul.md)); they lived in `venv3` until then. `backports.zstd` is pinned, since fastavro 1.14 needs it for zstd on Python 3.12. `pytest-textual-snapshot` is not used: its release pins pytest below 9, so the app's snapshots are compared by a helper of our own (round 63's Q1).
- V625 · Modules are copied, not moved, until the switch: each is in `framework3/COPIED.toml` with its source's blob, and `test_copies` names a changed source.
  - `stats/` and `documents/` are copied whole already, since the errand's checks import them.
  - The copy moves `stats.run_table`'s code digest, so each Run table is written once again after the switch.
- V626 · `framework3/runner/` is a shim. Each name it keeps is its new module (`sys.modules` aliased): the tool plugins' imports, rt2yd's two, and `from runner import results`. Any other name is refused, and the tree never imports it.
- V627 · `core.tools.planning.build_plans` is today's planning without `parallelism = "auto"`. The plot checks are a rank above it: its caller hands them in as `checks` (`run`'s `PlotChecks`, round 64), called where today's are. In its place, the staff's slots decide how many points run at once.
- V628 · The graph:
  - a merged point's merge is its own task `<point>/merge`, stage `combine`, priority 1;
  - a task's cost is max(events, 1) × cores;
  - each run-level stage needs every task of the stages before it.
- V629 · A relaunch takes each task no worker holds back to `blocked` (cause `launch`), with its tries and requeues reset. A held task refuses the launch; since round 62 (V659) the last launch's holds are released first, so none is left to refuse.
- V630 · `live/work.db` is written whole: the last launch's file is copied to `work.db.new`, added to in one transaction, set to `journal_mode=DELETE`, fsynced and renamed in. Publishing lives in `workdb.py`.
- V631 · Id widths: the foreman's are the digits of the most foremen an attempt may hold, and the worker's the digits of the most slots one foreman may hold, each at least 2. Both are kept in `meta.id_widths`.
- V632 · The log catalogue's sentences are written from designs 01–03. `workdb.corrupt` is an alias of `overseer.workdb_corrupt`.
- V633 · A packed point's Parquet:
  - holds `args` as one JSON string, plus the columns `shard`, `tool` and `source`;
  - has one row group a shard.
  On a row-count mismatch the Parquet is deleted and the `.avro` files kept, so a point never has both.
- V634 · The plan recorder (`tests3/golden/record.py`) runs on `tests3`'s roots and build, so identities and seeds are compared whenever the build digest is the recorded one.

**Decisions** (round 62, made by its implementer, accepted by the developer 2026-12-20, V648 and V655 replaced by V663; .plans/Notes.md):
- V635 · A merge's quorum counts `shards_done` plus the shards with no task row, which were complete before their launch and never enqueued (`workdb.quorum_count`).
- V636 · The second live check, in `write_workdb`, compares with what the first saw (`initiator.Seen`): an endpoint new since then, or a `seq` moved, refuses.
- V637 · `[slurm.overseer] cpus` has its default in `run.toml` alone. `tests3/core/errand/added_keys.toml` names each key and tree entry the overhaul adds to `run.toml`.
- V638 · `pidfd_open` and `pidfd_send_signal` come from `syscall(2)` through ctypes (`core/primitives/pidfd.py`), since Python 3.12 has no `os.pidfd_open` on this build. Today's 2 s grace before SIGTERM is kept, then `kill_grace` before SIGKILL. On a kernel before 5.3 (Enterprise Linux 7 and 8) both answer ENOSYS: `open` then gives a pipe's reading end, closed at the other by a thread that waits on the process.
- V639 · `[runs]` is a machine setting: its defaults are in `framework3/schemas/defaults/runs.toml`, not in `run.toml`, and not in `added_keys.toml`.
- V640 · A worker's products are compared with today's by YODA's /RAW/ sums exactly and every other number within 1e-6 relative, because a deal group gives each event to the first free Rivet copy and the merged estimates' last digit follows the timing. Each copy's count and first warning are left out of the provenance comparison.
- V641 · `capture.Kept` keeps today's `status.Reader` record (warnings with count and first line, facts, the stat table, the summary, the last cross section), so a provenance equals today's.
- V642 · A worker links a library point into its Run under the point's lock (`point.enter`). A plain point's tidy removes its copies' `shards/`, a merged point keeps its shards' folders. An internal task runs `python -m core.cli` with `framework3/` first on `PYTHONPATH`. A clean task at STANDARD writes no log file.
- V643 · The overseer always copies its working `work.db` from `live/work.db`. A published copy that fails `quick_check` stops the start (`overseer.workdb_corrupt`); rebuilding it waits for `runs --rebuild`.
- V644 · The task machine gains `blocked|ready → failed` (`upstream`), `suspect → running` (`kept`), `done → ready` (`unmarked`, fence + 1), and any state but `done` → `done` (`found`). Recovery's step 2 leaves a held task to step 3.
- V645 · The wire gains `Requeue(task, fence, cause)` (a worker's death, no try) and `Envelope.to`. A `Want` with nothing ready is parked, answered when a task is ready or a `not_before` passes; `NoWork` only when nothing is blocked, ready or held. Another Run's envelope is never answered (`wire.refused`).
- V646 · A turn reads and sends through synchronous shadows of the asyncio sockets, and the overseer's clock is a constructor argument. uvloop is chosen by the process's entry.
- V647 · The weight tables (`stage_weights`, `task_weights`, `chain_weights`) are keys at `[errand]` and at a configuration, read key by key over 04's defaults. A chain table may be all 0 (the groups count equally); the stage and task tables refuse a zero sum. A group weighs its first tool's weight.
- V648 · *Replaced by V663 (round 63's P0d).* A foreman's `Want` carries its own free cores, one `Want` at a time, said again when they change; none while fewer cores are free than the smallest task needs.
- V649 · The overseer answers only a connection that said `Hello` to it; a re-`Hello` comes on a new socket, and what was held is resent after `Welcome`. A worker's `Bye` drops its parked `Want`; an `Assign` that reaches a worker no longer waiting goes back as `Requeue`.
- V650 · A foreman judges its overseer lost when a request other than a `Want` waits past `lost_after`, or when the endpoint's pid is dead on its own host.
- V651 · A run's stage weights reach the overseer as `meta.stage_weights`, written by the initiator.
- V652 · `f00` takes tasks of every place (`overseer`, `foremen`, `stage`), another foreman only `foremen`'s. While paused or stopping every `Want` stays parked.
- V653 · The asks include `kill` (every held task cancelled, then drained). A `cancel` of a task not running is refused and filed under `asks/refused/`. The owner check reads the file's uid. A launch's asks are kept as `logs/<attempt>/asks.<seq>/`.
- V654 · Under ARCHIVE a `pack` task (`<p>/pack`, place `overseer`, weight 0) is added for each point with logs once nothing else is pending. At the end the `.state` files move to `logs/<attempt>/state/` after every foreman has left (or after `lost_after`), `live/endpoint` is removed, and `close()` removes `live/overseer.lock`: `live/` keeps `work.db` alone.
- V655 · *Replaced by V663 (round 63's P0d).* An idle foreman offers itself whole (`WHOLE`): a task needing more cores than the foreman has runs alone on it, as today's direct runner does.
- V656 · The overseer binds `inproc://overseer-<run>.desk|beats` for `f00` beside its `ipc://` endpoints. `heimdall staff overseer` reads the launch's intensity and packaging from `work.db`, and removes its rundir once the run has ended. `run --wait` waits for the overseer process.
- V657 · `run` and `staff` take a hidden `--runs JSON` over `[runs]`' defaults (a test's fast beats).
- V658 · An internal stage's logs are `logs/<attempt>/stages/<stage>/[<p>/]`. A clean point at intensity 2 writes no record, so ARCHIVE packs no Parquet for it. A slow test of `tests3` runs only when `-m` names it.
- V659 · A new launch releases what the last launch's workers held (`initiator.release`, cause `lost`, their open tries ended `requeued`), in `write_workdb`'s transaction; Recovery's step 2 then finds done each whose `.complete` holds its identity.
- V660 · A process worker checks its foreman's pid each beat; gone, it stops its tool, commits nothing, sends no `Bye`, and closes with LINGER 0. A foreman's `ipc://` names carry the attempt.
- V661 · A foreman writes its last `.state` and sends `Bye` before it reaps its worker processes, within one `kill_grace` for all.
- V662 · `tests3/products.py` keys products by their path under `results/` (every library entry's product has the same name).

**Decisions** (the developer's, 2026-12-20; built in round 63's P0d):
- V663 · A foreman has a fixed number of workers, each running one task at a time; nothing counts free cores. Direct: `f00` has `parallelism` workers, and `"auto"` is the largest P whose demand fits the usable cores (today's `auto_parallelism`). Slurm: a foreman job of S CPUs has the largest P whose demand fits S (today's `cluster.slots`: Pythia and Rivet at weight 0.5 make 5 on 8 CPUs), and a numeric `parallelism` is not used, with today's notice. The demand is the costliest point's, so every task fits a worker.
