# Round 66 · P0 · Defects and loose ends

Names are 00 § How a step is done's.

### P0a · Round 65's review defects

The review ran on 2026-12-22, after the pickup, so these two steps are **the next to build**, before P1d. Its record is in [Notes](../../Notes.md).

#### P0a1 · A foreman never misses a message (S) · I-299

- **The defect.** `core/execution/foreman.py` waits for messages in coroutines (`_from_up` on `self.up`, `:432`; `_from_workers` on `self.desk`) and sends at once on a second handle of the same sockets (`_up_now` `:373, :401, :491`; `_desk_now` `:505`). ZeroMQ signals a new message once, on the socket's file descriptor. A send on the second handle reads that signal, so a message that landed just before it is never seen by the waiting coroutine, and later ones raise no new signal: the foreman and its workers wait until `orphan_after`, 30 minutes.
- **The proof.** The real `Foreman`'s own methods on bare peers: a message that lands while the loop runs another callback, then `_send_up` or `_down`: never received, on either socket; with one turn of the loop between, received. The bare pattern: five later messages do not wake it either, on asyncio and on uvloop. Round 65's one launch that hung (`46764b7a`, `test_a_shard_is_linked_to_its_library_entry_and_kept_by_prune`) fits: seven tasks ended within a millisecond, a merge was leased to a worker and never started, the foreman was orphaned after 1801.5 s, its overseer alive.
- **Acceptance:**
  - After every send on a second handle, the waiting socket's events are read (`self.up.get(zmq.EVENTS)`, `self.desk.get(zmq.EVENTS)`: pyzmq's own call, which schedules what is left), in one helper each send goes through; the probe's bare pattern receives all six messages with it.
  - A test for each socket, failing first: the message lands (a blocking 20 ms in the loop), then the send, then it is received within a second. No timing luck: it fails every time on today's code.
  - Every other `zmq.Socket.shadow` in `framework/` read for the same pattern and its answer logged (the overseer's `serve` polls with a timeout and drains, so it only delays).
- **Check:** `$T tests/core/execution/test_foreman.py tests/core/execution/test_overseer.py tests/core/execution/test_shards_run.py`; the pooled-shard case 20 times.
- **Files:** `framework/core/execution/foreman.py`, `tests/core/execution/test_foreman.py`.
- **Blocked by:** none.
- **Log:**
  - 2026-12-22: done, `651c9c0c`. The two new tests (the real reading loops on bare peers, a 20 ms block, then the send) failed 3 times of 3 on the old code (`[] == ['Cancel']`, `['Pause'] == ['Pause', 'Cancelled']`), and pass. `_rearm` after every send on `_up_now` and `_desk_now`. The other shadows: `_beats_now` is a PUSH, which nothing reads; the overseer's `_desk` and `_beats` are used inside a turn alone, and its next `poll` reads the events first. Named check: foreman 8, overseer with isolation and shadow root 29, shards 7 passed; the pooled-shard case 20 of 20; golden 11 passed.

#### P0a2 · What the switch left stale (S) · I-301

- **Acceptance:** no text a user reads names a path the switch removed: `overlay --style`'s help (`core/cli/parse.py:186`), `explain`'s source lines (`utilities/knowledge/explain.py:74, :203`), `plots/look.py:142`'s hint, `schemas/run.toml:584, :1669`, `heimdall utils tools`' description (`framework/tools/`); the same in docstrings and in the TOML files' heads; `paths.py`'s two "until the switch" lines; `schema.refuse_retired`'s hint names a page that says how (P12a's), not `docs/rules/work.md`, which does not. The empty file `=` at the root (tracked since `472ff85a`) removed. A test: every `framework/…` path in the CLI's help, the schemas' docs and the messages exists.
- **Check:** `$T tests/test_docs.py tests/core/cli/test_inventory.py` and the new test; the generated pages made again.
- **Files:** those named, `docs/reference/` (generated).
- **Blocked by:** P0a1.

