# Round 67 · P0 · The last defects, then the merge

On `overhaul`, in the worktree. Each fix: a test that fails first.

### P0a1 · The overseer hands over at its time limit (M) · I-307, G24 a

- **Acceptance:**
  - `[slurm.overseer]` takes a job's own keys as `[slurm.pre]` does, beside `cpus`, and `stop_before` (default `"5m"`, in `run.toml`). `run/overseer.sbatch` gets `--signal=B:USR1@<it>`. A `stop_before` not below `time` is refused at planning.
  - On `SIGUSR1`, or when `SLURM_JOB_END_TIME` is that near, the overseer: gives out no more tasks; takes back what `f00` holds, at no try; publishes `work.db`; submits the same script (`--dependency=singleton` holds it until this job ends); writes the `submitted` line; exits 0. A refused `sbatch` is tried again until the time is out, then said as a Failure.
  - The successor reconciles as a requeued overseer does now; the foremen join it by `live/endpoint`. No task is done twice and no try is spent.
  - Until it starts, `runs`, `run --wait` and the watcher say that the Run waits for its overseer, with the job, and not `lost`. `runs -s` ends it then too.
  - A stop, a pause and a finished Run hand over nothing.
- **Check:** `$T tests/core/execution/test_successor.py`; a drill `successor` on the emulated Slurm (`[slurm] time` short, a Run three times as long): `done`, no task twice, two overseers or more.
- **Files:** `core/execution/{overseer,slurm,submitter,initiator}.py`, `core/cli/staff.py`, `core/watcher/{runs,view}.py`, `schemas/run.toml`, `tests/drills/drills.py`, `docs/live/overhaul-slurm.md`.
- **Seam:** the real overseer over `tests/fake_slurm.py`, which ends a job at `--time` already.
- **Blocked by:** none.
- **Log:** 2026-12-22, `246a0d48`, then the review's fixes `18059494`. `test_successor.py`, each test seen failing first. Drill `successor` on the emulation: passed in 129 s, nine overseers in one attempt, no task twice, no try spent. Its first run never ended: a foreman that left while there was no overseer had its shard `cancelled` for good, since its `Requeue` was lost and its worker's `Cancelled` was not; fixed, with a test. Not run on a cluster: P2a's.

### P0a2 · What a leaving foreman still holds (S) · I-308, I-310

- **Acceptance:**
  - A foreman that leaves says so first; the overseer then gives it nothing. A task handed back goes to another foreman or waits, one requeue spent, not two.
  - A worker's `Bye` with a task in its slot requeues it. A foreman's `Bye` requeues every task its workers still hold.
  - A slot that is committing is let finish.
- **Check:** `$T tests/core/execution/test_foreman.py tests/core/execution/test_overseer.py`, among them: an idle worker stopped (`SIGSTOP`) while its foreman leaves, by `SIGTERM` and by walltime; no task left `leased`.
- **Files:** `core/execution/{foreman,overseer,wire}.py`.
- **Seam:** the real `Overseer` and `Foreman` in one process, as the review's probe.
- **Blocked by:** none; P0a1's hand-back of `f00` uses it, so it goes first.
- **Log:** 2026-12-22, `b001b8ff`: `Leaving` said first, a committing slot let finish, a `Bye` requeues what is held. The two checks named pass.

### P0a3 · `squeue`'s answer, and two words (S) · I-309

- **Acceptance:**
  - `slurm.apart`: no `squeue`, one that hangs or one that fails means no exclusion, with a Warning. An exclusion of every node of the partition is dropped, said too. The user's `-x`, `--exclude` in `[slurm] sbatch` is merged with ours.
  - `docs/live/overhaul-slurm.md` § Images no longer says that a launch from an image was not tried on a cluster; `core/execution/slurm.py`'s docstring no longer speaks of round 63.
