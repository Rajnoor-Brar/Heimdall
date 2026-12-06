# P8 · On `hpc`: workers and shards (design 19 P2's milestone)

**⏸ X8: the round pauses here** until the developer says to sync Heimdall to `hpc`.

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
