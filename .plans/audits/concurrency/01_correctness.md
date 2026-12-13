# Correctness · ripe to clear

## K1 · A point another session completed after this one began is run again · P2 · confirmed by reading · score 35 · closed P1.1

`run_points` decides once, at its start, which points are to run: `stale(plan, rerun)` for every plan (`execute.py:113-119`). A point is dispatched later, when a slot is free, which can be hours on in a long run. `run_point` then takes the point's lock. Without `wait`, it re-checks nothing before `_run_point` runs the point from its start (`execute.py:493-510`). `is_complete` is checked again only under `wait`, which `run_points` passes for twins or `wait_held` (`execute.py:139`).

**What goes wrong.** Session B starts on a Run that session A is running, or on a Run that pools library entries A is filling:
- B's todo list holds a point A is running. If A completes and releases it before B reaches it, B takes the free lock and runs it again.
- Two sessions on one Run leapfrog: each skips what the other holds. So the slower one keeps reaching points the faster has just finished, and runs them again.

The result:
- hours of generation are lost;
- the complete point's products are replaced by a new attempt (its `.complete` goes while it runs, and readers see the point missing);
- for a library entry, every Run that links it sees it go.

Nothing refuses a second session on a Run: the per-point locks are the design, and this hole sits beside them.

**Fix sketch.** `run_point` takes `rerun`. Once it holds the lock, `not stale(plan, rerun)` skips the point, as completed elsewhere (`held`, with a message saying so). The same check covers today's `wait and is_complete` branch.

**Closed when:** a test with two points at `parallelism = 1` writes the second point's `.complete`, as a second session would, while the first point's tool runs (a tool that writes it), and the second point is skipped, not run. With `--rerun` it still runs.

## K2 · A point waiting on a prepare cache's lock does not hear a stop · P3 · confirmed by reading · score 20 · closed P2.2

`_prepare_lock` takes a thread lock, then a blocking `flock` (`execute.py:224-236`); neither has a timeout or looks at the stopper. Another process filling the same prepare entry (a MadGraph process, which takes minutes to hours) holds the point's thread there. Ctrl-C or a pause then leaves the run waiting for that other process to finish. Its other points stop; this one cannot be interrupted.

**Closed when:** the lock is polled (`LOCK_NB` with a sleep, as `PointLock.acquire` does) and a halted stopper ends the wait with a stopped result. A test holds the `flock` from a child process, stops the run, and sees the point end within two polls.

## K5 · Temporary file names carry no host · P3 · plausible · score 10 · postponed (round 45 Postponed.md)

`write_atomic` writes to `<name>.<pid>.<thread ident>.tmp` (`fileio.py:26`, also `stats/table.py:273`). `write_snapshot` stages into `<config>.<pid>.tmp` and first removes any folder of that name (`record_snapshot.py:66-67`). On a shared file system, processes on two hosts can have the same pid: one could then remove or rename over the other's temporary file. On one host a pid is unique, so this only matters on a site.

On a site, the same Run's files are written from two hosts only when a login-node `--here` run meets a job (K7). Pre and finish jobs are serial, and array tasks write no `config/`. Low.

**Closed when:** the temporary names include `socket.gethostname()`, and a test writing with two patched hosts and one pid keeps both files.

## K7 · On a login node, `run --here` beside a live submission of the same Run: neither refused nor locked · P3 · confirmed by reading · score 25 · closed P2.1

On `hpc`, a `flock` taken on the login node does not meet one taken on a compute node (V516, live-cluster-hpc). Round 39 sends a plain `heimdall run` on a login node to Slurm, where `cluster.refusals` refuses a second submission while the last one is live (`cluster.py:275-293`). `--here` stays on the node (`cli._to_slurm`) without that check, and `session_plan.refusals` has none. A `--here` run of a Run whose jobs are running then runs the same points as the jobs, with locks that do not meet. Both write the same products, a K1 case that the locks cannot catch at all.

**Closed when:** a `--here` run that executes points refuses a Run whose latest submission has jobs pending or running, the check `cluster.refusals` makes, with `--force` as the way past. A test with a stub `squeue` that says `RUNNING` sees the refusal.
