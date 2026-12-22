# Round 66 · P1 · What the switch left refused

Round 65's inventory (V696) refused these naming I-297 or I-296; a study uses them daily. Each is carried with its old tests' cases (from `heimdall-2-final`: `tests/runner/test_cli*.py`, `test_run_phases.py`, `test_sync.py`, the sweep's tests), and the inventory says `carried`.

### P1a · `run --keep`, `--restat`, `--redraw` (S)

- **Acceptance:**
  - The flags (and their `[heimdall]`/`[heimdall.run]` preferences: `keep`) reach the late stages: the initiator writes them into `work.db`'s run meta, and `heimdall stage stats|plot` read them as `u-res stats --restat` and `plot --redraw` do; `--keep` keeps what today's keeps (its old tests' cases say what).
  - The inventory's three entries say `carried`; `refuse_inventoried` no longer names I-297 for them.
- **Check:** `$T tests/core/cli/test_run.py tests/core/cli/test_inventory.py tests/core/cli/test_stage.py`.
- **Files:** `framework/core/cli/run.py`, `core/execution/initiator.py`, `core/cli/stage.py`, `core/cli/INVENTORY.toml`, tests.
- **Seam:** a launch's `work.db` meta; the stage subprocess.
- **Blocked by:** P0.
- **Log:**
  - 2026-12-22: done. New metadata/stage/parser regressions RED **3 failed**; the first GREEN focus exposed comma-separated keep words not flattened, corrected at both request adapters. Final focused acceptance including inherited flags, one-CLI, keep cases and golden **106 passed / 7.58s**. `run_options` in published meta carries effective keep words and late flags; worker replan restores keep words, stats/plot read force/redraw. Inventory carried. No full-suite repetition for these local fixes; phase gate remains after P1c.

### P1b · `sweep_runs` (M) · Q2 a

- **Acceptance:**
  - `heimdall run <A>/<E>` with `[errand].sweep_runs` (a list, or `true` for every swept configuration in file order, as `docs/stable/guide/sweeps.md` says) checks every configuration first (one bad starts nothing; `--points` refused, as today), then:
    - Slurm: every configuration's launch made (its `records/<AER>/`), its overseer job submitted with `--dependency=afterany:<the last's job>`; one line a configuration naming its job.
    - direct: each launched when the last ends; in the foreground by `run` itself; with `--detach`, by one detached chain process (`heimdall staff chain <A>/<E> --attempt …`, hidden), whose pid is in each Run's `attempts.jsonl` `begin` line.
  - A configuration failing does not stop the next (today's queue went on); the summary names each Run's verdict.
  - `runs` lists the chain's Runs as separate Runs; `runs -s` on the chain's next Run before it starts cancels it (Slurm: `scancel`; direct: the chain skips it), said.
- **Check:** `$T tests/core/cli/test_sweep_runs.py`; `$T -m slow tests/integration/test_sweep_runs_emulated.py` (the emulated Slurm, two configurations of the Demo).
- **Files:** `framework/core/cli/run.py`, `core/execution/slurm.py` (the dependency), a chain module in `core/execution/`, tests.
- **Seam:** the emulated Slurm's dependency (`tests/fake_slurm.py` learns `afterany`); a direct chain on two tiny configurations.
- **Blocked by:** P1a.
- **Log:**
  - 2026-12-22: done, `fd77a472`. Direct regressions RED 3 failed/1 passed; direct GREEN 4 passed. Every configuration preflighted before a staff starts; foreground chain and one detached hidden staff process, begin-line pid, failed-first continuation and queued direct stop covered. Emulator afterany RED on option parsing, then corrected to honour CLI dependency options and wait for ended predecessors. The first combined focus had a test-only wrong state-folder read (27 passed, 1 failed); corrected to `install()`'s returned `FAKE_SLURM`, failed scratch retained, owned-process guard zero. Pending Slurm stop RED on missing cancellation, implemented by cancelling pending jobs before any overseer and closing their attempt. Final focused acceptance with initiator/readers/golden **50 passed / 33.64s**. Named slow two-Demo check **1 passed / 14.60s**, no skips, 2,000 events per configuration. Import contracts **3 kept / 0 broken**, 285 files.

### P1c · `heimdall stage sync` (S) · I-296

- **Acceptance:**
  - Today's sync job (`[slurm] sync`, `[slurm.sync_job]`, `rsync --copy-links`, V583's line) is the `sync` stage: a run-level task after the late stages on a Slurm Run with `sync` set, placed as its own job (`[slurm.sync_job]`'s resources), round 64's A23.
  - Its old tests' cases (`test_sync.py` at `heimdall-2-final`) pass, the rsync's argv equal to today's.
- **Check:** `$T tests/core/cli/test_stage.py tests/core/tools/test_graph.py`; the emulated Slurm's sync case.
- **Files:** `framework/core/cli/stage.py`, `core/tools/graph.py`, `core/execution/slurm.py`, tests.
- **Seam:** the stage subprocess; the graph.
- **Blocked by:** P1b.
- **Log:**
  - 2026-12-22: focused implementation acceptance **130 passed / 3.65s** (stage, actual local rsync, retries, graph, workdb and overseer). RED proved missing stage, wrong sync-job resources, success-only dependencies and sync affecting verdict. Two initially malformed synthetic-row assertions were corrected before the semantic RED; no product fix from those setup errors. Emulated Slurm sync produced the actual delivered tree and done sync task on its own job, but its first assertion also matched the input config's filename; exact marker lookup corrected. Named slow final **1 passed / 3.56s**. Per-client outcomes and old rsync flags preserved. Remote discovery limitation filed in Implementation_Issues rather than expanding the transfer contract during this step. Entry/golden and phase suites next.

### P1d · The chain ends what it began (M) · I-302

Round 65's review read P1b and probed it (scratch roots, `49fe9ce1`). `run.sweep` begins every Run first, then runs them in turn, and nothing ends the later ones when the chain does not get to them.

- **Proven:**
  - Ctrl-C on a foreground chain, and `kill -9` of it: the going Run ends `done`; the next stays `lost?` for ever (`begin`, no `end`). `runs <it> -s` answers `queued chain will skip it`, and nothing ever will: `chain.pending` never asks whether `chain_pid` lives.
  - `sbatch` refusing the second of three jobs (a user's job limit): the command exits 2, the second Run `failed`, the third `lost?` for ever.
  - `run` beside a live direct Run records V701's warning; a sweep records none (`run.sweep` passes no `notices`).
- **Acceptance:**
  - A chain that stops early, whatever the way it can still act on (Ctrl-C, SIGTERM, a refused `sbatch`, an exception), ends each Run it never started: `verdict = "stopped"`, `by = "chain"`, the cause said once. The going Run is left going, as Ctrl-C on one `run` leaves it. Slurm jobs already submitted stay.
  - A chain killed outright: `chain.pending` is true only while `chain_pid` is alive on this host (its start time compared, so a reused pid is not taken for it); a Run whose chain is dead reads as stopped, cause `chain gone`, in `runs`, and `runs -s` ends it.
  - `sweep` passes `beside_live()` on a direct launch, once, for the first Run.
  - `--wait` on Slurm follows the attempt it submitted (`plain.follow`, as `run` does), not the Run's latest.
- **Check:** `$T tests/core/cli/test_sweep_runs.py`; `$T -m slow tests/integration/test_sweep_runs_emulated.py`.
- **Files:** `framework/core/cli/run.py`, `core/execution/chain.py`, `core/watcher/runs.py`, `core/cli/runs.py`, tests.
- **Seam:** a real chain process signalled; the emulated `sbatch` refusing its second call.
- **Blocked by:** P0a2.
- **Log:**
  - 2026-12-22: done, `06b222db`. RED on the old code: 5 errors, 2 failures and one hang (stopped). `chain.ending` ends each Run never started, on Ctrl-C, SIGTERM, SIGHUP, a refused `sbatch` or an exception; `core/primitives/processes.py` says whether a chain lives, by boot and start time (`chain_started`). A waiting Run reads `queued` in `runs`, one whose chain died `stopped (chain gone)`. `test_sweep_runs.py` 13 passed; runs, watch, scan, initiator, imports, sizes 45; the slow one 1; `test_docs.py` 775; imports 3 kept.

### P1e · A synced Run keeps its keys at home and can be read (S) · I-303, Q6

- **Proven**, on the tree P1c's own slow test delivered:
  - `run/keys/server.key_secret` and `client.key_secret` arrive on the client: `site._send` leaves out `logs/` alone. They are the Run's CURVE secrets, which let their holder speak to its overseer while it lives.
  - `live/endpoint`, `overseer.state`, `overseer.lock` and `foremen/*.state` arrive as a going Run's; `runs` on the client finds no Run (`scan` looks for `logs/attempts.jsonl`), `log` refuses it, `show`, `status` and `unify` read it, and `unify` copies the keys on.
- **Acceptance:**
  - Never sent, by `sync`, `retrieve` or `unify`: `run/keys/`, `live/` but `work.db`. A test lists what a client holds.
  - Q6 (a): `logs/attempts.jsonl` goes with the final marker, with an `end` line of the points' verdict, `by = "sync"`; `runs`, `log`, `show`, `status` and `unify` on the client read the Run as ended. The other `logs/` stay home, as today.
- **Check:** `$T tests/core/cli/test_stage_sync.py tests/utilities`; `$T -m slow tests/integration/test_sync_emulated.py`, reading the client's copy with each of the five commands.
- **Files:** `framework/core/offices/site.py`, `utilities/fetched/fetched.py`, tests.
- **Blocked by:** P1d.
- **Log:**
  - 2026-12-22: done, `30bdb401`. One rule, `paths.stays_home`, with its rsync filters, for `sync`, `retrieve` and `unify`; a test holds that both say the same. `stage sync` makes the `end` line from `work.db`; the overseer publishes that before it hands a sync out. RED seen for `unify` and the publish; for `sync` and `retrieve` the fixture itself was wrong on the old code (errors), so their RED was not seen. `test_stage_sync.py` and `tests/utilities` 77 passed; `test_overseer.py` passed; the slow one 1 passed, its copy read by `runs`, `log`, `show`, `status` and `unify`; `test_docs.py` 775; imports 3 kept.

### P1f · P1's own failures (S)

- **The gates at `49fe9ce1`** (Codex's run, 2026-12-22; read by the review): slow **163 passed**, 1630 s; fast **5 failed**, 5683 passed, 6 skipped, 2209 s. The review's own run: the same five failed, 5683 passed, 6 skipped, 2099 s; slow 163 passed, 1548 s.
- **Acceptance:**
  - `run --keep` has a completion kind (`test_complete.py::test_every_argument_of_every_command_has_a_kind_or_is_free_text`).
  - `test_cluster.py::test_stages_are_named_and_alone`'s two cases expect P1b's answer (`configuration 'three' has no post tools`), not "round 66".
  - `docs/reference/commands.md` and `docs/MAP.md` made again (`test_docs.py::test_the_generated_pages_are_current`).
  - `test_draw_pool.py::test_stop_at_one_slot_leaves_no_part_file`: failed in both full runs (Codex's and the review's), so it is no chance: found and fixed, not run again until green.
- **Check:** those files; then the phase end.
- **Blocked by:** P1e.
- **Log:**
  - 2026-12-22: done, `4e1447bd`. The draw-pool failure is no fault of the pool: both full runs were started in the background, which hands a process SIGINT ignored, and Python then raises no KeyboardInterrupt. Shown: the same test passes in the foreground and fails with SIGINT ignored. The suite takes the handler back (`tests/conftest.py`), and passes with SIGINT ignored. Found beside it: `test_complete.py`'s parser case read an earlier test's results, and failed in a fresh forge; it makes its own.

### P1g · Spares go last, and step in for a failed shard (M) · I-261, Q7

The developer's request, 2026-12-22.

- **Today** (`49fe9ce1`): a spare is a shard like the others. `graph.build` queues it with them, and `order.pick` puts equal costs in the file's order, so two points of two shards and two spares go out `A/s1, A/s2, A/s3 (spare), A/s4 (spare), B/s1 …`: A's spares before B's needed shards. `Submitter._foremen` counts every spare as work left when it sizes the jobs.
- **Acceptance:**
  - A task says it is a spare (`tasks.spare`, set by `graph.build` for the shards past the quorum). While it is one, `order.pick` hands it out only when no other task is ready, under each `[runs] order`.
  - **Stepping in:** in the transaction where a shard fails for good (its tries spent; a retry is no failure), its point's next queued spare stops being one and takes a needed shard's place in the order. The rule: a point's needed shards done, going or to come, its spares stepped in or already started among them, are never fewer than its quorum while it has a spare left. A Notice names both: `shard.stepped_in`.
  - `[runs] spares` says when the others run: `"last"`, by free workers once nothing else is ready; or `"on_failure"`, never. The default is `"last"` (Q7 a).
  - Slurm: a spare that has not stepped in asks for no foreman and keeps none: `_foremen` leaves it out of the work left. Under `"on_failure"` it is not waited for either (`_pending`, the overseer's end).
  - At the quorum the rest are `spared`, as today. A Run taken up again, by a new overseer or a new launch, counts its failed shards and steps spares in by the same rule.
  - `--plan`, `status` and the app say `2 spares, waiting`; the progress is as it is (spares past the quorum add nothing).
  - No identity, seed or shard name moves: a merged point hashes every shard and `spares: K` whichever ran, and which were merged is recorded as today. Golden green.
- **Check:** `$T tests/core/execution/test_order.py tests/core/execution/test_overseer.py tests/core/tools/test_graph.py tests/core/tools/test_spares.py tests/golden` (a named file that does not exist is made); `$T -m slow` on the emulated Slurm: a point whose shard fails for good is completed by its spare, with no job more than without spares.
- **Files:** `framework/core/execution/schema.sql`, `workdb.py`, `order.py`, `quorum.py`, `overseer.py`, `slurm.py`, `settings.py` there, `core/tools/graph.py`, the plan's printer, `docs/live/overhaul.md`, tests.
- **Seam:** `order.pick` on a hand-made `work.db`; the overseer over fake workers, one shard failing for good.
- **Blocked by:** P1f.
- **Log:**
  - 2026-12-22: done. RED: 28 failed on the old code. `quorum.step_in` counts from the tasks alone. Order, overseer, submitter, workdb, settings and spares: 130 passed after two corrections of my tests; graph, watch, logging and shards views 215; machine, foreman, initiator 27; `test_spares_emulated.py` 2 passed (`last`, `on_failure`), at most one foreman a needed task; golden 11; docs 781; imports 3 kept.

### P1h · A foreman that gets no node is retired (M) · I-305

The developer's request, 2026-12-22: work is handed out as workers ask, so no task belongs to a job that has not started, and letting that job go loses nothing but its place in the queue.

- **Today** (`49fe9ce1`, read, not run):
  - A foreman job never started is cancelled at the Run's end alone (`overseer.end`). `Submitter._foremen` only adds: when the work left shrinks, or `runs --jobs` lowers the limit, the jobs still pending stay, and one may start late with nothing to do.
  - `overseer._ask_slurm` skips a job in `submitted`, so one that was cancelled or can never start is never noticed. It counts as alive (`_foremen`), so it is not replaced, and when it is the only one the Run waits for ever (I-305).
  - Under `[slurm] spread` a job is pinned to a node (`--nodelist`), and pends there when the node is taken meanwhile, whatever else is free.
- **Acceptance:**
  - Pending jobs are asked about: one `squeue` for all of them, at most once a minute, in a thread: state and reason. One that ended before it started is lost, replaced by today's rule. Shown in `runs` and the app: `f03 pending 12 min (Priority)`.
  - **Retired at once:**
    - *not needed:* the foremen up and pending are more than `mix` wants for the work left (waiting spares not counted, P1g); the longest expected wait goes first, else the newest;
    - *cannot start:* its reason is one that waiting does not clear (a list in `slurm.py`, each named with its meaning: bad constraints, a time or size over the partition's limit, a dependency never satisfied). Its size is given up, as after `replace`, so a smaller `sizes` entry takes the work, or `slurm.no_foremen` ends the Run saying why;
    - *pinned to a taken node* (`spread`): placed again by `sinfo`.
  - **Retired by a timeout** (the developer, 2026-12-22): `[slurm] retire_after`, `"30m"` in the schema's defaults, `0` for never. Counted from the submission, and only while another foreman is up. That size is not submitted again while a foreman is up; a smaller `sizes` entry may take its place. Should the last foreman up end with work left, the size is open again.
  - The way out: `scancel --state=PENDING <job>`, so a job Slurm starts at that moment is not killed. It is `gone`, reason `retired: <why>`, only once Slurm says it ended; one that says `Hello` first is kept. A Notice `foreman.retired`. No try, no requeue, no count against `replace`.
  - A Run with no foreman up is never left with none for mere waiting: a full cluster is waited for, as today.
- **Check:** `$T tests/core/execution/test_submitter.py tests/core/execution/test_overseer.py`; `$T -m slow` on the emulated Slurm: two foremen, one held pending: the other does all the work, the pending one is retired, the Run ends `done`; a job cancelled while pending, alone, is replaced; one started between the decision and the `scancel` is kept; with no other foreman up, the timeout passes and the job stays; the last foreman up ending with work left, the retired size is submitted again.
- **Files:** `framework/core/execution/slurm.py`, `overseer.py`, `framework/schemas/run.toml`, the notice in `core/logging/catalogue.py`, the readers' foreman line, `docs/live/overhaul-slurm.md`, `tests/fake_slurm.py` (a held job, its reason, `scancel --state`), tests. P14a's relay carries the same `squeue` and `scancel`; P7d2 gains a drill: a foreman asked for more than the partition gives.
- **Blocked by:** P1g.
- **Log:**
  - 2026-12-22: done, `5fd3be90`. RED: 26 failed on the old code (one case, waiting left alone, passed there as it should). `test_retire.py` 28 passed; submitter, faults, scripts, overseer, asks passed; watcher, ui, errand, logging passed after the foreman table was kept 80 columns wide; slow: `test_retire_emulated.py` (not needed, and by the timeout) with `test_spares_emulated.py` 10 of 10 repeats, `test_slurm_emulated.py` and `test_drills_emulated.py` 9 passed; golden 11; docs 779; imports 3 kept.
  - Found on the way, fixed there: a stage's lost job was never submitted again, and counted as a foreman's size; a job whose `sbatch` was under way at the Run's end was never cancelled; the emulated Slurm gave two jobs one number, and could lose a job's pid.

### P1i · A report only of a whole Run (S) · I-306

The developer's rule, 2026-12-22, at V685's acceptance: pages are drawn from every finished point, whatever `--points` a launch had; the report waits for the whole Run.

- **Acceptance:**
  - The report stage builds when every point of the Run is finished (complete by its record; a merged point by its merge), whichever launches ran them, so a `--points` launch that finishes the Run builds it.
  - Otherwise it is skipped, never failed: `report: skipped, 2 of 8 points are not finished: <names>` (the first few, then `and N more`).
  - `heimdall plot … --sets|--points` narrows the drawing and skips the report as today; a failed page too. A report asked for by its own command is built from what there is, as today.
- **Check:** `$T tests/integration/test_report_draw.py tests/plots/test_plot.py tests/core/cli`, with cases through `late_stage`: some points unfinished; the last ones finished by a `--points` launch.
- **Files:** `framework/core/cli/stage.py`, `framework/core/cli/late.py`, `docs/live/overhaul-decisions-64.md` (V685's line), tests.
- **Blocked by:** none.
- **Log:**
  - 2026-12-22: done, `2a1f9414`. RED: 2 failed on the old code. `test_report_draw.py` 6 passed (slow ones included); `tests/core/cli`, `test_plot.py` and docs 1272 passed, 1 failed: P1e's, `stage sync` read `work.db` before it refused a Run without Slurm settings. Fixed in `d5496dd8`, its tests pass.

**Phase end:** at P1i's commit, the fast suite once; `lint-imports` with `PYTHONPATH=framework`; golden. The slow suite passed at `49fe9ce1` and runs next at P12's end; P1d's, P1e's, P1g's and P1h's named slow tests run in their steps.
  - 2026-12-22, at `d5496dd8`: 5,750 passed, 2 failed, 175 skipped; golden 11 passed. The two, fixed in `bc0a85b9` and run again alone: `slurm.py` (823 lines) and `paths.py` (810) had passed 800 this round, so what the overseer submits is `submitter.py` and what of a Run's records stays home is `home.py`; `test_the_runs_together_by_their_marks` passed only where an earlier session's page documents lay in `.cache/` (Heimdall 2's has the same fault), and now draws from an empty one. The moved code: focused 118 passed, the emulated Slurm, sync and retire tests 6 passed, 3 contracts kept.

- 2026-12-22: full root fast followed by full root slow started detached at `49fe9ce1`, each alone/light/capped; launcher PID 2969880. Logs `/tmp/heimdall-r66-p1-{fast,slow,gates}.log`, exit files alongside. No repeat cycle planned; preserve failures and record findings. Imports 3 kept/0 broken; golden included in the 15-check entry gate. Code stays at this commit until the phase gates finish.
