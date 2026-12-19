# Round 62 · P6 · The overseer and the foreman, direct

Design 01 (the overseer, the foreman, the wire, leases and fences, failure modes but Slurm's), 02 (Recovery, `live/endpoint`, `.state`, asks, `attempts.jsonl`). One machine: the overseer hosts `f00` over `inproc://`. Process workers talk to it over `ipc://` in `<rundir>`.

### P6a · The overseer's core (M)

- **Acceptance:**
  - `framework3/core/execution/overseer.py` is one asyncio process (uvloop where it loads):
    - It owns a node-local working copy of `work.db` (copied from `live/work.db` at start; `PRAGMA quick_check`, a Failure `workdb.corrupt` and the published copy tried next).
    - It batches each loop turn's writes in one transaction and publishes through `workdb.publish` every `publish_every` and at the end.
  - **Assign** by `[runs] order`, `finish_points` (`order.py`, F2): a ready task that fits the cores offered and whose `not_before` has passed, leased with `fence + 1`, `holder` and `lease_until`. No task: `NoWork(retry_after)`. The waiting slots are woken when a task becomes ready or a `not_before` passes, with no polling.
  - **Commit**, in two steps (01 § Leases): the fence and state checked, then `committing`, then `CommitOk`; `Committed` makes it `done`. A shard's acceptance raises `shards_done` and, at the quorum (P0a), readies the merge, spares the queued shards (`shard.spared`) and sends `Cancel` for the running ones (`quorum.py`, new). `Failed` → `tries`. A worker's death or a staff requeue → `requeues` (R4). `Busy` → `ready` with `not_before = now + busy_wait`. A failure past its tries fails the point's dependants with cause `upstream`.
  - **Recovery** (02, its four steps) runs in one transaction at start, and **leases** expire to `suspect`. On a direct run, a suspect task's holder is proven gone when `f00` re-announces without it, or by its worker's pidfd.
  - Every request is idempotent on `(task, fence)`: a repeat is answered from `work.db` as the first time.
  - Its stream: `staff/overseer.<seq>.avro`.
  - Tests over fake workers (real `Worker`-shaped clients on `inproc://`, sending the wire's messages):
    - assignment order;
    - a duplicate `Commit`;
    - a stale fence (`task.duplicate`, `CommitDenied`);
    - a sharded point merges once at its quorum, its spares spared and cancelled;
    - `Busy` costs no try;
    - Recovery's four steps, each from a planted state;
    - an expired lease.
- **Check:** `$T3 tests3/core/execution/test_overseer.py tests3/core/execution/test_order.py`.
- **Files:** `framework3/core/execution/overseer.py`, `order.py`, `quorum.py`, `wire.py`, `framework3/schemas/defaults/runs.toml` (04's `[runs]`, A14), `tests3/core/errand/added_keys.toml`, the tests.
- **Seam:** `inproc://` sockets and a real `work.db`.
- **Blocked by:** P5b.
- **Log:**
  - 2026-12-19, 89ec1482: `overseer.py`, `order.py`, `quorum.py` (new), `workdb.py` (Recovery's and the end's edges, `renew`), `wire.py` (`Requeue`, `Envelope.to`), `runs.toml` (order, lease, publish_every, busy_wait, lost_after). `$T3 tests3/core/execution/test_overseer.py tests3/core/execution/test_order.py`: 17 passed; `tests3/core/execution tests3/core/logging tests3/test_copies.py` 197 passed; lint-imports 3 kept; old-tree diff empty. Decisions off the plan: Notes N10-N13.

### P6b · The foreman and the wire (M)

- **Acceptance:**
  - `framework3/core/execution/foreman.py` follows 01 § The foreman, less Slurm's parts (walltime, `sacct`: round 63):
    - It joins: `Hello` with the tasks it still runs, then `Welcome` with its number, the id widths and the keep and abandon lists.
    - It spawns `slots` workers: the cores ÷ the smallest task's cores, the machine's usable cores for `f00` on a direct run. This replaces `parallelism = "auto"` (F7).
    - Workers are processes by `forkserver` (`[runs] workers = "process"`) or coroutines (`"inline"`), each with its padded id `w_<NN>_<MMM>`.
    - It brokers `Want`/`Assign` by ROUTER address with no prefetch, and relays `Cancel`.
    - It folds beats into its `ForemanState`, beating the overseer by 04 § Beats (`beat_min`, `beat_max`, a trailing beat).
    - It respawns a dead worker in its slot (its log `w_<NN>_<MMM>.2.avro`; at most `respawn`, then the slot is closed with a Failure). The dead worker's task is requeued with cause `worker`.
  - **Losing the overseer:** the foreman keeps running tasks and holds their outcomes. It re-reads `live/endpoint` every `beat_max`, and on a new `seq` it re-`Hello`s. After `orphan_after` it fails `foreman.orphaned`.
  - `wire.py` holds every message of 01 § The wire with its envelope (`run`, `from`, `seq`, `sent_ms`), as tagged msgspec structs. Every socket has `LINGER` 1000. Beats are PUSH with `SNDHWM` 100.
  - Tests:
    - ids padded to the widths a test sets (3 and 4 digits);
    - process and inline workers run the same fixture point to the same products;
    - a worker `kill -9`ed mid-task is respawned and its task requeued, costing no try;
    - an overseer process killed mid-run, then started again, gets the foreman's `Hello` with its running task, keeps it, and receives its held outcome;
    - beats throttled: 1,000 changes in a second give at most three beats, the last carrying the newest state.
- **Check:** `$T3 tests3/core/execution/test_foreman.py tests3/core/execution/test_wire.py`.
- **Files:** `framework3/core/execution/foreman.py`, `wire.py`, the tests, `added_keys.toml` (`[runs] workers`, `respawn`, `beat_min`, `beat_max`, `orphan_after`).
- **Seam:** real processes on `ipc://` and `inproc://`.
- **Blocked by:** P6a, P8b.
- **Log:**
  - 2026-12-19, c51c52d5: `foreman.py` (new), `overseer.py` (foreman numbers, only greeted connections answered, `ForemanBeat`, a process entry), `wire.py` (`ForemanBeat`, `socket`), `worker.py` (a log part; `Quit` and `Drain` answer a `Want` in hand), `runs.toml` (workers, respawn, orphan_after, state_every; not `added_keys`, by N6). `$T3 tests3/core/execution/test_foreman.py tests3/core/execution/test_wire.py`: 6 + 28 passed (the fixture point 13 s a kind; the two death tests five times over); `tests3/core/execution tests3/core/logging tests3/test_copies.py tests3/test_isolation.py` 259 passed; lint-imports 3 kept. Off the plan: Notes N15-N17.

### P6c · States, asks, the end (S)

- **Acceptance:**
  - `framework3/core/logging/state.py` holds 02's `OverseerState`, `ForemanState` and their rows as msgspec structs (`array_like=False`). Each `.state` is written to a `<pid>.tmp`, `fsync`ed and renamed every `state_every`, only when its `seq` moved. Its numbers come from P8, each with its method.
  - **Asks** (02): `live/asks/<ms>-<verb>.ask` are applied within `state_every`: stop, pause, resume, cancel a task, the foremen cap (direct: refused, naming round 63). An ask owned by another uid is moved to `asks/refused/` with a Warning. Each ask is recorded in `OverseerState.asks`. A small writer `core/execution/asks.py` makes them, `O_CREAT|O_EXCL` then renamed.
  - **The end** (01): every task `done`, `failed`, `spared` or `cancelled`, or a stop. The overseer then drains the foremen, writes the verdict into `work.db` and the `end` line into `attempts.jsonl`, and publishes. Then it removes `live/endpoint`, moves the `.state` files into `logs/<attempt>/state/`, and releases the lock. Under ARCHIVE it enqueues each point's `pack` before the end, and they weigh 0 (04).
  - Tests:
    - a `.state` read back equals what was written;
    - an unchanged `seq` writes nothing;
    - stop, then a second launch, reruns nothing complete (the graph enqueues none of them, Recovery finds none);
    - a refused ask;
    - after the end, `live/` holds only `work.db`.
- **Check:** `$T3 tests3/core/execution/test_asks.py tests3/core/logging/test_state.py`.
- **Files:** `framework3/core/logging/state.py`, `framework3/core/execution/overseer.py`, `asks.py`, the tests, `added_keys.toml` (`[runs] state_every`, `publish_every`, `lease`, `lost_after`, `busy_wait`, `tries`, `requeues`).
- **Seam:** a real overseer process.
- **Blocked by:** P6b.
- **Log:**
  - 2026-12-19, dbc662c8: `core/logging/state.py`, `core/execution/asks.py`, `core/execution/measures.py` (new); `overseer.py` (asks, `.state`, ARCHIVE packs, the end), `foreman.py` (its `.state`), `initiator.py` (`meta.stage_weights`), `logs.toml` (`ask.applied`, `ask.refused`). `$T3 tests3/core/execution/test_asks.py tests3/core/logging/test_state.py`: 4 + 2 passed; tests3 832 passed (202 s); lint-imports 3 kept; the old tree unchanged. The real overseer process is P6b's restart test, which now ends the run and checks `live/` holds `work.db` alone. Off the plan: Notes N18-N22.

### P6e · The initiator's steps 7 and 8, and the entry (S)

- **Acceptance:**
  - Step 7, direct: `setsid` a `heimdall staff overseer <AER> --attempt N` with stdin from `/dev/null`, its stdout and stderr to `logs/<attempt>/staff/overseer.std`, and append `{"kind":"submitted","overseer":{"pid":…}}` to `attempts.jsonl`.
  - Step 8: print the Run, the attempt and how to follow it. With `--wait`, print `overseer.state`'s phase, counts, progress and ETA (each with its method) as plain lines, one a change, until the end (A13). Exit 0 on `done`, 1 otherwise.
  - The next launch writes `{"kind":"end","verdict":"lost","by":"initiator"}` first for a launch that has a `begin` and no `end` (02).
  - `framework3/core/cli/__main__.py` has `run` (steps 1–8), `staff overseer|foreman` and `stage`. `env/heimdall3` runs it with `PYTHONPATH=framework3` on `$PY3` (A13). `run` takes `-D`, `--points`, `--stages` (Q3: the default `pre,points,combine,post`), `--rerun`, `--intensity`, `--packaging` and `--wait`.
  - Tests:
    - a launch on the fixture work runs to `done` with `--wait`;
    - a launch whose overseer is killed before it writes its endpoint leaves an `attempts.jsonl` that the next launch closes as `lost`.
- **Check:** `$T3 tests3/core/execution/test_initiator.py tests3/core/cli/test_entry.py`.
- **Files:** `framework3/core/execution/initiator.py`, `framework3/core/cli/__main__.py`, `run.py`, `staff.py`, `env/heimdall3`, the tests, `docs/live/overhaul.md` (how to run the new staff).
- **Seam:** real processes from the entry.
- **Blocked by:** P6c.
- **Log:**
  - 2026-12-19, e296a0b8 + df2176e2: `core/cli/run.py`, `core/cli/staff.py`, `env/heimdall3` (new); `initiator.py` (`start`, `follow`, `close_lost`, lost launches in `work.db`), `overseer.py` (inproc beside ipc for f00), `foreman.py` (an idle foreman offers itself whole), `__main__.py`. `$T3 tests3/core/execution/test_initiator.py tests3/core/cli/test_entry.py`: passed (the fixture work to `done` with `--wait` in 14 s; a launch dead before its endpoint closed `lost`; round 64's stages refused); `tests3/core/execution tests3/core/cli tests3/core/logging` + isolation and copies 269 passed; lint-imports 3 kept. Off the plan: Notes N23-N25; I2 closed; I4 opened.

### P6d · The Demo, direct, end to end (M)

- **Acceptance:**
  - `Demo/seed_sweep default` (sharded: five shards a point) and `Demo/jets` run through `env/heimdall3 run … -D errand.events=2000 --wait`. Each point's identity and seed equal `main`'s, and its products equal `main`'s run of the same (P5b's comparison).
  - `kill -9` of the overseer mid-run, then the same `run` again: nothing complete runs twice (each `.complete`'s mtime kept) and every point ends complete.
  - Under `--packaging archive` each point's logs are one Parquet, no `.avro` is left, and `core.logging.read` reads them back.
  - Every staff process is gone at the end (`pgrep` of the Run's `<rundir>` finds none). The scratch holds no stray `<rundir>`.
- **Check:** `$T3 -m slow tests3/integration/test_direct_demo.py`.
- **Files:** `tests3/integration/test_direct_demo.py`, `tests3/conftest.py` (the `slow` mark if absent).
- **Seam:** the whole staff, real tools, the fixture work.
- **Blocked by:** P6e, P8b.
- **Log:**
  - 2026-12-19, ac42d79f: `tests3/integration/test_direct_demo.py` (new, slow), `tests3/conftest.py` (a slow test needs `-m`); fixes it found: `initiator.release` (a new launch frees the last one's holds), `worker.py` (an internal stage's logs under `stages/`; a process worker quits when its foreman is gone; only `CommitOk` commits), `foreman.py` (Bye before reaping; ipc names per attempt), `logs.toml` (`worker.orphaned`). `$T3 -m slow tests3/integration/test_direct_demo.py`: 4 passed in 261 s, nothing left running; seed_sweep is cut to its first PDF at 2,000 events a point (the developer: tests short, 5k–10k events at most). Phase end: tests3 838 passed, 4 skipped (the slow ones) in 217 s; lint-imports 3 kept; the old tree unchanged. Off the plan: Notes N26–N32.

**Phase end:** `$T3 tests3` whole (with `-m slow` once, alone); `lint-imports`; `git diff --stat 8ad17371 -- framework tests recipes` empty.
