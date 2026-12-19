# 31 · 07 · Phases

**Rounds.** The steps below are built in five rounds, 61–65 ([the index](../../implementation/00_Index.md#design-31s-rounds-the-overhaul)). Round 61 re-cut P0–P4 and P11 from the code: a venv in place of M0, copies in place of `git mv`, P1c folded into P2, the graph in `core/tools`. For those steps its files hold, not this page: in git at round 61's close commit's parent ([Notes](../../Notes.md)), and what was built in `docs/live/overhaul.md` on `overhaul`. The later rounds are cut from this page at their pickup, re-verified then.

The build order in the worktree (G18 a), cut into steps of size S or M (R11). Each step has what makes it done (three bullets at most), its named check, the files it touches, and what it waits on. The steps whose blockers are all done are the frontier; only those may run side by side. Rounds are cut from these at stage 3, one or more steps a round. ⏸ marks a milestone where the work stops for the developer.

**Every check** runs in the worktree, with the stack loaded (`source gjallarhorn.sh`), from the repo's root, under `taskset -c 0-5 nice -n 10`, once `pgrep -af pytest` is empty, one pytest at a time, with 5k events at most. Written below as `pytest -q <path>` for `taskset -c 0-5 nice -n 10 python -m pytest -q <path>`. The new tree's tests live in `tests3/` until P10e. The old fast suite (`-m "not slow"`, about 22 min) stays green at every step until P10e.

**A golden failure** (an identity, a seed or a card's text differing from `main`'s) stops the step and is reported. It is never "fixed" by regenerating the golden file.

## P0 · The worktree and the environment

**P0a · The worktree** · S · Blocked by: the gate
- Done when: `../Heimdall-3` exists on branch `overhaul`, made from `main`'s head; it loads Himinbjorg's base and stack and holds no stack of its own; the old fast suite is green there.
- Check: the fast suite, `pytest -q -m "not slow"`.
- Files: none (git).

**P0b · A dry solve of the new base** · S · Blocked by: P0a
- Done when: the base's `pixi.toml` and `pixi.lock` are copied to `forge/scratch/base-solve/`, 05's packages added there and solved; the lock's diff is written to `diff.txt`; `build_stack.py --list` read against the scratch lock says no package changed (it has no `--plan`). Built in round 65, at the merge, if round 61's RQ1 is (a).
- Ask first: solving fetches conda-forge's repodata, a download, named with its size before it runs.
- If any package already in the base moves (version or build), stop and bring the diff. `pyarrow` is the likeliest cause: it links `zstd`, `lz4-c`, `openssl` and `libcurl`, which ROOT links too (`recipes/base.toml`). Then Q5 comes back with `polars` (it has its own Parquet writer and links none of them) as the way out.
- Check: `forge/scratch/base-solve/diff.txt`, shown to the developer: additions only.
- Files: `forge/scratch/` only.

⏸ **M0 · Installing into the live base.** `base/` is read by every checkout (invariants). On the developer's word: back up `base/pixi.toml` and `base/pixi.lock` to `base/backup-<date>/`, then P0c. The same word covers committing the `python_packages` list on `main` too (one commit, the list alone). Otherwise a `build_stack` run from `main` would find the base holds packages its settings do not name. `main`'s code imports none of them.

**P0c · Install and probe** · S · Blocked by: M0
- Done when: `recipes/settings.toml`'s `python_packages` holds 05's packages and `build_stack` has installed them; every app's `sha256` is unchanged; the probe prints each fact below.
- The probe: every package imports; `zmq.has("curve")` is true; fastavro's writer takes `codec_compression_level` for `zstandard` (a level-19 file is smaller than a level-1 one of the same records). If it does not: 03 § Packaging's fallback, noted in 00's decision log.
- Check: `python forge/scratch/probe_p0.py`; `sha256sum` of `apps/` before and after, equal.
- Files: `recipes/settings.toml`.

**P0d · The new tree's skeleton** · S · Blocked by: P0c
- Done when: `framework3/` holds 05's packages, empty; `pyproject.toml` holds the `import-linter` contract for 05's ranks; `tests3/conftest.py` sets the `HEIMDALL_*` roots into `forge/scratch/` exactly as `tests/conftest.py` does.
- Check: `lint-imports && pytest -q tests3`.
- Files: `framework3/**/__init__.py`, `pyproject.toml`, `tests3/conftest.py`.

## P1 · Primitives

**P1a · The golden recorder** · S · Blocked by: P0d
- Done when: `forge/golden/record.py`, run on `main` at a named commit, writes into `tests3/fixtures/golden.json`, for every point of `tests/fixtures/work` and the Demo errands, each point's identity parts (the inputs `identity.identity_parts` takes), identity, seed and each card's text; two runs give byte-equal files.
- Check: `python forge/golden/record.py --check` (records twice, compares).
- Files: `forge/golden/record.py`, `tests3/fixtures/golden.json`.

**P1b · The plain primitives** · M · Blocked by: P0d
- Done when: `errors`, `fileio`, `formats`, `labels`, `values`, `quantities` and `paths` are in `core/primitives/` with their tests in `tests3/core/primitives/`; nothing there imports `framework.runner`.
- Check: `pytest -q tests3/core/primitives && lint-imports`.
- Files: `framework3/core/primitives/`, `tests3/core/primitives/`.

**P1c · The golden primitives** · M · Blocked by: P1a, P1b
- Done when: `identity`, `serials`, `record` and `record_snapshot` are moved by `git mv`, then their imports adjusted; `results` and `hepfiles` become `manifest.py` and `results.py`; every recorded identity's parts hash to the recorded identity and seed.
- Check: `pytest -q tests3/core/primitives tests3/golden/test_parts.py`.
- Files: `framework3/core/primitives/`, `tests3/golden/`.

## P2 · Errand and tools, and the task graph

**P2a · The errand** · M · Blocked by: P1c
- Done when: `config`, `config_chain`, `config_check`, `config_imports`, `config_model`, `schema`, `derived`, `sweep` and `sweep_sets` are in `core/errand/` with their tests; `run.schema.json` regenerated equals `main`'s.
- Check: `pytest -q tests3/core/errand`.
- Files: `framework3/core/errand/`, `tests3/core/errand/`.

**P2b · The tools** · M · Blocked by: P2a
- Done when: `tools`, `tools_argv`, `tools_cards`, `tools_check`, `tools_folders`, `tools_packages`, `tools_point`, `cards` and `plugins` are in `core/tools/` with their tests; argv keeps its `{out}` and `{res}` placeholders exactly (`tools_argv.py:345`).
- Check: `pytest -q tests3/core/tools`.
- Files: `framework3/core/tools/`, `tests3/core/tools/`.

**P2c · Golden, end to end** · S · Blocked by: P2b
- Done when: every recorded point, planned by the new tree from its errand, has the recorded identity, seed and card texts.
- Check: `pytest -q tests3/golden`.
- Files: `tests3/golden/test_plan.py`.

**P2d · The task graph** · M · Blocked by: P2c
- Done when: `core/errand/graph.py` (from `session_plan`, `configure`, `stages`, `post`, `quorum`, `request`) builds tasks, deps and `TaskSpec`s with no I/O; each fixture configuration's graph has the units, shards, merges and stages of `main`'s `--plan` (recorded once as JSON by P1a's script); kinds (`chain`, `internal`) and places (`overseer`, `foremen`, `stage`) are set.
- Check: `pytest -q tests3/core/errand/test_graph.py`.
- Files: `framework3/core/errand/graph.py`, `plan.py`.

## P3 · `work.db` and the initiator

**P3a · The schema and its one writer** · M · Blocked by: P0d
- Done when: 02's DDL and `workdb.transition` exist; each `CHECK` refuses its bad row (one test each); the hypothesis state machine holds: no illegal state, fences only rise, `shards_done` exact, `tries` and `requeues` counted apart, `busy` in neither.
- Check: `pytest -q tests3/core/execution/test_workdb.py`.
- Files: `framework3/core/execution/workdb.py`, `schema.sql`.

**P3b · Publishing** · S · Blocked by: P3a
- Done when: 02 § Publishing is built; a reader opening `live/work.db` in a loop through 100 publishes never fails and never sees a half-made file; an unchanged database is not published; `publish_ms` is measured.
- Check: `pytest -q tests3/core/execution/test_publish.py`.
- Files: `framework3/core/execution/workdb.py`.

**P3c · The initiator** · M · Blocked by: P2d, P3b
- Done when: 01's steps 1–8 run, including `id_widths` and the three-way live check; a test kills it at each step and finds no partial Run; each of the three checks alone refuses a live Run; `heimdall run --plan` on the new path prints what `main`'s does for the fixtures.
- Check: `pytest -q tests3/core/execution/test_initiator.py`.
- Files: `framework3/core/execution/initiator.py`, `framework3/core/cli/run.py`.

## P4 · Logstreams (beside P1–P3)

**P4a · Streams, the catalogue, intensity** · M · Blocked by: P0d
- Done when: `Stream` writes 03's records at each packaging level's Avro settings; every code a writer emits is in `schemas/logs.toml` with each arg its text names; a writer killed by `SIGKILL` leaves a file that reads to its last whole block.
- Check: `pytest -q tests3/core/logging/test_stream.py tests3/core/logging/test_catalogue.py`.
- Files: `framework3/core/logging/stream.py`, `catalogue.py`, `schemas/logs.toml`, `schemas/logs/record.avsc`.

**P4b · Capture** · M · Blocked by: P4a
- Done when: split escapes, `\r` frames and invalid UTF-8 pass as unit cases; the tail ring writes `<tool>.<fence>.log`; a killed whole-stream `.log.zst` reads with `zstdcat` to its last frame.
- Check: `pytest -q tests3/core/logging/test_capture.py`.
- Files: `framework3/core/logging/capture.py`, `ring.py`.

**P4c · Readers, the pack, the costs** · M · Blocked by: P4b
- Done when: `read.py` reads every format of 03; `heimdall stage pack` packs a recorded point, keeps row counts equal, and deletes the `.avro` files only after reading back; a forced mismatch keeps them and logs `pack.mismatch`.
- And: each packaging level's bytes and write cost a record, measured on a recorded TRACES stream, are in `costs.py`. A test holds them within a factor of two.
- Check: `pytest -q tests3/core/logging/test_read.py tests3/core/logging/test_pack.py tests3/core/logging/test_costs.py`.
- Files: `framework3/core/logging/read.py`, `pack.py`, `costs.py`.

## P5 · The worker

**P5a · The toolchain supervisor** · M · Blocked by: P4b
- Done when: groups start at once, each tool in its own process group with a `pidfd`, the worker a subreaper; a killed tool's grandchild is reaped; stall and timeout fail with their causes.
- And: an OOM kill reads as cause `oom`. The test needs a delegated cgroup v2; where there is none it is skipped and says why.
- Check: `pytest -q tests3/core/execution/test_supervisor.py`.
- Files: `framework3/core/execution/supervisor.py`.

**P5b · The worker** · M · Blocked by: P5a, P3c
- Done when: a worker under a fake foreman (real sockets, `ipc://`) runs one fixture point, and its products, `provenance.json` and counts equal `main`'s run of that point; `CommitDenied` leaves nothing written; a held library entry gets `Busy`.
- And: an internal task runs its `heimdall stage` subprocess.
- Check: `pytest -q tests3/core/execution/test_worker.py`.
- Files: `framework3/core/execution/worker.py`, `framework3/core/cli/stage.py`.

**P5c · What a worker costs** · S · Blocked by: P5b
- Done when: a worker's RSS is measured as a process and inline and written into `costs.py`, which `--plan` states (`slots × worker RSS`); the inline worker runs P5b's point to the same products; no worker imports matplotlib, yoda, pyarrow or textual.
- Check: `pytest -q tests3/core/execution/test_worker_cost.py`.
- Files: `framework3/core/execution/worker.py`, `framework3/core/logging/costs.py`.

## P6 · Overseer and foreman, direct

**P6a · The overseer's core** · M · Blocked by: P5b
- Done when: assignment by `finish_points`, leases, two-step commits, quorum and spares, and 02 § Recovery's four steps work over fake workers on `inproc://`; a sharded point merges once; spares are cancelled.
- Check: `pytest -q tests3/core/execution/test_overseer.py`.
- Files: `framework3/core/execution/overseer.py`, `order.py`, `quorum.py`.

**P6b · The foreman** · M · Blocked by: P6a
- Done when: `Hello`, `Welcome` and its number work, with ids padded to the widths; workers are spawned as processes and inline; when its overseer is killed, a foreman keeps its outcomes and says `Hello` to the successor.
- Check: `pytest -q tests3/core/execution/test_foreman.py`.
- Files: `framework3/core/execution/foreman.py`, `wire.py`.

**P6c · States, asks, the end** · S · Blocked by: P6b
- Done when: the `.state` files hold 02's fields; asks are applied, or refused by uid; stop, then resume, reruns nothing complete; the last view moves into `logs/<attempt>/state/`.
- Check: `pytest -q tests3/core/execution/test_asks.py tests3/core/execution/test_state.py`.
- Files: `framework3/core/execution/overseer.py`, `asks.py`, `framework3/core/logging/state.py`.

**P6d · The Demo, direct, end to end** · M · Blocked by: P6c
- Done when: the Demo errand run directly has `main`'s identities and products; `kill -9` of the overseer mid-run, then a resume, loses nothing and runs nothing twice; under ARCHIVE each point's logs are packed.
- Check: `pytest -q -m slow tests3/integration/test_direct_demo.py`.
- Files: `tests3/integration/`.

⏸ **M1** · The developer runs a real direct study in the worktree, on a copy of a work dir, never the real one. Blocked by: P6d.

## P7 · Slurm

**P7a · Submission** · M · Blocked by: P6d
- Done when: the overseer's script (job name, `singleton`, `--requeue`), the foremen's and the stage foremen's are written as 01 says, checked against fixtures; the probe tries `sbatch --test-only` from a node, a node-to-node TCP connection on the advertised address, and `zmq.has("curve")`.
- Check: `pytest -q tests3/core/execution/test_slurm_scripts.py tests3/core/offices/test_probe.py`.
- Files: `framework3/core/execution/slurm.py`, `framework3/core/offices/probe.py`.

**P7b · Keys, bind, advertise** · S · Blocked by: P6b
- Done when: a socket without the client key is refused and logged `wire.refused`; `[slurm] advertise` overrides the address; no key appears in any log or `.state`.
- Check: `pytest -q tests3/core/execution/test_wire_auth.py`.
- Files: `framework3/core/execution/wire.py`, `keys.py`.

**P7c · Loss, replacement, walltime** · M · Blocked by: P7a
- Done when: with fake `squeue` and `sacct`, a lost foreman's tasks go back to `ready` with no try used; replacements stop at `replace`; a walltime handoff cancels its tasks as `requeued`; `requeues` past its cap fails the task.
- Check: `pytest -q tests3/core/execution/test_slurm_faults.py`.
- Files: `framework3/core/execution/overseer.py`, `slurm.py`.

**P7d · The drills on the cluster** · M · Blocked by: P7b, P7c, and the developer's word on the partition and node count (it submits jobs on their allocation)
- Done when: the research's drills pass. SIGSTOP a foreman past its lease: no double commit. Kill a foreman: its tasks are requeued. Kill the overseer: the successor reconciles. Two final shards at once: one merge. Drop a watcher and reconnect it. Submit a second overseer: Slurm holds it.
- Check: `forge/drills/run.sh`; its report goes into 00's Progress.
- Files: `forge/drills/`.

## P8 · Progress and ETA (beside P7)

**P8a · Progress and weights** · S · Blocked by: P6a
- Done when: 04's keys and their schema exist; 04's worked examples hold as cases (50.0 % at 500 of 1,000; spares beyond the quorum add nothing; absent stages renormalise; `pack` and `sync` weigh 0); the `method` text names the weights used.
- Check: `pytest -q tests3/core/logging/test_progress.py`.
- Files: `framework3/core/logging/progress.py`, `schemas/defaults/run.toml`.

**P8b · Rate and ETA** · S · Blocked by: P8a
- Done when: the time-aware BEMA equals the plain one at regular beats; a burst of throttled beats counts by time, not by number; a simulated fleet with a straggler has its ETA lock to the straggler.
- Check: `pytest -q tests3/core/logging/test_rate.py`.
- Files: `framework3/core/logging/rate.py`.

## P9 · The watcher and the app

**P9a · The watcher's view** · S · Blocked by: P8b
- Done when: recorded `.state` fixtures give the expected view models; a file whose `seq` stops moving greys after `lost_after` on the watcher's own clock; nothing in `core/watcher/` does arithmetic on a number it read, which a test checks by grep for operators on `.state` fields.
- Check: `pytest -q tests3/core/watcher`.
- Files: `framework3/core/watcher/`.

**P9b · The Watch tab** · M · Blocked by: P9a
- Done when: the prototype's Watch tab is rewired to the view model; snapshot tests pass for a direct run, a Slurm run with a lost foreman and a finished run; a table of 2,000 rows scrolls with `render_line`, not `DataTable`.
- Check: `pytest -q tests3/core/ui/test_watch.py`.
- Files: `framework3/core/ui/screens/watch.py`, `widgets/`, `styles/`.

**P9c · The other tabs and the plain watch** · M · Blocked by: P9b
- Done when: Runs, Run, the AER picker and the command screen work; `heimdall` opens the app; `runs -w --plain` and a pipe print plain lines.
- Check: `pytest -q tests3/core/ui`.
- Files: `framework3/core/ui/`, `framework3/core/cli/`.

⏸ **M2** · The developer uses the app on a live run. Blocked by: P9c.

## P10 · The readers, the rest, the switch

**P10a · Reading a Run, part 1** · M · Blocked by: P9a
- Done when: `runs`, `status`, `show`, `log` and `--why` read the new records; each one's output on P6d's Run says what `main`'s says on the same study (one test a command).
- Check: `pytest -q tests3/core/cli/test_readers_a.py`.
- Files: `framework3/core/cli/`, `framework3/core/ui/printers/`.

**P10b · Reading a Run, part 2** · M · Blocked by: P10a
- Done when: `diff`, `reproduce`, the `results` API, `u-lib`, `u-rec` and `archive` read the new records, tested the same way.
- Check: `pytest -q tests3/core/cli/test_readers_b.py tests3/utilities`.
- Files: `framework3/core/primitives/results.py`, `framework3/utilities/`.

**P10c · Painter, plots, stats** · M · Blocked by: P1b (beside P2–P9)
- Done when: they are moved with their tests; their outputs on the fixtures are byte-equal to `main`'s (figures compared as the old tests compare them).
- Check: `pytest -q tests3/painter tests3/plots tests3/stats`.
- Files: `framework3/painter/`, `plots/`, `stats/`.

**P10d · Documents, reports, offices, schemas, standard, make** · M · Blocked by: P10c
- Done when: each is moved with its tests; tool folders are found in the same order (work dir, Himinbjorg, Heimdall); the one-line `framework/work.mk` includes `make/work.mk`.
- Check: `pytest -q tests3/documents tests3/reports tests3/core/offices tests3/standard`.
- Files: `framework3/documents/`, `reports/`, `core/offices/`, `schemas/`, `standard/`, `make/`.

**P10e · The switch** · M · Blocked by: P10b, P10d, M2
- Done when: `framework3/` is renamed `framework/`, `tests3/` moved into `tests/` along the tree, and the old `runner/` deleted; the fast suite and then the slow suite pass, each alone; `heimdall docs --drift` lists the pages to rewrite.
- Check: `pytest -q -m "not slow"`, then `pytest -q -m slow`.
- Files: the whole tree.

## P11 · Recipes (beside anything after P0a)

**P11 · `recipes/` reorganised** · S · Blocked by: P0a
- Done when: the layout of 05 § recipes is made with `git mv`, contents unchanged; `install.sh`, `gjallarhorn.sh`, `launch.sh` and `shellrc` are updated in the same commit; `build_stack --plan` says nothing changed and `verify.py` passes.
- Check: `python recipes/engine/build_stack.py --plan`, `python recipes/engine/verify.py`, `./install.sh --help`.
- Files: `recipes/`, `install.sh`, `gjallarhorn.sh`, `launch.sh`, `shellrc`.

## P12 · Migration and docs

**P12a · The rewrite script** · M · Blocked by: P10e
- Done when: `forge/rewrites/records_v3.py --dry-run` on a copy of a real work dir maps every Run, and every moved `identity.json` equals a replan's. Running it on the developer's work dirs is their order, never part of the round.
- Check: `python forge/rewrites/records_v3.py <copy> --dry-run --verify all`.
- Files: `forge/rewrites/records_v3.py`.

**P12b · The live docs** · M · Blocked by: P10e
- Done when: every page `docs --drift` listed is rewritten or removed; `docs/MAP.md` is regenerated.
- Check: `heimdall docs --drift` lists nothing.
- Files: `docs/`.

**P12c · The registry and local queue's plan** · S · Blocked by: P10e
- Done when: G25's plan is written as its own design plan, not built.
- Check: the developer reads it.
- Files: `.plans/design_plans/<NN>_registry/`.

## P13 · Review and merge

⏸ **P13** · Blocked by: P12a, P12b. Stage 4 by another session; stage 5's close; on the developer's word, `overhaul` merges into `main` and `main` is tagged `heimdall-2-final` at its parent. Check: the review's verdict, and both suites at the merge commit.

## The lanes, at a glance

- **The spine**: P0a → P0b → ⏸M0 → P0c → P0d → P1a + P1b → P1c → P2a → P2b → P2c → P2d → P3c → P5b → P6a → P6b → P6c → P6d → ⏸M1 → P7a → P7c → P7d.
- **Beside it, from P0d**: P3a → P3b, joining at P3c; P4a → P4b → P4c; P4b → P5a, joining at P5b.
- **From P1b**: P10c → P10d.
- **From P0a**: P11.
- **From P6a**: P8a → P8b → P9a → P9b → P9c → ⏸M2; and P9a → P10a → P10b.
- **From P6b**: P7b, joining at P7d.
- **The end**: P10b + P10d + M2 → P10e → P12a, P12b, P12c → ⏸P13.

## Migration safety, in short

- **Expand, then contract**: the new tree lives beside the old until P10e; the old suite stays green until then; old Runs are read by nobody new until the rewrite script maps them (G15 a).
- **No point reruns** because of the overhaul: held by P1c and P2c's golden identities and P12a's replan check.
- **The live base** changes once, at M0, on the developer's word, with a backup, and only by additions (P0b proves it first).
- **Rollback**: until the merge, `main` is untouched but for M0's one-line list; after it, the old code is at the tag `heimdall-2-final`, and the rewrite script keeps every original file in its backup.
