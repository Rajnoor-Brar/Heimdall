# Review E: verdict (rounds 01, 02 and 12)

Stage 4, by a session that implemented none of these rounds. Reviewed at `eb8ce45`, 2026-11-29. Brief: [E_runs.md](E_runs.md).

**Verdict: not sound.** One defect is proven at high grade, one at medium and four at low. The worst: a job that `runs --cancel` reported as cancelled ran anyway, because a later ask overwrote the cancel before its worker read it. Round 12's V434 was already broken by review A (D1, D4), and this review adds nothing to that.

## The commit map

| Round | Commits |
|---|---|
| 01 queue and jobs | `e3a8ee6` P1.1 · `9f3c85d` P1.2 · `853aa81` P1.3 · `69ec63f` P2.1 · `233000c`, `ffed9ff` P2.2 · `036db70` P3.1 · `f626f7e` P3.2 · `7e92fed` P3.3 · `55e3249` P4.1 · `df99cc4` P4.2 · `d094eea` P4.3 · `a8d5ad7` P5.1 · `ed77bf9` P5.2 · `cb7ef52` P5.3 (P5.4: nothing to rewrite) |
| 02 live view | `9d04e42` P1 · `c347348`, `0a546e3` P2.1 · `3f36b6b` P2.2 · `4114343` P3.1 · `85393f5` P4.1 · `51fbd5a` P4.2 · `6f33643` P5.1 · `8c1e095` P5.2 · `ee5a4cf`, `99171e5` P5.3 · `d93a9ce`, `326699a` P6.1 · `4df3951`, `03d3428` P6.2 · `f59f8ab` P7.1 · `47ce1b0`, `e067504` P7.2 · `7e1bec7` P7.3 · `c11cf9d` P5's miss |
| 12 resolve | `3158ebb` V434 · `5e983e4` F5 · `43b274c` H3 · `c460a83` H4 · `bc7d158` V435 · `cfacf59` V436 · `5397850` · `e7e464a` V437 · `31d3df1` V438 · `4b01b72` C3 · `a59c2a4` C2 · `04c534e` C4 · `df144d6` C4's fix · `4a03339` V439 · `8ad14ec` I-134 · `51685e8` the gate's xfail · `7f80c37` (V440), `14e1f2c`, `55f0528` docs and CI · `6154895` tests · `8b62d85`, `62652fd`, `05286f0` the developer's watch asks · `0a117ea`, `10f8c39`, `876295e` plans |
| I-79, the same session | `2ff06e9` measured · `31b96d3` the gate made statistical · `157db87` closed |

How each was read:
- in full: `jobqueue.py`, `runs.py`'s queue and write paths (`:268-280`, `:356-460`, `:585-625`), `session_queue.queue_run` and `queue_sweep`, `events.py`'s hub (`_keep`, `backlog`), `watch.py`'s `LiveView`, the diffs of `cfacf59`, `4a03339` and `df144d6`, and `tests/integration/test_gates_p1.py`;
- by behaviour at `HEAD`: rounds 01 and 02's other commits, through the probes below. Their diffs were not read line by line.

## The suites

No code has moved since review A (`git diff --stat 8e43556 HEAD -- framework tests` is empty), so A's counts stand: fast 2908 passed, 11 skipped; integration 206 passed, 182 deselected; slow 182 passed.

This review ran only its probes, under `taskset -c 0-5 nice -n 10`, with the stack loaded:
- a probe file kept in the session's scratchpad, never in the tree. It uses `tests/integration/test_detached_runs.py`'s own fixtures (`where`, `named`, `heimdall`), so it ran real detached workers against a scratch registry under `forge/scratch/pytest/`. It held 6 probes. Five passed as probes, and one failed on purpose: that failure is D1's proof.
- plain Python scripts for the layout, the snapshot and the gate, which call the real classes.

**What else ran:** no other pytest (`ps`). Load was 2–3 on 24 cores. `/` had 68 GB free.

## Proven defects

### D1 · high · An ask written over a waiter's pending ask: a cancelled job runs
- **Where:** `runs.ask_queue` (`framework/runner/runs.py`, the `<id>.queue.json` writer) replaces whatever ask the file holds. Three paths write to a waiter without checking for a pending ask:
  - `queue_run` with `--priority` (`session_queue.py:135`);
  - `queue_sweep` with `--priority` (`session_queue.py:234`);
  - `stop --hold` (`cli_runs.py:59`, `ask_hold`).

  Only `jobqueue.prioritise` refuses while an ask is pending (`jobqueue.py:76-79`). The waiter reads its file once every `QUEUE_POLL` (5 s).
