# P8 · On `hpc`: workers and shards (design 19 P2's milestone)

X8's pause here was removed by the developer (2026-12-06).

**P8.1 `hpc` brought to this round** (S).
- Heimdall on `hpc` is updated by rsync of `.git` and `git reset --hard` to this round's head, as rounds 38 and 39 did. No push (X7 waits for P10).
- `machine.toml` is backed up (`.bak-<date>`), its `[cluster]` tables rewritten as `[slurm]`, and `heimdall run --help` checked on the login node to say nothing is retired.
- Check: `ssh hpc 'cd ~/Github/Heimdall && git rev-parse HEAD'` equals the lab PC's; `ssh hpc 'source ~/Github/Heimdall/gjallarhorn.sh && heimdall utils check Demo/jets'` in `~/heimdall-demo` says ok.

**P8.2 The Demo as workers** (M, queue hours). In `~/heimdall-demo`:
- `[slurm] sizes = [8, 2]`, `cores = 40`, `max_jobs = 20`, the time 04:00:00;
- one configuration given `combine = { replica = "append" }` over two seed values, and one given `shards = 4`, `shard_events = <its events ÷ 4>`.

Then:
1. `heimdall run Demo/jets <cfg> --with slurm --plan`, its mix and tree in Progress.
2. Submitted. `heimdall runs` and `runs -w` are watched while it runs, their lines in Progress.
3. One worker is `scancel`led while it holds a shard.
4. At the end, `heimdall run … --with slurm` again runs only that shard, and its point is merged.

- Acceptance:
  - every point complete; merged counts summed (`merge.json`);
  - no shard run twice (each shard's attempts: one, but the cancelled one's: two);
  - the finish job's verdict in `runs`;
  - `squeue -u $USER` empty at the end.
- Check: the above, written in Progress with job ids, nodes and times.

**If the queue holds a job past 6 hours,** P8.2 is written as it stands and the round goes on with P9's code (P9.1–P9.2). P8.2 is finished before P9.3.

Blocked by: P5, P6. Log:
- 2026-12-06 23:40: **P8.2 failed on `hpc`, and found a bug.** Every worker of `p8_seeds` and `p8_split` (178775, 178777; again as 178808/178811 cancelled, 178814/178817, 178827/178831) stopped in seconds: `base config not found`, `[tools.pythia].card: …/config/Demo/ep.cmnd`. A merged point plans only its merges, so the snapshot took no base card from its shards, and a worker re-plans from the snapshot alone; `22_p9_sync` (no shards) had its card. Fixed here in `3a689de` (`record_snapshot.with_shards`, `test_snapshot.py`'s sharded test failing before it). A card copied into the snapshot by hand is written over by the next submission's snapshot, so P8.2 on `hpc` waits for `3a689de` there: a second push, the developer's. Runs left: `24_p8_seeds`, `25_p8_split` (serials moved from 20, 21 in `hpc`'s demo `jets.toml`, which has its backup), nothing queued.
