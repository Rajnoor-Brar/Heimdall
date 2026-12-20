# Round 64 · P7d · The drills on the cluster

Design 07 P7d; L3 a (round 61's gate, answered 2026-12-19): `overhaul` pushed to `origin` as a branch, `main` untouched there; `venv3` made on `hpc` from the same lock (about 70 MB from PyPI); the partition the developer's `[slurm]` names, two nodes, about ten jobs of at most 8 cores and 30 minutes each. Names (`T3` …) are [00_Plan § How a step is done](00_Plan.md#how-a-step-is-done)'s.

Read 2026-12-20 17:00: `ssh hpc` and `ssh hpc-2` both time out from this PC (`connect to host … port 22: Connection timed out`). Q6 decides what the round does then.

### P7d1 · The drills' script (S)

- **Acceptance:**
  - `forge/drills/run.sh <site>` (in the worktree) runs each drill on a Run of the fixture work's `Demo/jets` at 2,000 events a point with `[slurm] sizes = [4]`, `max_jobs = 2`, the site's partition, and writes one line a drill to `forge/drills/report.md`: what was done, what was seen, pass or fail, the Run's AER.
  - The drills (07 P7d): SIGSTOP a foreman past its lease, then SIGCONT: no double commit (`tries` and `.complete` read); `scancel` a foreman: its tasks requeued without a try, a replacement submitted; kill the overseer's job: the requeued overseer reconciles and the Run ends `done`; two final shards of a point at once: one merge; a watcher (`runs -w --plain`) killed and started again: it reads the same Run; a second overseer job of the Run: Slurm holds it (`singleton`).
  - Each drill first runs on the emulated Slurm here (`tests3/fake_slurm.py`) as a slow test, so the script is proven before it touches a cluster.
- **Check:** `$T3 -m slow tests3/integration/test_drills_emulated.py`.
- **Files:** `forge/drills/run.sh`, `forge/drills/drills.py`, `tests3/integration/test_drills_emulated.py`.
- **Seam:** the emulated Slurm, real staff.
- **Blocked by:** P0a, P0b.
- **Log:**

### P7d2 · On `hpc` (S) ⏸ if `hpc` is not reachable

- **Acceptance:**
  - `ssh hpc true` answers; else the step is `blocked` and the round stops here (Q6 a).
  - `git push origin overhaul` (L3 a; `main` is not pushed). On `hpc`: the branch fetched into a worktree of its own (`~/Github/Heimdall-3`, as here), `venv3` made by `env/overhaul.sh` from `recipes/config/overhaul.txt`, as round 61 made it here, `zmq.has("curve")` true, `core/offices/probe.py` run (sbatch `--test-only`, node-to-node TCP on the advertised address). `hpc`'s `~/Github/Heimdall` and its live files are not touched.
  - `forge/drills/run.sh hpc`: each drill passes, its report line in 00's Progress and in the design's Progress.
- **Check:** `forge/drills/report.md` all pass.
- **Files:** `forge/drills/report.md`.
- **Seam:** a real Slurm.
- **Blocked by:** P7d1, Q6.
- **Log:**