- **Proof:** with real workers:
  1. `head` (25 s, detached), then `x --queued-to head`, and 6 s waited;
  2. `heimdall runs --cancel id:<x>` exited 0 and printed `cancelling: [2] … leaves its queue unrun`. `x.queue.json` then held `{"ask": "cancel"}`;
  3. within the poll, `heimdall run y.toml --queued-to head --priority` printed `first in [1] …'s queue (before <x>)`.

  The result: `x`'s log reads `now behind <y>`, then `<y> ended done: its turn`, then `1 done`. Its entry: `verdict done`. The user was told the job would not run, and it ran.
- `stop --hold` loses a pending cancel or dispatch in the same way. That was read from the code and not run.
- **Overlaps:** none. Round 01's note on P2.2 guards `prioritise` alone.

### D2 · medium · Below about 72 columns, the live view's frame is taller than the terminal, and the keys are cropped off
- **Where:** `LiveView.render` (`watch.py:399-431`) counts each tool row as one line. But each row is a `Table.grid` (`_blocks`, `watch.py:433-453`), and rich wraps a grid that does not fit. Its cells are the lead, the phase, a 24-column bar, the count and the rate. A wrapped row takes 2–4 lines, `vertical_overflow="crop"` cuts the bottom, and the keys row goes first.
- **Proof:** `LiveView.render` printed into a console of 24 rows, built as `tests/runner/test_live.py::rendered` builds it:
  - 8 points, 2 tools, with a rate: **35 rows** at widths 56–68, and 23 rows from 72 up;
  - with no rate: 35 rows at 56–60, and 23 rows from 64 up;
  - at 40 columns, 3 points: 10 rows with 0 tools, 23 rows with 1 tool, 35 with 2 and 59 with 4. The keys row is never last.

  Every row stays within the width, as claimed. The fault is the height. At 40 columns the summary line wraps too (`… · 2 ⏎ ev/min`), and a tool's `·` and its ETA (`277750:…`) each fall on lines of their own.
- The round's tests render only at width 100 (`rendered`'s default). The long name and an ETA in hours lay out correctly at 60 and 100.
- **Overlaps:** none.

### D3 · low · The queue's lock is one file of the first user's, which a second user cannot open
- **Where:** `runs.queue_lock` (`runs.py:590`) opens `<runs>/.queue.lock` with `"a"`. Whoever makes it first owns it, 0644 under the usual umask. On a Himinbjorg that two users share, the second user's `--queued-to` and `--priority` raise an uncaught `PermissionError`.
- **Proof:** in a scratch `HEIMDALL_RUNS` holding a lock file that is not writable (0444), `runs.queue_lock()` raised `PermissionError: [Errno 13] Permission denied: …/.queue.lock`. `new_id`'s docstring says the ids are "unique on a shared Himinbjorg", so sharing is meant to be possible.
- Each user's entries are already filtered as `mine` (`runs.entries`), so one user's queue can never hold another's job. A lock shared by all users is never needed.
- **Overlaps:** none.

### D4 · low · A kill -9 mid-write leaves a temporary file that nothing prunes
- **Where:** `runs._write` (`runs.py:268`) writes `<id>.json.<pid>.<tid>.tmp` and renames it. A process killed between the two leaves the `.tmp` file. `prune` (`runs.py:418-440`) globs only `*.json`, `*.log`, `*.control.json` and `*.queue.json`, so the `.tmp` file stays forever. The rename itself is atomic, so no entry is ever torn.
- **Proof:** by the code: the glob patterns do not match the `.tmp` name, and no other line in `framework/` removes such files.
- **Overlaps:** none.

### D5 · low · `values()` reads histograms and profiles that the gate never meets
- **Where:** `test_gates_p1.values` (`tests/integration/test_gates_p1.py:63-72`).
- **Proof:** the legacy references hold 1 `BinnedEstimate<s>`, 2 `Estimate0D` and 17 `Estimate1D`, and **no `Histo` or `Profile`**. So the branches that read `errW` and `stdErr` are never reached, and the brief's "a histogram that has no errors" is not a case this gate can meet.
- Of 503 bins, 184 (MSTW) and 171 (NNLO) have no error. They are skipped only when both sides have none. 319 bins are compared, which passes the `> 300` guard. Only `/TMP/_BEAMPZ` holds values with no error (−27.5 and 920, the beams), and it is never compared.
- **Overlaps:** I-79 (closed).

### D6 · low · The same writer twice, and three asks that differ in one word
- `runs._write` (`runs.py:268-280`) has `record.write_atomic`'s body (`record.py:509-515`): the same temporary name, then the same rename. It differs only in returning False on an `OSError`.
- `jobqueue.ask_dispatch`, `ask_cancel` and `ask_hold` (`jobqueue.py:14-29`) differ only in the word they write, and each has one caller.

## The riskiest claims

