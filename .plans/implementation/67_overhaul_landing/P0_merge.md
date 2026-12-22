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
- **Log:**

### P0a2 · What a leaving foreman still holds (S) · I-308, I-310

- **Acceptance:**
  - A foreman that leaves says so first; the overseer then gives it nothing. A task handed back goes to another foreman or waits, one requeue spent, not two.
  - A worker's `Bye` with a task in its slot requeues it. A foreman's `Bye` requeues every task its workers still hold.
  - A slot that is committing is let finish.
- **Check:** `$T tests/core/execution/test_foreman.py tests/core/execution/test_overseer.py`, among them: an idle worker stopped (`SIGSTOP`) while its foreman leaves, by `SIGTERM` and by walltime; no task left `leased`.
- **Files:** `core/execution/{foreman,overseer,wire}.py`.
- **Seam:** the real `Overseer` and `Foreman` in one process, as the review's probe.
- **Blocked by:** none; P0a1's hand-back of `f00` uses it, so it goes first.
- **Log:**

### P0a3 · `squeue`'s answer, and two words (S) · I-309

- **Acceptance:**
  - `slurm.apart`: no `squeue`, one that hangs or one that fails means no exclusion, with a Warning. An exclusion of every node of the partition is dropped, said too. The user's `-x`, `--exclude` in `[slurm] sbatch` is merged with ours.
  - `docs/live/overhaul-slurm.md` § Images no longer says that a launch from an image was not tried on a cluster; `core/execution/slurm.py`'s docstring no longer speaks of round 63.
- **Check:** `$T tests/core/execution/test_slurm.py`.
- **Files:** `core/execution/slurm.py`, `core/execution/initiator.py`, the live doc.
- **Blocked by:** none.
- **Log:**

### P0b · The round's gate before the merge (S)

- **Acceptance:** the fast suite in parts, the slow suite, golden, `lint-imports`; every drill on the emulation, `successor` with them; then P0a's diff read by a session that did not write it. A defect goes back to P0a.
- **Check:** the counts and the verdict, here.
- **Blocked by:** P0a1–P0a3.
- **Log:**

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
- **Log:**
