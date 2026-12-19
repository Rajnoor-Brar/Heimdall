---
id: live-overhaul
summary: Heimdall 3 is built beside today's code on the branch overhaul: its venv, its tree framework3/, its tests tests3/
affects: runner, verify
---

# The overhaul, while it is built

**Now holds:**
- Design 31 is built on the branch `overhaul`, in the worktree `~/Github/Heimdall-3`. Today's `framework/` and `tests/` run there as on `main`, untouched until the switch.
- The new packages live in a venv of their own, `<Himinbjorg>/venv3`, on the base's Python and seeing the base's packages. `env/overhaul.sh --sizes` resolves `recipes/config/overhaul.txt` and prints each wheel's size from PyPI without fetching; `env/overhaul.sh` makes the venv; `venv3/bin/python env/overhaul_probe.py` checks the five facts the design leans on (CURVE, SQLite ≥ 3.45, fastavro's zstandard levels, zstd Parquet, uvloop). The base and its lock are not touched until the merge.
- The new tree is `framework3/`: `core/` (primitives, logging, errand, tools, execution, offices, watcher, ui, cli), `painter/`, `plots/`, `documents/`, `stats/`, `reports/`, `utilities/`, `standard/`. Its ranks are pyproject.toml's `[tool.importlinter]` contracts, checked by `PYTHONPATH=framework3 ~/Himinbjorg/venv3/bin/lint-imports` and by `tests3/test_isolation.py`; nothing in it imports today's `runner`.
- Its tests are `tests3/`, run alone with the stack loaded: `taskset -c 0-5 nice -n 10 ~/Himinbjorg/venv3/bin/python -m pytest -q tests3`. They write only `<Himinbjorg>/forge/scratch/v3/` (roots, basetemp, hypothesis database), never the old suite's `forge/scratch/`.
- `core.execution.initiator.initiate` is design 01's initiator, steps 1–6, with nothing yet to call it: it plans, writes a Run's `configs/` (today's `config/` snapshot, staged in `configs.new/`), its `live/work.db` (a relaunch adds to the last one, its history kept) with `meta.id_widths`, `logs/<attempt>/` and the attempt's `begin` line in `logs/attempts.jsonl`, and on Slurm the CurveZMQ keys in `run/keys/` (0600). It refuses while a last launch may be live. Starting the overseer and handing over are round 62's.
- `core/logging/` holds design 03's logstreams with no staff yet to write them: `Stream` (a file's one writer), `capture` (a tool's output into records and its tail), `read` (any of `.avro`, `.parquet`, `.log`, `.log.zst`, merged in order), `pack` (`python -m core.logging.pack <records> --attempt N --point P`, ARCHIVE's Parquet), and `costs` (each packaging level's bytes and µs a record, measured; `python -m core.logging.costs` measures again).
- A Run's folder in the new tree (round 62): its inputs in `records/<R>/configs/` (today's `config/`), each point's one folder `records/<R>/points/<p>/` (its `{out}` and its outcome, `.complete`, `identity.json`, `provenance.json`, `merge.json`; a merged point's shards in `shards/<tag>/`). There is no `logs/<p>/` working folder; the attempt's logstreams are `logs/<attempt>/points/<p>/[<shard>/]<tool>.<fence>.avro`.
- `core.execution.worker.Worker` runs one task at a time for a foreman (design 01's worker), over ZeroMQ with `core.execution.wire`'s messages, as a process (`python -m core.execution.worker`) or a coroutine. It plans the Run from its own `configs/` and refuses a task whose identity is not the plan's; a point's tools run through `core.execution.supervisor` (process groups, pidfds, the OOM's cause from the cgroup); `identity.json` and `.complete` are written only after the overseer's `CommitOk`. No foreman or overseer calls it yet (P6).
- `core.execution.overseer.Overseer` is design 01's overseer core: it takes `live/overseer.lock`, works on a node-local copy of `live/work.db` (checked, then Recovery's four steps in one transaction), hands out ready tasks by `[runs] order` (`core.execution.order`), takes commits in two steps, readies a merge at its point's quorum and spares or cancels the rest (`core.execution.quorum`), expires leases to `suspect`, and publishes `live/work.db` every `publish_every`. Its records go to `logs/<attempt>/staff/overseer.<seq>.avro`. No foreman or entry starts it yet (P6b, P6e).
- `core.execution.foreman.Foreman` is design 01's foreman (Slurm's parts wait for round 63). It joins by `live/endpoint` (or the endpoints `f00` is given), spawns `slots` workers (its cores ÷ the smallest task's) as `forkserver` processes or inline coroutines (`[runs] workers`), and asks for work with its free cores, one `Want` at a time. It relays each other request and reply, folds beats into a throttled `ForemanBeat`, and respawns a dead worker (`[runs] respawn`), sending its task back with `Requeue`. When the overseer is lost it holds requests, says `Hello` again on a new endpoint `seq`, and exits 3 after `orphan_after`. The overseer answers only connections that said `Hello` to it, numbers a new foreman, and runs alone as `python -m core.execution.overseer <record> --attempt N --desk … --beats …`.
- Progress (design 04) is `core.logging.progress`: a task's, a group's, a point's, a stage's and the run's fraction, each with its `method`. Its weights are errand keys, at `[errand]` or a configuration, over 04's defaults: `stage_weights`, `task_weights`, `chain_weights` (a group weighs its first tool's, else 1, or 0 for a `flash_fast` tool). A negative weight, a stage's or task's zero sum, or an unknown key is refused at planning; a chain spec carries its task's share and its groups' weights.
- Rate and ETA (design 04) are `core.logging.rate`: `Bema`, the time-aware bias-corrected EMA of a count's rate (`[runs] rate_alpha`, `rate_min_samples`, over `beat_max` beats), a task's ETA, and the run's tail-aware ETA with its basis (`fleet`, `tail`, `unknown`) and method.
- `python -m core.cli stage pack <AER> --attempt N --point P` packs a point's logs; `stats`, `plot` and `report` are refused until round 64. `[runs]`' defaults are in `framework3/schemas/defaults/runs.toml` (`kill_grace`, `beat_min`, `beat_max`, `order`, `lease`, `publish_every`, `busy_wait`, `lost_after`, `rate_alpha`, `rate_min_samples`, `workers`, `respawn`, `orphan_after`, `state_every`).
- `pytest-textual-snapshot` is not yet pinned: its release pins pytest below 9, under the base's 9.1.

**Decisions** (round 61, made by its implementer, waiting for the developer's yes; .plans/Notes.md):
- V624 · The new packages live in `venv3` until the merge. `backports.zstd` is pinned, since fastavro 1.14 needs it for zstd on Python 3.12. `pytest-textual-snapshot` waits for round 63, because its release pins pytest below 9.
- V625 · Modules are copied, not moved, until the switch: each is in `framework3/COPIED.toml` with its source's blob, and `test_copies` names a changed source.
  - `stats/` and `documents/` are copied whole already, since the errand's checks import them.
  - The copy moves `stats.run_table`'s code digest, so each Run table is written once again after the switch.
- V626 · `framework3/runner/` is a shim. Each name it keeps is its new module (`sys.modules` aliased): the tool plugins' imports, rt2yd's two, and `from runner import results`. Any other name is refused, and the tree never imports it.
- V627 · `core.tools.planning.build_plans` is today's planning without the plot checks (round 64) and without `parallelism = "auto"`. In its place, the staff's slots decide how many points run at once.
- V628 · The graph:
  - a merged point's merge is its own task `<point>/merge`, stage `combine`, priority 1;
  - a task's cost is max(events, 1) × cores;
  - each run-level stage needs every task of the stages before it.
- V629 · A relaunch takes each task no worker holds back to `blocked` (cause `launch`), with its tries and requeues reset. A held task refuses the launch.
- V630 · `live/work.db` is written whole: the last launch's file is copied to `work.db.new`, added to in one transaction, set to `journal_mode=DELETE`, fsynced and renamed in. Publishing lives in `workdb.py`.
- V631 · Id widths: the foreman's are the digits of the most foremen an attempt may hold, and the worker's the digits of the most slots one foreman may hold, each at least 2. Both are kept in `meta.id_widths`.
- V632 · The log catalogue's sentences are written from designs 01–03. `workdb.corrupt` is an alias of `overseer.workdb_corrupt`.
- V633 · A packed point's Parquet:
  - holds `args` as one JSON string, plus the columns `shard`, `tool` and `source`;
  - has one row group a shard.
  On a row-count mismatch the Parquet is deleted and the `.avro` files kept, so a point never has both.
- V634 · The plan recorder (`tests3/golden/record.py`) runs on `tests3`'s roots and build, so identities and seeds are compared whenever the build digest is the recorded one.

**Stable pages need:** nothing until the merge; then `verify` names `tests3` and the runner's page is rewritten for `framework3/`.