1. **The queue under contention.**
   - Held: four `--queued-to head` asks started at once gave four distinct `queued_to` (a chain, no fork).
   - Held: stopping `head` mid-queue started `a`.
   - Held: `stop a --hold` left `b` `held: True`, unfinished, 12 s after `a` had ended.
   - Broken: a pending ask is overwritten (D1).
2. **A late watcher's snapshot.** Held. One stream fed to the real hub (`_keep`, then `backlog()`) and to an early `State` gave equal summaries and running points: tools, counts, rates, phases, warnings, and a step's rate. The stream held a skipped point, a failed one, three running ones with warnings and a counted step.
3. **The layout.** Rows never pass the width, but frames pass the height below about 72 columns (D2).
4. **Round 12.**
   - **V434:** broken, by review A's D1 (`cluster --plan`) and D4 (`report --init --plan`). This review checked `run --queued-to … --plan` and `… --priority --plan`: both are refused (exit 2), and nothing is added to the registry or `records/`.
   - **V436:** `run_points` gives `wait=True` to points sharing a library key (`execute.py:181-183`), and the one that gets the lock second is linked and skipped as "from the library". Its test fakes `_run_point`, and with it the library's real entry: that a twin's results really link to the entry stays unproven. Unclaimed: `wait=True` also makes such a point wait for another session that holds its lock, where before it was skipped.
   - **V439:** `value_order` sorts by value when every value is a number, else by the value's place. Its test checks the derived-axis case on `GRID` for a list of pages, and checks that a single pages filter keeps point order. This was read against the test, not probed further.
   - **C4:** `make counts` prints `$(words $(PROGRAMS)) $(words $(RIVET_SRCS))` (`work.mk`). `_build_line` falls back to the plain line unless it gets exactly two whole numbers (`cli.py`, `df144d6`). Read, not run: a build is not started without asking.
5. **The legacy gate.**
   - A 5 % shift is caught. Each reference was scaled by 1.05, with noise of each bin's own error added, then scored with the gate's own `values` and `pulls`:
     - MSTW: χ²/ndf 1.264, max pull 6.08 (past 4), mean −0.498;
     - NNLO: 1.241, 6.63, −0.474.

     The max pull catches it in both. σ alone is 6.1 and 5.9 combined errors off, past the 3 allowed. With no shift, both pass (χ² 0.47, max 2.05).
   - Two thresholds sit right at the edge for this shift: the mean pull (−0.498 against < 0.5) and χ²/ndf (1.26 against 1.3). A 5 % shift that is not uniform, such as a change in one region's shape, was not tried.
   - The histogram branch is D5.

## The sweeps

- **Dead:**
  - `values()`'s histogram and profile branches are never reached (D5);
  - `jobqueue.followers_of`, `ask_hold`, `ask_dispatch` and `ask_cancel` each have one caller (D6).
  - Nothing else found.
- **Duplicated:**
  - `_write` and `write_atomic` (D6);
  - `--hold` and `--no-wait` are on both `stop` and `runs`, which is by design (`stop` is `runs -s`'s alias; round 01's G7).
- **Design:**
  - D1: the ask file has one slot, and three writers do not check it;
  - D3: the shared lock;
  - `runs._write` bypasses `write_atomic` (D6).
  - Nothing reads a key and then ignores it here.
- **kill -9 on each write path:**
  - entries and asks are renamed whole, so nothing is torn;
  - a killed holder releases the `flock` with the kernel;
  - a waiter killed while queued reads as `lost`, which gives its turn (`runs.py:62`, `GIVES_TURN`), so the jobs behind it start;
  - the `.tmp` files are left behind (D4).
- **Two users:** D3.
- **Clocks:**
  - `--week` and `--month` cut by epoch seconds (`house_status.py:404`);
  - an ETA is a duration;
  - the run id is local time (`runs.new_id`). Two users in different time zones, or the hour a DST change repeats, can give ids out of the order of their starts. Nothing found that sorts by the id rather than by `started`.
- **Scale:**
  - a snapshot of 10⁴ ended points reduces in 3 ms, and the plain view prints it in 14 ms (2005 lines of grid);
  - a live frame of 2000 running points renders in 0.13 s.
  - A queued job is a waiting Python worker: 45 MB RSS measured, so 50 queued configurations hold about 2.2 GB in all. That is no defect, but it costs something on the lab PC.
- **Free disk:** nothing in `framework/runner/` checks free space before a run (`grep statvfs\|disk_usage` finds nothing). Notes already record a disk that filled up. That is a gap, not a broken claim, so no grade is given.

## What stays unproven

- `stop --hold` overwriting a pending cancel (D1's third path): read from the code, not run.
- V436 with a real library entry; its test fakes `_run_point`.
- C4 on a real `make`: no build is started without asking.
- A late watcher on a live socket, across a sweep's several runs (`_keep` resets only for a run alone).
- Two real users, and a DST change.
- The live view in a real terminal, as opposed to a rich `Console` of a set size.