- **Log:**
  - 2026-12-22: done, `8911f076`. 79 files' paths mapped from `COPIED.toml`; `tests/test_framework_paths.py` (RED on the old framework, naming each) reads every `framework/…` path the framework names, `run.schema.json` too. `parallelism`'s hint names the new page `docs/live/overhaul-old-runs.md`, which P12a extends. `run.toml`'s two changed notes are `[[changed]]` in `added_keys.toml`. **Left:** `recipes/engine/` and `env/flags.sh` name old paths in comments; their text may be in the stack's build keys, so changing it could rebuild. Checked: docs, inventory, copies, encoding 832 passed; `core/errand` 629; `core/tools` and `standard` 379; look, figure classes, style bounds 77; documents build 30; golden. `core/primitives` with `test_cluster`: the two `test_cluster` failures P1f owns, 179 passed. Not run to the end: the painter's and the other plots tests, stopped as wider than the change; the phase's fast suite covers them.
  - 2026-12-22: pickup completed at `63a9abc0`. No round-65 review exists; the developer explicitly authorises proceeding with its missing gates recorded as risks. No inherited review defects invented or speculative fixes made. P0b proceeds.

### P0b · A name clash names its cause (S) · I-289

- **Acceptance:**
  - When points would share a directory (C11, `core/errand/sweep.py`'s `points`), the error names, for each swept quantity whose chosen values share a tag: the quantity, the values (index and value) and the tag, e.g. `ss: values 2 (1.0) and 3 (1) both tag as "1"`; then `N points would share M names, e.g. <one name>`. The hint: give that quantity distinct `tags`, one a value.
  - When no single quantity repeats a tag (two quantities' tags joining alike), the error gives the first three names and `… and N more`.
  - No identity, seed, point name or plan moves: the golden green; the reserved-name error unchanged.
- **Check:** `$T tests/core/errand/test_sweep.py tests/golden`.
- **Files:** `framework/core/errand/sweep.py`, its test; the new message in `docs/live/overhaul.md`'s Stable pages need, for `docs/stable/guide/validation.md`'s C11 row at round 67's crystallise (L8 a).
- **Seam:** `sweep.points` on a hand-made errand: a quantity with repeated `tags`; one whose values clean to the same tag (`"a b"`, `"a-b"`); two quantities whose joined tags clash.
- **Blocked by:** P0a.
- **Log:**
  - 2026-12-22: done, `c0a8babc`. New regression `tests/core/errand/test_sweep.py`: RED 4 failed / 1 passed with the old directory-only message; GREEN named check plus golden **16 passed / 3.94s**. Chosen values only, every colliding quantity, implicit tag cleaning, bounded joined-tag names and unchanged reserved-name refusal covered. Counter replaces quadratic duplicate-name counting; names and identities unchanged.

### P0c · The publish's leftover; the overseer's plan timed (S) · I-298, I-294

- **Acceptance:**
  - A launch's leftovers sweep (`initiator`) removes `live/work.db.*.tmp` and its `-journal` with an Info line naming each; a test plants them. **As built:** the overseer does it, under its lock, since round 65's `62909ea7` (A32 corrected).
  - `Overseer.write_manifest`'s `planned_run` timed on a copy of a real study's work dir's largest configuration (planning only, nothing run; the copy in scratch); if it takes more than one beat (`[runs]`' beat), it moves to a thread as the worker's does, with a test that beats are heard while it plans. The time goes in the log either way.
- **Check:** `$T tests/core/execution/test_initiator.py tests/core/execution/test_overseer.py`.
- **Files:** `framework/core/execution/initiator.py`, `overseer.py`, their tests.
- **Seam:** the initiator's sweep; the overseer's turn.
- **Blocked by:** P0b.
- **Log:**
  - 2026-12-22: cleanup Info regression RED **1 failed** (no events); GREEN named initiator/overseer check **36 passed / 8.46s**. Cleanup stays behind the existing overseer lock; each removed database publish/journal is named at Info. Timing attempted on an isolated `cp -a` copy of the largest registered Run (2,592 manifest points): planner refuses the snapshot's retired `[errand].parallelism` before planning, after **0.2194s**. No real input changed. I-294 timing blocked until P12a normalises old snapshots; no speculative thread change. **The timing is P12a's now** (its acceptance's last line). P1's flag and chain work is independent of that timing.
