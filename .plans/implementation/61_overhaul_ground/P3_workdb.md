# Round 61 · P3 · `work.db` and the initiator

Design 02's database with its one writer, its publishing, and the initiator up to the point where an overseer would start (00_Plan F4).

### P3a · The schema and its one writer (M)

- **Acceptance:**
  - `framework3/core/execution/schema.sql` holds design 02's DDL exactly. That includes `kind`, `priority`, `not_before`, `requeues`, `max_requeues`, the `busy` verdict, `launches.packaging` and the staff table's `(launch, staff)` key. `framework3/core/execution/workdb.py` opens it through apsw with 02's pragmas. `workdb.transition(task, to, fence, …)` is the only code that writes `tasks.state`.
  - Each `CHECK` refuses its bad row, one test a `CHECK`. A newer `user_version` is refused. A wrong `application_id` is refused.
  - A hypothesis stateful test drives random sequences of 02's transitions and holds every invariant:
    - no state outside the machine;
    - fences only rise;
    - `shards_done` equals the done shards;
    - `tries` moves only on the task's own failures, and `requeues` only on the staff's;
    - `busy` moves neither;
    - `not_before` is set only on `ready`.
- **Check:** `$T3 tests3/core/execution/test_workdb.py tests3/core/execution/test_workdb_machine.py`.
- **Files:** `framework3/core/execution/schema.sql`, `workdb.py`, `tests3/core/execution/`.
- **Seam:** the database itself (a real file in the test's scratch).
- **Blocked by:** P0d.
- **Log:** done 2026-12-19, 9d3beb13: the `launch` cause (Notes).

### P3b · Publishing (S)

- **Acceptance:**
  - `workdb.publish(conn, live_dir)` is design 02 § Publishing. It runs `VACUUM INTO` a `<pid>.tmp`, then `fsync`, rename and `fsync` of the folder. It runs only when the connection's `total_changes()` moved since the last publish, and returns its cost in ms.
  - A reader process opens `live/work.db` with `immutable=1` in a loop while the writer publishes 100 times with writes between. It never meets an error, a missing file or a partial database (`PRAGMA quick_check` is ok each time).
  - A publish with nothing written does nothing (the file's inode is unchanged).
- **Check:** `$T3 tests3/core/execution/test_publish.py`.
- **Files:** `framework3/core/execution/workdb.py`, `tests3/core/execution/test_publish.py`.
- **Seam:** two real processes on one scratch folder.
- **Blocked by:** P3a.
- **Log:** done 2026-12-19, dea37536: publishing tested where it lives, `workdb.py` (Notes).

### P3c · The initiator, steps 1–6 (M)

- **Acceptance:**
  - `framework3/core/execution/initiator.py` does design 01's initiator steps 1–6 for a request and returns the Run it made:
    - plans through `core.tools`, without the plot checks (F3, Postponed);
    - writes the Run's `configs/` as 02's tree has it (the contents today's `record_snapshot` writes to `config/`), staged in `configs.new/` and renamed in;
    - builds the graph (P2e) into `live/work.db.new`, renamed in, or adds to an existing `work.db` in one transaction;
    - writes `meta.id_widths` (01 § Names, from the configuration's limits);
    - writes `logs/<attempt>/` and the `begin` line of `logs/attempts.jsonl` with 02's keys;
    - on a Slurm request, writes `run/keys/` (a CurveZMQ pair from `zmq.curve_keypair()`, each file `0600`).
  - Its live check refuses while any one of design 01's three signs holds: an `overseer.state` whose `seq` moved within `lost_after` as the initiator watches it; a job named `heimdall-<run uuid8>` in `squeue --name` (faked in the test); or a held `live/overseer.lock`. One test each.
  - A test kills the initiator at each step (a hook between steps). Each time it leaves either no Run or the Run before the launch, never a half-written one. A second launch of the same Run adds its tasks to `work.db` and keeps the history.
- **Check:** `$T3 tests3/core/execution/test_initiator.py`.
- **Files:** `framework3/core/execution/initiator.py`, `tests3/core/execution/test_initiator.py`.
- **Seam:** the fixture work in `forge/scratch/v3/work`, planned for real; Slurm's `squeue` faked by a script on `PATH`.
- **Blocked by:** P2e, P3b.
- **Log:** done 2026-12-19, 29ed64d7: the id widths, the copy-and-rename, the three-way live check (Notes). Phase end: tests3 green, lint-imports kept, old tree untouched.

**Phase end:** `$T3 tests3` whole; `lint-imports`; `git diff --stat <P0a> -- framework tests` empty.
