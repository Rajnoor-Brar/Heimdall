# Round 66 · P7 · The drills, last

Round 64's P7d (its drills, `forge/drills/run.sh`, `tests3/integration/test_drills_emulated.py`), L3 a, round 64's Q6 and A31. Names are 00 § How a step is done's.

### P7d0 · Two drills that prove their event (S) · I-295

- **Acceptance:** `shards` fails unless its two shards overlapped in time (their tries' starts and ends, from `work.db`); a drill stops a foreman past `lost_after` (SIGSTOP, then SIGCONT) and sees its late commit denied (`CommitDenied` in the overseer's stream), the task done by another worker. Both on the emulated Slurm.
- **Check:** `$T -m slow tests/integration/test_drills_emulated.py`.
- **Files:** `forge/drills/` (or its place after the switch), the test.
- **Blocked by:** P14b.
- **Log:**
  - 2026-12-22 `36f437f2`: `shards` fails unless its shards' tries overlap in time. New drill `late`: the foreman is stopped, its node cut off (the emulation's `scancel` records the job ended and reaches no process), its task taken and done by another foreman; let go on, its commit is denied (`task.duplicate`). It takes about 3.5 minutes, since Slurm is asked about a job once a minute, and runs emulated only. All seven drills pass.

### P7d2 · On `hpc` (S) · L3 a

- **Acceptance:**
  - `ssh hpc true` answers (else ⏸, the state written).
  - `overhaul` pushed to `origin` as a branch (L3 a; `main` not pushed). On `hpc`, a worktree of its own (`~/Github/Heimdall-3`) from the fetched branch, its `venv3` by `env/overhaul.sh` (about 70 MB, L3 a) over `hpc`'s base Python; nothing of `~/Github/Heimdall` or `~/Himinbjorg/{machine.toml,base,stack,apps}` there written.
  - `forge/drills/run.sh hpc` on the partition `hpc`'s `[slurm]` names, two nodes, about ten jobs of at most 8 cores and 30 minutes, at most 5k events: every drill passes, with one more from P1h: a foreman asking for more than the partition gives is retired, the others finish the work; the report in this log and in 00's Progress. A drill that fails is an Implementation_Issue with its report, and P13 waits on it.
- **Check:** the drills' report.
- **Files:** none in the repo but fixes found (each a test on the emulated Slurm first).
- **Blocked by:** P7d0.
- **Log:**
  - 2026-12-22: read-only preliminary check succeeds: `hpc` answers with unchanged known host key; Slurm **23.11.1**, **3.0 TB** free under the home filesystem. No branch pushed, worktree/venv created, remote files changed or jobs submitted. Actual drills remain after the completed build phases.
  - 2026-12-22 `48efb581`…`2dc97e7b`, `hpc` (Slurm 23.11.1, Linux 4.18): `overhaul` pushed, a worktree at `~/Github/Heimdall-3`, `venv3` 78.89 MB. **All seven drills pass**: `stop_cont`, `requeue`, `shards` (the two overlapped, on two nodes), `watcher`, `singleton` at `32fbfd61`; `oversize` (P1h's), `scancel` and `requeue` again at `2dc97e7b`. `machine.toml`, `recipes.toml`, `workdirs.toml`, the base's manifest and lock, the apps and the checkout there have the hashes they had.
  - It took three rounds and 38 jobs, not about ten: each of at most 6 CPUs and 30 minutes, at most 5k events. The first two found what no emulation had (Implementation_Issues, "What the clusters found").

### P7d3 · On `param` (S) · Q1 a

**Closed 2026-12-22 on the developer's word:** `shards` unproven on `param` does not block the merge.

- **Acceptance:** as P7d2, inside `lab.sif` through the relay (P14a): the worktree and the image venv on `param`'s disk, the shim pointed at the worktree by `HEIMDALL_DEV` for the drills alone (your `~/bin/heimdall` untouched), a short set (a foreman killed, the overseer killed, two shards at once) on `param`'s Slurm; every drill passes.
- **Check:** the drills' report.
- **Blocked by:** P7d2.
- **Log:**
  - 2026-12-22 `a753c161`, `param` (Slurm 20.11, Linux 3.10), inside `lab.sif` through the relay, a foreman a node (`--spread`): **`scancel` and `requeue` pass; `shards` is not proven, open.** Its Run was right (`done`, one merge, nothing done twice), but it had one foreman, so both shards ran on `w_01_01` one after the other. The overseer sends a foreman only to a node with idle CPUs and no other job of ours; this drill needs three such nodes, and at 14:20 the partition had one (`cn011`, 8 CPUs). What `sinfo` said at the launch itself is not kept. The overlap is proven on `hpc`. To try again when the partition is emptier: `SHIM=~/bin/heimdall tests/drills/run.sh param shards --spread --wait 7200`, from `~/Github/Heimdall-3` there.
  - `~/bin/heimdall`, `machine.toml` and `workdirs.toml` there have the hashes they had, `lab.sif`, `base/` and `stack/` their sizes and times; no job left.