- **Check:** `$T tests/core/execution/test_slurm.py`.
- **Files:** `core/execution/slurm.py`, `core/execution/initiator.py`, the live doc.
- **Blocked by:** none.
- **Log:** 2026-12-22, `cfb40829`, then `18059494`: the exclusion counts only nodes that are up. `test_slurm.py` passes.

### P0b · The round's gate before the merge (S)

- **Acceptance:** the fast suite in parts, the slow suite, golden, `lint-imports`; every drill on the emulation, `successor` with them; then P0a's diff read by a session that did not write it. A defect goes back to P0a.
- **Check:** the counts and the verdict, here.
- **Blocked by:** P0a1–P0a3.
- **Log:** 2026-12-22, at `18059494`, light, in parts.
  - Fast: 4518 passed, 3 skipped, 2 failed: `test_costs`, which measures microseconds, beside other parts; alone on the same code it passes. `tests/plots` and `tests/painter` (1441 passed, 3 skipped) ran at `cfb40829`, before the review's fixes, which touch nothing there; not repeated. `lint-imports` is in it (`test_isolation`).
  - Slow: 173 passed, every emulated drill among them, `successor` too. The emulated Slurm ones ran with nothing beside them.
  - Golden: 11 passed.
  - Review of `b4617217..cfb40829`, by a subagent with a fresh context: **not to be merged until its findings 1 to 4 are fixed.** One critical (a successor job Slurm took without its answer reaching us could start a stopped Run again), four important (the fleet shrank under `spread`; `run --wait` said `lost` of a Run that ended `done`; `spread` could leave only nodes that are down; a successor that died was waited for for ever), six minor. All fixed in `18059494`, each code fix but the minor `runs -ss` one with a test seen failing first, but one minor, I-316. The fixes were not read by a second reviewer.
  - `git merge-tree` of `main` and `overhaul`: no conflict.

### ⏸ P0c · The merge (S) · L6 a, on your word

- **Before:** P1a passed; `heimdall runs` lists nothing live on this PC; no other session works in `main`'s checkout; `git merge-tree` finds no conflict. `main` was last merged into `overhaul` in `b4617217`; a recipe added to `main` since goes to `recipes/packages/<name>/recipe.toml` by hand (git leaves it at `packages/<name>.toml`). Your uncommitted deletions and `.plans/research/` stay as they are.
- **Then, in this order:**
  1. `git tag heimdall-2-final` on `main`'s tip.
  2. `git merge --no-ff overhaul`.
  3. The fast suite in parts and golden, on `main`. Not the slow one, when the merge's code is P0b's byte for byte (`git diff overhaul -- . ':!.plans'` empty).
  4. `git push origin main heimdall-2-final`.
  5. What Heimdall 2 left in the checkout that git does not track (`framework/`'s empty folders, `__pycache__`) is listed, then removed by name.
- **You:** open a new terminal; a shell loaded before still has the old paths.
- **The way back:** before the push, `git reset --keep heimdall-2-final`, on your word. After it, `git revert -m 1`; never a forced push. No work dir is touched until P1b.
- **Check:** `heimdall doctor`; `heimdall runs`; the Demo's `jets single` in scratch ends `done`.
- **Blocked by:** P0b, P1a.
- **Log:** 2026-12-22, on the developer's "Merge and push". Tagged (`c099921f`), merged (`875e1574`, no conflict, the code P0b's byte for byte), golden 11 passed. **Not pushed:** the fast suite in four parts gave 5,947 passed and 14 failed. `test_costs`' archive case passes alone (timing beside load). The other 13 compare with Heimdall 2 in `main`'s checkout or on the branch `main`, which the merge replaced (`tests/support.py`'s `LEGACY_REPO`, `test_copies`' `main:<path>`): 7 in `test_readers_a`, 3 in `test_readers_b`, `test_worker`, `test_added_keys`, `test_copies`. That cause is read in the code and the output, not yet proven by a rerun. Proposed to the developer, unanswered: point them at a checkout of `heimdall-2-final`, rerun, push when all pass. Nothing after step 3 is done.
